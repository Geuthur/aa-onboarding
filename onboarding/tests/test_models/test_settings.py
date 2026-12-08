# Standard Library
from http import HTTPStatus
from unittest.mock import patch

# Django
from django.contrib import admin
from django.test import Client, RequestFactory

# AA Onboarding
from onboarding.admin import ChecklistSettingsAdmin
from onboarding.api.helpers import checklist
from onboarding.models.checklist import ChecklistStep, ChecklistTick
from onboarding.models.settings import ChecklistSettings
from onboarding.tests import AuthTestCase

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
        self.assertTrue(settings.is_step_enabled(ChecklistStep.GOONFLEET))
        self.assertTrue(settings.is_step_enabled(ChecklistStep.DISCORD))

        settings.goonfleet_enabled = False
        self.assertFalse(settings.is_step_enabled(ChecklistStep.GOONFLEET))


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
