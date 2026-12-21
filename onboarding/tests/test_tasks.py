# Standard Library
from datetime import UTC, datetime
from http import HTTPStatus
from unittest.mock import MagicMock, call, patch

# Third Party
import pook
from aiopenapi3 import RequestError
from celery.exceptions import Retry

# Django
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

# Alliance Auth
from esi.exceptions import (
    ESIErrorLimitException,
    HTTPServerError,
)

# Alliance Auth (External Libs)
from evesde_factory.allianceauth import EveCorporationInfoFactory

# AA Onboarding
from onboarding import tasks
from onboarding.errors import DownTimeError
from onboarding.models.helpers.update_manager import (
    MemberUpdateSection,
    UpdateSectionResult,
    UpdateStatus,
)
from onboarding.models.member import Member, MemberUpdateStatus
from onboarding.models.settings import ChecklistSettings
from onboarding.providers import DOWNTIME_TIMER
from onboarding.tests import AuthTestCase
from onboarding.tests.testdata.app import UserMainFactory
from onboarding.tests.testdata.esi import clear_esi_limits, corporation_history_url
from onboarding.tests.testdata.member import MemberFactory, MemberUpdateStatusFactory

TASK_PATH = "onboarding.tasks"

HISTORY = [
    {
        "corporation_id": 98000001,
        "record_id": 1,
        "start_date": "2026-01-01T12:00:00Z",
        "is_deleted": False,
    },
    {
        "corporation_id": 98000002,
        "record_id": 2,
        "start_date": "2026-11-01T12:00:00Z",
        "is_deleted": False,
    },
]


@override_settings(CELERY_ALWAYS_EAGER=True, CELERY_EAGER_PROPAGATES_EXCEPTIONS=True)
@patch(TASK_PATH + ".update_member", spec=True)
class TestUpdateAllMembers(AuthTestCase):
    def test_should_queue_active_members_only(self, mock_update_member):
        # Test Data
        member = MemberFactory(user=self.user)
        superuser_member = MemberFactory(user=self.superuser)
        MemberFactory(active=False)

        # Test Action
        count = tasks.update_all_members()

        # Expected Result
        self.assertEqual(count, 2)
        mock_update_member.apply_async.assert_has_calls(
            [
                call(args=[member.pk], kwargs={"force_refresh": False}),
                call(args=[superuser_member.pk], kwargs={"force_refresh": False}),
            ],
            any_order=True,
        )

    def test_should_pass_force_refresh_on(self, mock_update_member):
        # Test Data
        member = MemberFactory(user=self.user)
        MemberFactory(user=self.superuser, active=False)

        # Test Action
        count = tasks.update_all_members(force_refresh=True)

        # Expected Result
        self.assertEqual(count, 1)
        mock_update_member.apply_async.assert_called_once_with(
            args=[member.pk], kwargs={"force_refresh": True}
        )

    def test_should_create_members_for_users_with_basic_access(
        self, mock_update_member
    ):
        # Test Data
        new_user = UserMainFactory()
        no_access = UserMainFactory(permissions__=[])

        # Test Action
        count = tasks.update_all_members()

        # Expected Result
        self.assertTrue(Member.objects.filter(user=new_user).exists())
        self.assertFalse(Member.objects.filter(user=no_access).exists())
        self.assertEqual(count, Member.objects.active().count())
        self.assertEqual(mock_update_member.apply_async.call_count, count)

    def test_should_create_members_of_checked_corporations_without_access(
        self, mock_update_member
    ):
        # Test Data
        corporation = EveCorporationInfoFactory()
        checked = UserMainFactory(permissions__=[])
        main = checked.profile.main_character
        main.corporation_id = corporation.corporation_id
        main.save()
        unchecked = UserMainFactory()
        ChecklistSettings.get_solo().corporations.add(corporation)

        # Test Action
        tasks.update_all_members()

        # Expected Result
        self.assertTrue(Member.objects.filter(user=checked).exists())
        self.assertFalse(Member.objects.filter(user=unchecked).exists())

    def test_should_disable_orphans_before_queueing(self, mock_update_member):
        # Test Data
        orphan = MemberFactory()
        orphan.user.profile.main_character = None
        orphan.user.profile.save()

        # Test Action
        count = tasks.update_all_members(force_refresh=True)

        # Expected Result: only the members of self.user and self.superuser are queued
        orphan.refresh_from_db()
        self.assertFalse(orphan.active)
        self.assertEqual(count, 2)
        queued = [
            queued_call.kwargs["args"]
            for queued_call in mock_update_member.apply_async.call_args_list
        ]
        self.assertNotIn([orphan.pk], queued)


