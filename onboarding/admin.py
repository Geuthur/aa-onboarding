"""Admin: the settings of the checklist."""

# Django
from django.contrib import admin

# AA Onboarding
from onboarding.models.settings import ChecklistSettings


@admin.register(ChecklistSettings)
class ChecklistSettingsAdmin(admin.ModelAdmin):
    """One row of settings: it can be changed, but not added twice or deleted."""

    list_display = ("__str__", "sigma_enabled", "goonfleet_enabled")

    # pylint: disable=unused-argument
    def has_add_permission(self, request):
        return not ChecklistSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        # Go straight to the form of the one settings row
        settings = ChecklistSettings.get_solo()
        return self.change_view(request, str(settings.pk), extra_context=extra_context)
