# Standard Library
from datetime import UTC, datetime
from datetime import timezone as dt_timezone

# Third Party
import pook

# Django
from django.utils import timezone

# Alliance Auth (External Libs)
from evesde_factory.allianceauth import UserFactory

# AA Onboarding
from onboarding.models.helpers.update_manager import MemberUpdateSection
from onboarding.models.member import Member
from onboarding.tests import AuthTestCase
from onboarding.tests.testdata.app import UserMainFactory
from onboarding.tests.testdata.esi import clear_esi_limits, corporation_history_url
from onboarding.tests.testdata.member import MemberFactory

HISTORY = [
    {
        "corporation_id": 98000001,
        "record_id": 1,
        "start_date": "2020-01-01T10:00:00Z",
        "is_deleted": False,
    },
    {
        "corporation_id": 98000002,
        "record_id": 3,
        "start_date": "2026-11-20T12:00:00Z",
        "is_deleted": False,
    },
    {
        "corporation_id": 98000003,
        "record_id": 2,
        "start_date": "2024-05-01T08:00:00Z",
        "is_deleted": False,
    },
]


class TestFetchCorporationHistory(AuthTestCase):
    def setUp(self):
        clear_esi_limits()
        self.member = MemberFactory(user=UserMainFactory())

    @pook.on
    def test_should_store_newest_record_as_join_date(self):
        # Test Data
        pook.get(corporation_history_url(self.member)).reply(200).json(HISTORY)

        # Test Action
        result = Member.objects.update_corporation_history_esi(
            self.member, force_refresh=True
        )

        # Expected Result
        self.member.refresh_from_db()
        self.assertTrue(result.is_updated)
        self.assertEqual(self.member.corporation_id, 98000002)
        self.assertEqual(
            self.member.joined_corporation_at,
            datetime(2026, 11, 20, 12, 0, tzinfo=UTC),
        )

    @pook.on
    def test_should_keep_join_date_when_not_modified(self):
        # Test Data
        joined = timezone.now() - timezone.timedelta(days=10)
        self.member.joined_corporation_at = joined
        self.member.save()
        pook.get(corporation_history_url(self.member)).reply(304)

        # Test Action
        result = Member.objects.update_corporation_history_esi(self.member)

        # Expected Result
        self.member.refresh_from_db()
        self.assertFalse(result.is_changed)
        self.assertEqual(result.error_message, "")
        self.assertEqual(self.member.joined_corporation_at, joined)

    @pook.on
    def test_should_report_empty_history_as_error(self):
        # Test Data
        pook.get(corporation_history_url(self.member)).reply(200).json([])

        # Test Action
        result = Member.objects.update_corporation_history_esi(
            self.member, force_refresh=True
        )

        # Expected Result
        self.assertFalse(result.is_updated)
        self.assertIn("empty", result.error_message)

    def test_should_report_missing_main_as_error(self):
        # Test Data
        member = MemberFactory(user=UserFactory())

        # Test Action
        result = member.execute_section(MemberUpdateSection.CORPORATION_HISTORY)

        # Expected Result
        self.assertFalse(result.is_updated)
        self.assertIn("no main character", result.error_message)


class TestMemberManager(AuthTestCase):
    def test_get_or_create_for_user_should_create_once(self):
        # Test Action
        first = Member.objects.get_or_create_for_user(self.user)
        second = Member.objects.get_or_create_for_user(self.user)

        # Expected Result
        self.assertEqual(first.pk, second.pk)
        self.assertTrue(first.active)

    def test_get_or_create_for_user_should_reactivate_member_with_main(self):
        # Test Data
        member = MemberFactory(user=UserMainFactory(), active=False)

        # Test Action
        result = Member.objects.get_or_create_for_user(member.user)

        # Expected Result
        self.assertTrue(result.active)

    def test_disable_members_without_main(self):
        # Test Data
        without_main = MemberFactory(user=UserFactory())
        with_main = MemberFactory(user=UserMainFactory())

        # Test Action
        count = Member.objects.disable_members_without_main()

        # Expected Result
        without_main.refresh_from_db()
        with_main.refresh_from_db()
        self.assertEqual(count, 1)
        self.assertFalse(without_main.active)
        self.assertTrue(with_main.active)

    def test_visible_to_should_return_own_member_only(self):
        # Test Data
        own = MemberFactory(user=self.user)
        MemberFactory(user=UserMainFactory())

        # Test Action
        result = Member.objects.visible_to(self.user)

        # Expected Result
        self.assertQuerySetEqual(result, [own])


class TestMemberModel(AuthTestCase):
    def test_is_newbie_without_join_date(self):
        member = MemberFactory(user=UserMainFactory(), joined_corporation_at=None)
        self.assertTrue(member.is_newbie)

    def test_is_newbie_inside_and_outside_the_border(self):
        new = MemberFactory(
            user=UserMainFactory(),
            joined_corporation_at=timezone.now() - timezone.timedelta(days=59),
        )
        old = MemberFactory(
            user=UserMainFactory(),
            joined_corporation_at=timezone.now() - timezone.timedelta(days=61),
        )
        self.assertTrue(new.is_newbie)
        self.assertFalse(old.is_newbie)

    def test_str_should_use_main_or_username(self):
        with_main = MemberFactory(user=UserMainFactory())
        without_main = MemberFactory(user=UserFactory())
        self.assertEqual(
            str(with_main), with_main.user.profile.main_character.character_name
        )
        self.assertEqual(str(without_main), without_main.user.username)
