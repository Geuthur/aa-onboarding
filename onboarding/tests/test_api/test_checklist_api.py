# Standard Library
from http import HTTPStatus
from unittest.mock import patch

# Django
from django.core.cache import cache
from django.test import Client
from django.utils import timezone

# Alliance Auth (External Libs)
from evesde_factory.allianceauth import EveCharacterFactory, EveCorporationInfoFactory
from evesde_factory.utils import add_character_to_user

# AA Onboarding
from onboarding import __app_name__
from onboarding.api.helpers.checklist import OPEN_MEMBERS_CACHE_KEY
from onboarding.models.checklist import ChecklistStep, ChecklistTick
from onboarding.models.settings import ChecklistSettings
from onboarding.tests import AuthTestCase
from onboarding.tests.testdata.app import UserMainFactory
from onboarding.tests.testdata.member import ChecklistTickFactory, MemberFactory

HELPER_PATH = "onboarding.api.helpers.checklist"


def api_url(path: str) -> str:
    return f"/{__app_name__}/api/{path}"


@patch(HELPER_PATH + ".is_installed", return_value=False)
class TestOwnChecklist(AuthTestCase):
    def setUp(self):
        self.client = Client()
        self.client.force_login(self.user)

    def test_get_checklist(self, *_):
        response = self.client.get(api_url("checklist/"))

        self.assertEqual(response.status_code, HTTPStatus.OK)
        data = response.json()
        self.assertEqual(data["user_id"], self.user.pk)
        self.assertEqual(
            [section["key"] for section in data["sections"]],
            ["auth", "sigma", "goonfleet"],
        )

    def test_member_should_not_tick_mentor_or_scan_steps(self, *_):
        main = self.user.profile.main_character
        cases = [
            {"step": ChecklistStep.SIGMA_DISCORD, "done": True},
            {"step": ChecklistStep.SIGMA_DISCORD, "done": False},
            {
                "step": ChecklistStep.SIGMA_CHARLINK,
                "character_id": main.character_id,
                "done": True,
            },
            {
                "step": ChecklistStep.GOONFLEET,
                "character_id": main.character_id,
                "done": True,
            },
        ]
        for payload in cases:
            with self.subTest(payload=payload):
                response = self.client.post(
                    api_url("checklist/tick/"),
                    payload,
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, HTTPStatus.BAD_REQUEST)
        self.assertFalse(ChecklistTick.objects.exists())

    def test_untick_goonfleet_character_after_the_scan(self, *_):
        main = self.user.profile.main_character
        ChecklistTickFactory(
            user=self.user,
            step=ChecklistStep.GOONFLEET,
            character=main,
            confirmed_by=self.superuser,
            confirmed_at=timezone.now(),
        )

        response = self.client.post(
            api_url("checklist/tick/"),
            {
                "step": ChecklistStep.GOONFLEET,
                "character_id": main.character_id,
                "done": False,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertFalse(ChecklistTick.objects.filter(user=self.user).exists())

    def test_tick_should_reject_bad_requests(self, *_):
        foreign = EveCharacterFactory()
        add_character_to_user(UserMainFactory(), foreign)
        cases = [
            {"step": ChecklistStep.DISCORD, "done": True},
            {"step": "unknown", "done": True},
            {"step": ChecklistStep.GOONFLEET, "done": True},
            {
                "step": ChecklistStep.SIGMA_DISCORD,
                "character_id": foreign.character_id,
                "done": True,
            },
            {
                "step": ChecklistStep.GOONFLEET,
                "character_id": foreign.character_id,
                "done": True,
            },
        ]
        for payload in cases:
            with self.subTest(payload=payload):
                response = self.client.post(
                    api_url("checklist/tick/"),
                    payload,
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, HTTPStatus.BAD_REQUEST)
        self.assertFalse(ChecklistTick.objects.exists())

    def test_tick_characters_should_tick_all_given_characters(self, *_):
        # Test Data: main and one alt of the user
        main = self.user.profile.main_character
        alt = EveCharacterFactory()
        add_character_to_user(self.user, alt)

        # Test Action
        response = self.client.post(
            api_url("checklist/tick-characters/"),
            {
                "step": ChecklistStep.GOONFLEET,
                "character_ids": [main.character_id, alt.character_id],
            },
            content_type="application/json",
        )

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertEqual(
            ChecklistTick.objects.filter(
                user=self.user, step=ChecklistStep.GOONFLEET
            ).count(),
            2,
        )
        goonfleet = response.json()["sections"][2]["items"][0]
        self.assertTrue(goonfleet["done"])

    def test_tick_characters_should_reset_the_count_of_the_mentors(self, *_):
        # Test Data
        main = self.user.profile.main_character
        cache.set(OPEN_MEMBERS_CACHE_KEY, 7)

        # Test Action
        self.client.post(
            api_url("checklist/tick-characters/"),
            {"step": ChecklistStep.GOONFLEET, "character_ids": [main.character_id]},
            content_type="application/json",
        )

        # Expected Result
        self.assertIsNone(cache.get(OPEN_MEMBERS_CACHE_KEY))

    def test_tick_characters_should_keep_existing_ticks(self, *_):
        main = self.user.profile.main_character
        tick = ChecklistTickFactory(
            user=self.user,
            step=ChecklistStep.GOONFLEET,
            character=main,
            confirmed_by=self.superuser,
            confirmed_at=timezone.now(),
        )

        response = self.client.post(
            api_url("checklist/tick-characters/"),
            {"step": ChecklistStep.GOONFLEET, "character_ids": [main.character_id]},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, HTTPStatus.OK)
        tick.refresh_from_db()
        self.assertIsNotNone(tick.confirmed_at)

    def test_tick_characters_should_reject_bad_requests(self, *_):
        main = self.user.profile.main_character
        foreign = EveCharacterFactory()
        add_character_to_user(UserMainFactory(), foreign)
        cases = [
            {"step": ChecklistStep.SIGMA_DISCORD, "character_ids": [main.character_id]},
            {"step": ChecklistStep.GOONFLEET, "character_ids": []},
            {
                "step": ChecklistStep.GOONFLEET,
                "character_ids": [main.character_id, foreign.character_id],
            },
        ]
        for payload in cases:
            with self.subTest(payload=payload):
                response = self.client.post(
                    api_url("checklist/tick-characters/"),
                    payload,
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, HTTPStatus.BAD_REQUEST)
        self.assertFalse(ChecklistTick.objects.exists())

    def test_tick_characters_without_basic_access_is_forbidden(self, *_):
        user = UserMainFactory(permissions=[])
        self.client.force_login(user)

        response = self.client.post(
            api_url("checklist/tick-characters/"),
            {
                "step": ChecklistStep.GOONFLEET,
                "character_ids": [user.profile.main_character.character_id],
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, HTTPStatus.FORBIDDEN)
        self.assertFalse(ChecklistTick.objects.exists())


@patch(HELPER_PATH + ".is_installed", return_value=False)
class TestMentorEndpoints(AuthTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.mentor = UserMainFactory(
            permissions=["onboarding.basic_access", "onboarding.manage_access"]
        )
        cls.newbie = MemberFactory(user=UserMainFactory())
        cls.veteran = MemberFactory(
            user=UserMainFactory(),
            joined_corporation_at=timezone.now() - timezone.timedelta(days=400),
        )

    def setUp(self):
        self.client = Client()
        self.client.force_login(self.mentor)

    def test_list_members_should_show_newbies_by_default(self, *_):
        response = self.client.get(api_url("members/"))

        self.assertEqual(response.status_code, HTTPStatus.OK)
        user_ids = [item["user_id"] for item in response.json()]
        self.assertIn(self.newbie.user_id, user_ids)
        self.assertNotIn(self.veteran.user_id, user_ids)

    def test_list_members_should_show_all(self, *_):
        response = self.client.get(api_url("members/?newbies_only=false"))

        user_ids = [item["user_id"] for item in response.json()]
        self.assertIn(self.newbie.user_id, user_ids)
        self.assertIn(self.veteran.user_id, user_ids)

    def test_list_members_should_only_show_checked_corporations(self, *_):
        corporation = EveCorporationInfoFactory()
        main = self.newbie.user.profile.main_character
        main.corporation_id = corporation.corporation_id
        main.save()
        settings = ChecklistSettings.get_solo()
        settings.corporations.add(corporation)

        response = self.client.get(api_url("members/?newbies_only=false"))

        user_ids = [item["user_id"] for item in response.json()]
        self.assertEqual(user_ids, [self.newbie.user_id])

    def test_member_checklist(self, *_):
        response = self.client.get(api_url(f"members/{self.newbie.user_id}/checklist/"))

        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertEqual(response.json()["user_id"], self.newbie.user_id)

    def test_member_checklist_unknown_member(self, *_):
        response = self.client.get(api_url("members/999999/checklist/"))

        self.assertEqual(response.status_code, HTTPStatus.NOT_FOUND)

    def test_mentor_should_tick_and_untick_sigma_steps(self, *_):
        url = api_url(f"members/{self.newbie.user_id}/confirm/")
        for payload in (
            {"step": ChecklistStep.SIGMA_DISCORD},
            {"step": ChecklistStep.SIGMA_MUMBLE},
        ):
            with self.subTest(payload=payload):
                # Test Action
                response = self.client.post(
                    url, {**payload, "confirmed": True}, content_type="application/json"
                )

                # Expected Result
                self.assertEqual(response.status_code, HTTPStatus.OK)
                tick = ChecklistTick.objects.get(
                    user=self.newbie.user, step=payload["step"]
                )
                self.assertEqual(tick.confirmed_by, self.mentor)

                # Test Action
                self.client.post(
                    url,
                    {**payload, "confirmed": False},
                    content_type="application/json",
                )

                # Expected Result: the tick of a mentor step is gone
                self.assertFalse(
                    ChecklistTick.objects.filter(
                        user=self.newbie.user, step=payload["step"]
                    ).exists()
                )

    def test_mentor_unconfirm_goonfleet_keeps_the_scan_tick(self, *_):
        main = self.newbie.user.profile.main_character
        tick = ChecklistTickFactory(
            user=self.newbie.user,
            step=ChecklistStep.GOONFLEET,
            character=main,
            confirmed_by=self.mentor,
            confirmed_at=timezone.now(),
        )

        self.client.post(
            api_url(f"members/{self.newbie.user_id}/confirm/"),
            {
                "step": ChecklistStep.GOONFLEET,
                "character_id": main.character_id,
                "confirmed": False,
            },
            content_type="application/json",
        )

        tick.refresh_from_db()
        self.assertIsNone(tick.confirmed_by)
        self.assertIsNone(tick.confirmed_at)

    def test_mentor_reset_should_untick_a_scanned_character(self, *_):
        main = self.newbie.user.profile.main_character
        ChecklistTickFactory(
            user=self.newbie.user, step=ChecklistStep.GOONFLEET, character=main
        )

        response = self.client.post(
            api_url(f"members/{self.newbie.user_id}/confirm/"),
            {
                "step": ChecklistStep.GOONFLEET,
                "character_id": main.character_id,
                "confirmed": False,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertFalse(ChecklistTick.objects.exists())

    def test_confirm_all_should_confirm_every_character(self, *_):
        user = UserMainFactory()
        MemberFactory(user=user)
        main = user.profile.main_character
        alt = EveCharacterFactory()
        add_character_to_user(user, alt)
        other_mentor = UserMainFactory()
        confirmed_at = timezone.now() - timezone.timedelta(days=1)
        ChecklistTickFactory(
            user=user,
            step=ChecklistStep.SIGMA_CHARLINK,
            character=main,
            confirmed_by=other_mentor,
            confirmed_at=confirmed_at,
        )

        cache.set(OPEN_MEMBERS_CACHE_KEY, 7)

        response = self.client.post(
            api_url(f"members/{user.pk}/confirm-all/"),
            {"step": ChecklistStep.SIGMA_CHARLINK},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertIsNone(cache.get(OPEN_MEMBERS_CACHE_KEY))
        ticks = {
            tick.character_id: tick
            for tick in ChecklistTick.objects.filter(
                user=user, step=ChecklistStep.SIGMA_CHARLINK
            )
        }
        # The alt without a scan is ticked and confirmed
        self.assertEqual(ticks[alt.pk].confirmed_by, self.mentor)
        # An already confirmed character keeps its mentor and date
        self.assertEqual(ticks[main.pk].confirmed_by, other_mentor)
        self.assertEqual(ticks[main.pk].confirmed_at, confirmed_at)
        item = next(
            item
            for section in response.json()["sections"]
            for item in section["items"]
            if item["step"] == ChecklistStep.SIGMA_CHARLINK
        )
        self.assertTrue(item["confirmed"])

    def test_confirm_all_should_reject_steps_without_characters(self, *_):
        for step in (ChecklistStep.SIGMA_DISCORD, ChecklistStep.DISCORD, "unknown"):
            with self.subTest(step=step):
                response = self.client.post(
                    api_url(f"members/{self.newbie.user_id}/confirm-all/"),
                    {"step": step},
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, HTTPStatus.BAD_REQUEST)
        ChecklistSettings(goonfleet_enabled=False).save()
        response = self.client.post(
            api_url(f"members/{self.newbie.user_id}/confirm-all/"),
            {"step": ChecklistStep.GOONFLEET},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, HTTPStatus.BAD_REQUEST)
        self.assertFalse(ChecklistTick.objects.exists())

    def test_confirm_all_needs_a_mentor_and_a_member(self, *_):
        response = self.client.post(
            api_url("members/999999/confirm-all/"),
            {"step": ChecklistStep.GOONFLEET},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, HTTPStatus.NOT_FOUND)

        self.client.force_login(self.newbie.user)
        response = self.client.post(
            api_url(f"members/{self.newbie.user_id}/confirm-all/"),
            {"step": ChecklistStep.GOONFLEET},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, HTTPStatus.FORBIDDEN)
        self.assertFalse(ChecklistTick.objects.exists())

    def test_unconfirm_without_tick_does_nothing(self, *_):
        response = self.client.post(
            api_url(f"members/{self.newbie.user_id}/confirm/"),
            {"step": ChecklistStep.SIGMA_DISCORD, "confirmed": False},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertFalse(ChecklistTick.objects.filter(user=self.newbie.user).exists())

    def test_confirm_should_reject_bad_step(self, *_):
        response = self.client.post(
            api_url(f"members/{self.newbie.user_id}/confirm/"),
            {"step": ChecklistStep.MUMBLE, "confirmed": True},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, HTTPStatus.BAD_REQUEST)

    def test_confirm_unknown_member(self, *_):
        response = self.client.post(
            api_url("members/999999/confirm/"),
            {"step": ChecklistStep.SIGMA_DISCORD, "confirmed": True},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, HTTPStatus.NOT_FOUND)

    def test_without_manage_access_is_forbidden(self, *_):
        self.client.force_login(self.user)
        requests = [
            ("get", "members/", None),
            ("get", f"members/{self.newbie.user_id}/checklist/", None),
            (
                "post",
                f"members/{self.newbie.user_id}/confirm/",
                {"step": ChecklistStep.SIGMA_DISCORD, "confirmed": True},
            ),
        ]
        for method, path, payload in requests:
            with self.subTest(path=path):
                if method == "get":
                    response = self.client.get(api_url(path))
                else:
                    response = self.client.post(
                        api_url(path), payload, content_type="application/json"
                    )
                self.assertEqual(response.status_code, HTTPStatus.FORBIDDEN)
        self.assertFalse(ChecklistTick.objects.exists())
