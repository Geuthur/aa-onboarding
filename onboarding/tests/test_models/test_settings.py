# Standard Library
from http import HTTPStatus
from unittest.mock import patch

# Django
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.test import Client, RequestFactory

# Alliance Auth
from allianceauth.authentication.models import User

# Alliance Auth (External Libs)
from evesde_factory.allianceauth import (
    EveAllianceInfoFactory,
    EveCharacterFactory,
    EveCorporationInfoFactory,
)
from evesde_factory.utils import add_character_to_user

# AA Onboarding
from onboarding.admin import ChecklistSettingsAdmin
from onboarding.api.helpers import checklist
from onboarding.models.checklist import ChecklistStep, ChecklistTick
from onboarding.models.settings import ChecklistSettings
from onboarding.tests import AuthTestCase
from onboarding.tests.testdata.app import UserMainFactory

MODULE_PATH = "onboarding.api.helpers.checklist"


class TestChecklistSettings(AuthTestCase):
    def test_get_solo_should_create_one_row_with_defaults(self):
        settings = ChecklistSettings.get_solo()
        ChecklistSettings.get_solo()

        self.assertEqual(ChecklistSettings.objects.count(), 1)
        self.assertTrue(settings.sigma_enabled)
        self.assertTrue(settings.goonfleet_enabled)
        self.assertEqual(str(settings), "Checklist settings")

    def test_save_should_always_use_the_one_row(self):
        ChecklistSettings(goonfleet_enabled=False).save()
        ChecklistSettings(sigma_enabled=False).save()

        self.assertEqual(ChecklistSettings.objects.count(), 1)
        self.assertFalse(ChecklistSettings.get_solo().sigma_enabled)

    def test_is_step_enabled(self):
        settings = ChecklistSettings(sigma_enabled=False, goonfleet_enabled=True)

        self.assertFalse(settings.is_step_enabled(ChecklistStep.SIGMA_CHARLINK))
        self.assertFalse(settings.is_step_enabled(ChecklistStep.SIGMA_DISCORD))
        self.assertFalse(settings.is_step_enabled(ChecklistStep.SIGMA_MUMBLE))
        self.assertTrue(settings.is_step_enabled(ChecklistStep.GOONFLEET))
        self.assertTrue(settings.is_step_enabled(ChecklistStep.DISCORD))

        settings.goonfleet_enabled = False
        self.assertFalse(settings.is_step_enabled(ChecklistStep.GOONFLEET))


class TestExampleVideos(AuthTestCase):
    def test_should_accept_an_address_or_a_path(self):
        for url in ("", "https://example.com/a.mp4", "/static/videos/a.mp4"):
            with self.subTest(url=url):
                ChecklistSettings(
                    pk=1, characters_video_url=url, goonfleet_video_url=url
                ).clean_fields()

    def test_should_reject_everything_else(self):
        for url in ("a.mp4", "//example.com/a.mp4", "javascript:alert(1)", "/a b.mp4"):
            with self.subTest(url=url), self.assertRaises(ValidationError):
                ChecklistSettings(pk=1, goonfleet_video_url=url).clean_fields()

    @patch(MODULE_PATH + ".get_character_audit_active", return_value=set())
    @patch(
        MODULE_PATH + ".is_installed",
        side_effect=lambda app: app in ("corptools", checklist.DISCORD_APP),
    )
    def test_should_only_add_the_video_to_its_step(self, _installed, _active):
        ChecklistSettings(
            characters_video_url="/static/charlink.mp4",
            discord_video_url="/static/discord.mp4",
            sigma_video_url="/static/sigma.mp4",
            sigma_mumble_video_url="/static/mumble.mp4",
            goonfleet_video_url="https://example.com/goonfleet.mp4",
        ).save()

        videos = {
            item.step: item.video_url
            for section in checklist.build_sections(self.user)
            for item in section.items
        }

        self.assertEqual(
            videos,
            {
                ChecklistStep.CHARACTERS_REGISTERED: "/static/charlink.mp4",
                ChecklistStep.DISCORD: "/static/discord.mp4",
                ChecklistStep.SIGMA_CHARLINK: "/static/sigma.mp4",
                ChecklistStep.SIGMA_DISCORD: None,
                ChecklistStep.SIGMA_MUMBLE: "/static/mumble.mp4",
                ChecklistStep.GOONFLEET: "https://example.com/goonfleet.mp4",
            },
        )

    @patch(MODULE_PATH + ".is_installed", return_value=False)
    def test_should_have_no_video_without_setting(self, _):
        goonfleet = checklist.build_sections(self.user)[-1].items[0]

        self.assertIsNone(goonfleet.video_url)


