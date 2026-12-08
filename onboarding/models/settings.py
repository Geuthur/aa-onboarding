"""Settings module: which sections of the checklist the auth shows, set in the Django admin."""

# Django
from django.db import models
from django.utils.translation import gettext_lazy as _

# AA Onboarding
from onboarding.models.checklist import ChecklistStep


class ChecklistSettings(models.Model):
    """
    The sections of the checklist that can be switched off.

    There is only one row (`pk=1`), edited in the Django admin. The section of
    this auth (CharLink, Character Audit, Discord, Mumble) belongs to the main
    and is always shown.
    """

    class Meta:
        default_permissions = ()
        verbose_name = _("Checklist settings")
        verbose_name_plural = _("Checklist settings")

    sigma_enabled = models.BooleanField(
        default=True,
        verbose_name=_("Sigma Auth"),
        help_text=_("Show the steps of the Sigma Auth (CharLink and Discord)."),
    )
    goonfleet_enabled = models.BooleanField(
        default=True,
        verbose_name=_("Goonfleet"),
        help_text=_("Show the step of the GSF Auth (every character registered)."),
    )

    def __str__(self) -> str:
        return str(_("Checklist settings"))

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def is_step_enabled(self, step: str) -> bool:
        """Is the step part of a section that is switched on?"""
        if step in (ChecklistStep.SIGMA_CHARLINK, ChecklistStep.SIGMA_DISCORD):
            return self.sigma_enabled
        if step == ChecklistStep.GOONFLEET:
            return self.goonfleet_enabled
        return True

    @classmethod
    def get_solo(cls) -> "ChecklistSettings":
        """The settings row, created with the defaults if it is missing."""
        settings, _created = cls.objects.get_or_create(pk=1)
        return settings
