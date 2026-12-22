"""Admin: the settings of the checklist."""

# Django
from django.contrib import admin
from django.utils.translation import gettext_lazy as _

# AA Onboarding
from onboarding.models.settings import ChecklistSettings


@admin.register(ChecklistSettings)
class ChecklistSettingsAdmin(admin.ModelAdmin):
    """One row of settings: it can be changed, but not added twice or deleted."""

    list_display = ("__str__", "sigma_enabled", "goonfleet_enabled")
    fieldsets = (
        (_("Sections"), {"fields": ("sigma_enabled", "goonfleet_enabled")}),
        (
            _("Example videos"),
            {
                "fields": (
                    "characters_video_url",
                    "discord_video_url",
                    "sigma_video_url",
                    "sigma_mumble_video_url",
                    "goonfleet_video_url",
                ),
                "description": _(
                    "Members see the video under “Show example” of the step and "
                    "can switch to the pictures. Leave a field empty to show only the "
                    "pictures. Another server must allow its videos to be embedded here."
                ),
            },
        ),
        (
            _("Checked members"),
            {
                "fields": ("corporations", "alliances"),
                "description": _(
                    "Only members whose main is in one of the selected corporations "
                    "or alliances are checked and listed. Leave both empty to check "
                    "every user with access."
                ),
            },
        ),
    )
    autocomplete_fields = ("corporations", "alliances")

    # pylint: disable=unused-argument
    def has_add_permission(self, request):
        return not ChecklistSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        # Go straight to the form of the one settings row
        settings = ChecklistSettings.get_solo()
        return self.change_view(request, str(settings.pk), extra_context=extra_context)