class TestCheckedUsers(AuthTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.corporation = EveCorporationInfoFactory()
        cls.alliance = EveAllianceInfoFactory()
        cls.in_corp = UserMainFactory()
        cls.in_alliance = UserMainFactory()
        cls.outside = UserMainFactory()
        for user, corporation_id, alliance_id in (
            (cls.in_corp, cls.corporation.corporation_id, None),
            (cls.in_alliance, 1, cls.alliance.alliance_id),
            (cls.outside, 2, None),
        ):
            main = user.profile.main_character
            main.corporation_id = corporation_id
            main.alliance_id = alliance_id
            main.save()

    def _checked(self, settings) -> set[int]:
        users = User.objects.filter(
            pk__in=[self.in_corp.pk, self.in_alliance.pk, self.outside.pk]
        )
        return set(
            users.filter(settings.checked_users_q()).values_list("pk", flat=True)
        )

    def test_should_check_everyone_without_selection(self):
        settings = ChecklistSettings.get_solo()

        self.assertEqual(
            self._checked(settings),
            {self.in_corp.pk, self.in_alliance.pk, self.outside.pk},
        )

    def test_should_check_selected_corporations_and_alliances(self):
        settings = ChecklistSettings.get_solo()
        settings.corporations.add(self.corporation)
        settings.alliances.add(self.alliance)

        self.assertEqual(
            self._checked(settings), {self.in_corp.pk, self.in_alliance.pk}
        )

    def test_should_check_only_the_selected_alliance(self):
        settings = ChecklistSettings.get_solo()
        settings.alliances.add(self.alliance)

        self.assertEqual(self._checked(settings), {self.in_alliance.pk})

    def test_is_user_checked_should_check_everyone_without_selection(self):
        settings = ChecklistSettings.get_solo()

        self.assertTrue(settings.is_user_checked(self.outside))

    def test_is_user_checked_should_only_check_the_main(self):
        settings = ChecklistSettings.get_solo()
        settings.corporations.add(self.corporation)

        self.assertTrue(settings.is_user_checked(self.in_corp))
        self.assertFalse(settings.is_user_checked(self.outside))

    @patch(MODULE_PATH + ".is_installed", return_value=False)
    def test_should_count_nothing_open_for_an_unchecked_user(self, _):
        settings = ChecklistSettings.get_solo()
        settings.corporations.add(self.corporation)

        sections = checklist.build_sections(self.outside)

        self.assertGreater(checklist.count_open(sections)[0], 0)
        self.assertEqual(checklist.count_open_for_user(self.outside, sections), (0, 0))
        self.assertEqual(checklist.build_checklist(self.outside).open_count, 0)

    @patch(MODULE_PATH + ".is_installed", return_value=False)
    def test_should_keep_the_alts_of_a_checked_user(self, _):
        settings = ChecklistSettings.get_solo()
        settings.corporations.add(self.corporation)
        alt = EveCharacterFactory(corporation_id=2)
        add_character_to_user(self.in_corp, alt)

        sections = checklist.build_sections(self.in_corp)
        open_count, _unconfirmed = checklist.count_open_for_user(self.in_corp, sections)

        goonfleet = sections[-1].items[0]
        self.assertIn(alt.character_id, [c.character_id for c in goonfleet.characters])
        self.assertEqual(open_count, checklist.count_open(sections)[0])
        self.assertGreater(open_count, 0)


@patch(MODULE_PATH + ".is_installed", return_value=False)
class TestSectionsSwitchedOff(AuthTestCase):
    def test_should_leave_out_switched_off_sections(self, _):
        ChecklistSettings(sigma_enabled=False, goonfleet_enabled=False).save()

        sections = checklist.build_sections(self.user)

        self.assertEqual([section.key for section in sections], ["auth"])

    def test_should_only_count_shown_sections(self, _):
        ChecklistSettings(sigma_enabled=False, goonfleet_enabled=True).save()

        sections = checklist.build_sections(self.user)
        open_count, _unconfirmed = checklist.count_open(sections)

        self.assertEqual([section.key for section in sections], ["auth", "goonfleet"])
        # Only the main character of the Goonfleet step is open
        self.assertEqual(open_count, 1)

    def test_tick_should_reject_switched_off_step(self, _):
        ChecklistSettings(sigma_enabled=False).save()
        client = Client()
        client.force_login(self.user)

        response = client.post(
            "/onboarding/api/checklist/tick/",
            {"step": ChecklistStep.SIGMA_DISCORD, "done": True},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, HTTPStatus.BAD_REQUEST)
        self.assertEqual(response.json(), {"error": "This step is switched off"})
        self.assertFalse(ChecklistTick.objects.exists())


class TestChecklistSettingsAdmin(AuthTestCase):
    def setUp(self):
        self.model_admin = ChecklistSettingsAdmin(ChecklistSettings, admin.site)
        self.request = RequestFactory().get("/admin/onboarding/checklistsettings/")
        self.request.user = self.superuser

    def test_changelist_should_open_the_form_of_the_one_row(self):
        with patch.object(
            self.model_admin, "change_view", return_value="form"
        ) as change_view:
            result = self.model_admin.changelist_view(self.request)

        self.assertEqual(result, "form")
        change_view.assert_called_once_with(self.request, "1", extra_context=None)
        self.assertEqual(ChecklistSettings.objects.count(), 1)

    def test_should_only_add_without_row(self):
        self.assertTrue(self.model_admin.has_add_permission(self.request))

        ChecklistSettings.get_solo()

        self.assertFalse(self.model_admin.has_add_permission(self.request))

    def test_should_not_delete(self):
        self.assertFalse(
            self.model_admin.has_delete_permission(
                self.request, ChecklistSettings.get_solo()
            )
        )