@override_settings(
    CELERY_ALWAYS_EAGER=True,
    CELERY_EAGER_PROPAGATES_EXCEPTIONS=True,
    DISABLE_DAILY_DOWNTIME_CHECK=True,
)
class TestUpdateMember(AuthTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.owner = MemberFactory(user=cls.user)

    @patch(TASK_PATH + ".Member.execute_section", autospec=True)
    def test_should_execute_stale_sections(self, mock_execute_section):
        # Test Data
        mock_execute_section.return_value = UpdateSectionResult(
            is_changed=True, is_updated=True
        )

        # Test Action
        result = tasks.update_member(self.owner.pk)

        # Expected Result
        self.assertTrue(result)
        mock_execute_section.assert_called_once_with(
            self.owner,
            MemberUpdateSection.CORPORATION_HISTORY.value,
            force_refresh=False,
        )

    @patch(TASK_PATH + ".Member.execute_section", autospec=True)
    def test_should_skip_fresh_sections(self, mock_execute_section):
        # Test Data
        MemberUpdateStatusFactory(
            owner=self.owner,
            section=MemberUpdateSection.CORPORATION_HISTORY,
            last_run_finished_at=timezone.now(),
        )

        # Test Action
        result = tasks.update_member(self.owner.pk)

        # Expected Result
        self.assertFalse(result)
        mock_execute_section.assert_not_called()

    @patch(TASK_PATH + ".Member.execute_section", autospec=True)
    def test_should_force_refresh_every_section(self, mock_execute_section):
        # Test Data
        MemberUpdateStatusFactory(
            owner=self.owner,
            section=MemberUpdateSection.CORPORATION_HISTORY,
            last_run_finished_at=timezone.now(),
        )

        # Test Action
        result = tasks.update_member(self.owner.pk, force_refresh=True)

        # Expected Result
        self.assertTrue(result)
        mock_execute_section.assert_called_once_with(
            self.owner,
            MemberUpdateSection.CORPORATION_HISTORY.value,
            force_refresh=True,
        )

    @patch(TASK_PATH + ".Member.execute_section", autospec=True)
    def test_should_skip_orphans(self, mock_execute_section):
        # Test Data
        orphan = MemberFactory()
        orphan.user.profile.main_character = None
        orphan.user.profile.save()

        # Test Action
        result = tasks.update_member(orphan.pk)

        # Expected Result
        self.assertFalse(result)
        mock_execute_section.assert_not_called()

    def test_should_return_false_for_unknown_owner(self):
        # Test Action & Expected Result
        self.assertFalse(tasks.update_member(999999))

    @patch(TASK_PATH + ".retry_task_on_esi_error")
    def test_should_run_the_sections_inside_the_retry_context(self, mock_retry):
        # Test Data
        mock_retry.return_value.__enter__ = MagicMock()
        mock_retry.return_value.__exit__ = MagicMock(return_value=False)

        # Test Action
        with patch(TASK_PATH + ".Member.execute_section", autospec=True):
            tasks.update_member(self.owner.pk)

        # Expected Result
        mock_retry.assert_called_once()
        mock_retry.return_value.__enter__.assert_called_once()

    @override_settings(DISABLE_DAILY_DOWNTIME_CHECK=False)
    @patch(TASK_PATH + ".Member.execute_section", autospec=True)
    def test_should_retry_during_daily_downtime(self, mock_execute_section):
        # Test Data
        with patch("onboarding.providers.timezone.now") as mock_now:
            mock_now.return_value = timezone.datetime.strptime("11:05", "%H:%M")

            # Test Action & Expected Result: the retry raises in eager mode
            with self.assertRaises(DownTimeError):
                tasks.update_member(self.owner.pk)
        mock_execute_section.assert_not_called()


@override_settings(
    CELERY_ALWAYS_EAGER=True,
    CELERY_EAGER_PROPAGATES_EXCEPTIONS=True,
    DISABLE_DAILY_DOWNTIME_CHECK=True,
)
class TestUpdateMemberEsi(AuthTestCase):
    """The corporation history is fetched from ESI and stored on the member."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.owner = MemberFactory(user=cls.user)

    def setUp(self):
        super().setUp()
        clear_esi_limits()
        self.addCleanup(clear_esi_limits)

    @pook.on
    def test_should_store_the_join_date_of_the_newest_record(self):
        # Test Data: the records are not sorted
        pook.get(corporation_history_url(self.owner), response_json=HISTORY[::-1])

        # Test Action
        result = tasks.update_member(self.owner.pk)

        # Expected Result
        self.assertTrue(result)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.corporation_id, 98000002)
        self.assertEqual(
            self.owner.joined_corporation_at,
            datetime(2026, 11, 1, 12, 0, tzinfo=UTC),
        )
        status = MemberUpdateStatus.objects.get(
            owner=self.owner, section=MemberUpdateSection.CORPORATION_HISTORY
        )
        self.assertTrue(status.is_success)
        self.assertEqual(self.owner.get_status, UpdateStatus.OK)

    @pook.on
    def test_should_keep_the_join_date_on_http_304(self):
        # Test Data
        joined_at = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)
        self.owner.corporation_id = 98000002
        self.owner.joined_corporation_at = joined_at
        self.owner.save()
        pook.get(corporation_history_url(self.owner), reply=HTTPStatus.NOT_MODIFIED)

        # Test Action
        result = tasks.update_member(self.owner.pk, force_refresh=True)

        # Expected Result
        self.assertTrue(result)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.joined_corporation_at, joined_at)
        status = MemberUpdateStatus.objects.get(
            owner=self.owner, section=MemberUpdateSection.CORPORATION_HISTORY
        )
        self.assertTrue(status.is_success)

    @pook.on
    def test_should_record_an_empty_history_as_error(self):
        # Test Data
        self.owner.joined_corporation_at = None
        self.owner.save()
        pook.get(corporation_history_url(self.owner), response_json=[])

        # Test Action
        result = tasks.update_member(self.owner.pk)

        # Expected Result
        self.assertTrue(result)
        self.owner.refresh_from_db()
        self.assertIsNone(self.owner.joined_corporation_at)
        status = MemberUpdateStatus.objects.get(
            owner=self.owner, section=MemberUpdateSection.CORPORATION_HISTORY
        )
        self.assertFalse(status.is_success)
        self.assertTrue(status.error_message.startswith("ValueError"))


@override_settings(
    CELERY_ALWAYS_EAGER=True,
    CELERY_EAGER_PROPAGATES_EXCEPTIONS=True,
    DISABLE_DAILY_DOWNTIME_CHECK=True,
)
@patch.object(tasks.update_member, "retry", side_effect=Retry)
class TestUpdateMemberEsiErrors(AuthTestCase):
    """ESI errors of a section reach `retry_task_on_esi_error` through the UpdateManager."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.owner = MemberFactory(user=cls.user)

    def setUp(self):
        super().setUp()
        clear_esi_limits()
        self.addCleanup(clear_esi_limits)

    def _assert_retried(self, mock_retry, exc_type, countdown_min: float):
        mock_retry.assert_called_once()
        kwargs = mock_retry.call_args.kwargs
        self.assertIsInstance(kwargs["exc"], exc_type)
        self.assertGreaterEqual(kwargs["countdown"], countdown_min)
        status = MemberUpdateStatus.objects.get(
            owner=self.owner, section=MemberUpdateSection.CORPORATION_HISTORY
        )
        self.assertFalse(status.is_success)
        self.assertTrue(status.error_message.startswith(exc_type.__name__))

    def test_should_retry_on_esi_server_errors(self, mock_retry):
        for status_code in [
            HTTPStatus.BAD_GATEWAY,
            HTTPStatus.SERVICE_UNAVAILABLE,
            HTTPStatus.GATEWAY_TIMEOUT,
        ]:
            with self.subTest(status_code=status_code), pook.use():
                # Test Data
                mock_retry.reset_mock()
                pook.get(
                    corporation_history_url(self.owner),
                    reply=status_code,
                    response_json={"error": status_code.phrase},
                )

                # Test Action
                with self.assertRaises(Retry):
                    tasks.update_member(self.owner.pk)

                # Expected Result
                self._assert_retried(mock_retry, HTTPServerError, DOWNTIME_TIMER)

    @pook.on
    def test_should_retry_on_the_esi_error_limit(self, mock_retry):
        # Test Data
        pook.get(
            corporation_history_url(self.owner),
            reply=420,
            response_json={"error": "Error limited"},
            response_headers={"X-RateLimit-Reset": "30"},
        )

        # Test Action
        with self.assertRaises(Retry):
            tasks.update_member(self.owner.pk)

        # Expected Result
        self._assert_retried(mock_retry, ESIErrorLimitException, 30)

    @pook.on
    def test_should_retry_while_the_esi_error_limit_is_active(self, mock_retry):
        # Test Data: the error limit is set in the cache, ESI is not called
        cache.set("esi_error_limit_reset", 30, timeout=30)

        # Test Action
        with self.assertRaises(Retry):
            tasks.update_member(self.owner.pk)

        # Expected Result
        self._assert_retried(mock_retry, ESIErrorLimitException, 1)

    @pook.on
    @patch("esi.app_settings.ESI_SERVER_ERROR_MAX_RETRIES", 1)
    def test_should_retry_on_request_errors(self, mock_retry):
        # Test Data
        pook.get(corporation_history_url(self.owner)).error(
            ConnectionError("Connection reset")
        )

        # Test Action
        with self.assertRaises(Retry):
            tasks.update_member(self.owner.pk)

        # Expected Result
        self._assert_retried(mock_retry, RequestError, DOWNTIME_TIMER)

    @patch(TASK_PATH + ".Member.update_corporation_history", autospec=True)
    def test_should_retry_on_downtime_errors_of_a_section(
        self, mock_update_history, mock_retry
    ):
        # Test Data
        mock_update_history.side_effect = DownTimeError("ESI is in daily downtime")

        # Test Action
        with self.assertRaises(Retry):
            tasks.update_member(self.owner.pk)

        # Expected Result
        self._assert_retried(mock_retry, DownTimeError, DOWNTIME_TIMER)

    def test_should_record_other_esi_errors_without_retry(self, mock_retry):
        for status_code in [HTTPStatus.INTERNAL_SERVER_ERROR, HTTPStatus.NOT_FOUND]:
            with self.subTest(status_code=status_code), pook.use():
                # Test Data
                pook.get(
                    corporation_history_url(self.owner),
                    reply=status_code,
                    response_json={"error": status_code.phrase},
                )

                # Test Action
                result = tasks.update_member(self.owner.pk, force_refresh=True)

                # Expected Result
                self.assertTrue(result)
                mock_retry.assert_not_called()
                status = MemberUpdateStatus.objects.get(
                    owner=self.owner, section=MemberUpdateSection.CORPORATION_HISTORY
                )
                self.assertFalse(status.is_success)
                self.assertIn(str(status_code.value), status.error_message)
                self.assertEqual(self.owner.get_status, UpdateStatus.ERROR)
