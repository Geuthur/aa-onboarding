"""Checklist module: the steps of the onboarding and the ticks of the manual steps."""

# Django
from django.db import models
from django.utils.translation import gettext_lazy as _

# Alliance Auth
from allianceauth.authentication.models import User
from allianceauth.eveonline.models import EveCharacter


class ChecklistStep(models.TextChoices):
    """
    All steps of the checklist.

    The steps of this auth are checked automatically. The steps of the other
    auths can not be checked: SIGMA Discord and Mumble are ticked by a mentor, the
    character steps of SIGMA and Goonfleet by the screenshot scan of the member and
    confirmed by a mentor.
    """

    # Checked automatically in this auth
    CHARACTERS_REGISTERED = "characters_registered", _("All Characters Registered")
    DISCORD = "discord", _("Activate Discord")
    MUMBLE = "mumble", _("Install Mumble and connect")
    # Ticked by the screenshot scan (character steps) or by a mentor (SIGMA Discord, Mumble)
    SIGMA_CHARLINK = "sigma_charlink", _("All Characters Registered")
    SIGMA_DISCORD = "sigma_discord", _("Activate Discord")
    SIGMA_MUMBLE = "sigma_mumble", _("Install Mumble and connect")
    GOONFLEET = "goonfleet", _("Register the character")

    @classmethod
    def manual_steps(cls) -> list[str]:
        """Steps that are not checked automatically, they have ticks."""
        return [
            cls.SIGMA_CHARLINK,
            cls.SIGMA_DISCORD,
            cls.SIGMA_MUMBLE,
            cls.GOONFLEET,
        ]

    @classmethod
    def character_steps(cls) -> list[str]:
        """Manual steps that are ticked once per character."""
        return [cls.SIGMA_CHARLINK, cls.GOONFLEET]

    @classmethod
    def mentor_steps(cls) -> list[str]:
        """Manual steps only a mentor ticks; the tick of the mentor is the confirmation."""
        return [cls.SIGMA_DISCORD, cls.SIGMA_MUMBLE]

    @classmethod
    def scan_steps(cls) -> list[str]:
        """Character steps the member ticks with the screenshot scan only."""
        return [cls.SIGMA_CHARLINK, cls.GOONFLEET]


class ChecklistTick(models.Model):
    """
    A manual step that a member marked as done.

    Steps of `ChecklistStep.character_steps()` have one tick per character,
    the other manual steps one tick without character. A mentor confirms a
    tick (`confirmed_by`); a tick without confirmation counts as done, but is
    shown as not confirmed.

    MariaDB and MySQL do not support conditional unique constraints and treat
    NULL as distinct, so the unique constraint does not cover ticks without
    character. The API creates ticks only with `get_or_create`.
    """

    class Meta:
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(
                fields=["user", "step", "character"],
                name="onboarding_unique_tick_per_character",
            ),
        ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="onboarding_ticks"
    )
    step = models.CharField(max_length=32, choices=ChecklistStep.choices)
    character = models.ForeignKey(
        EveCharacter,
        on_delete=models.CASCADE,
        null=True,
        default=None,
        related_name="+",
    )
    done_at = models.DateTimeField(auto_now_add=True)
    confirmed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        default=None,
        related_name="+",
    )
    confirmed_at = models.DateTimeField(null=True, default=None)

    def __str__(self) -> str:
        target = f" ({self.character})" if self.character_id else ""
        return f"{self.user} - {self.step}{target}"
