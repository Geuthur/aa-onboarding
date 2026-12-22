"""Settings module: which sections of the checklist the auth shows, set in the Django admin."""

# Django
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

# Alliance Auth
from allianceauth.authentication.models import User
from allianceauth.eveonline.models import EveAllianceInfo, EveCorporationInfo

# AA Onboarding
from onboarding.models.checklist import ChecklistStep

validate_video_url = RegexValidator(
    # A full address or a path on this auth, "//host" is neither
    regex=r"^(https?://|/(?!/))\S+$",
    message=_("Enter an address (https://…) or a path on this auth (/static/…)."),
)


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
        verbose_name=_("SIGMA Auth"),
        help_text=_(
            "Show the steps of the SIGMA Auth (characters, Discord and Mumble)."
        ),
    )
    goonfleet_enabled = models.BooleanField(
        default=True,
        verbose_name=_("Goonfleet"),
        help_text=_("Show the step of the GSF Auth (every character registered)."),
    )

    characters_video_url = models.CharField(
        max_length=500,
        blank=True,
        default="",
        validators=[validate_video_url],
        verbose_name=_("Video: All Characters Registered"),
        help_text=_(
            "MP4 shown in the example of the step of this auth, e.g. how CharLink "
            "works. Address (https://…) or path on this auth (/static/…)."
        ),
    )
    discord_video_url = models.CharField(
        max_length=500,
        blank=True,
        default="",
        validators=[validate_video_url],
        verbose_name=_("Video: Discord"),
        help_text=_(
            "MP4 shown in the example of the Discord step of this auth, e.g. how to "
            "link the Discord account. Address (https://…) or path on this auth "
            "(/static/…)."
        ),
    )
    sigma_video_url = models.CharField(
        max_length=500,
        blank=True,
        default="",
        validators=[validate_video_url],
        verbose_name=_("Video: SIGMA Auth"),
        help_text=_(
            "MP4 shown in the example of the SIGMA step, e.g. how to add a character "
            "to the Character Audit. Address (https://…) or path on this auth "
            "(/static/…)."
        ),
    )
    sigma_mumble_video_url = models.CharField(
        max_length=500,
        blank=True,
        default="",
        validators=[validate_video_url],
        verbose_name=_("Video: SIGMA Mumble"),
        help_text=_(
            "MP4 shown in the example of the Mumble step of the SIGMA Auth, e.g. how "
            "to connect and set the push-to-talk keys. Address (https://…) or path on "
            "this auth (/static/…)."
        ),
    )
    goonfleet_video_url = models.CharField(
        max_length=500,
        blank=True,
        default="",
        validators=[validate_video_url],
        verbose_name=_("Video: Goonfleet"),
        help_text=_(
            "MP4 shown in the example of the Goonfleet step, e.g. how to register a "
            "character. Address (https://…) or path on this auth (/static/…)."
        ),
    )

    corporations = models.ManyToManyField(
        EveCorporationInfo,
        blank=True,
        related_name="+",
        verbose_name=_("Corporations"),
        help_text=_(
            "Members whose main is in one of these corporations are checked. "
            "Without corporations and alliances every user with access is checked."
        ),
    )
    alliances = models.ManyToManyField(
        EveAllianceInfo,
        blank=True,
        related_name="+",
        verbose_name=_("Alliances"),
        help_text=_("Members whose main is in one of these alliances are checked."),
    )

    def __str__(self) -> str:
        return str(_("Checklist settings"))

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def is_step_enabled(self, step: str) -> bool:
        """Is the step part of a section that is switched on?"""
        if step in (
            ChecklistStep.SIGMA_CHARLINK,
            ChecklistStep.SIGMA_DISCORD,
            ChecklistStep.SIGMA_MUMBLE,
        ):
            return self.sigma_enabled
        if step == ChecklistStep.GOONFLEET:
            return self.goonfleet_enabled
        return True

    def checked_users_q(self, prefix: str = "") -> Q:
        """
        Q object for the users that are checked, by the corporation or alliance of their main.

        Args:
            prefix: path from the filtered model to the user, e.g. ``"user__"``

        Returns:
            An empty Q (all users) when no corporation and no alliance is selected.
        """
        corporation_ids = list(
            self.corporations.values_list("corporation_id", flat=True)
        )
        alliance_ids = list(self.alliances.values_list("alliance_id", flat=True))
        if not corporation_ids and not alliance_ids:
            return Q()
        main = f"{prefix}profile__main_character__"
        return Q(**{f"{main}corporation_id__in": corporation_ids}) | Q(
            **{f"{main}alliance_id__in": alliance_ids}
        )

    def is_user_checked(self, user: User) -> bool:
        """
        Is the user checked, by the corporation or alliance of their main?

        Only the main counts, the alts of a checked user stay in the checklist.
        Every user is checked when no corporation and no alliance is selected.
        """
        checked_q = self.checked_users_q()
        if not checked_q:
            return True
        return User.objects.filter(pk=user.pk).filter(checked_q).exists()

    @classmethod
    def get_solo(cls) -> "ChecklistSettings":
        """The settings row, created with the defaults if it is missing."""
        settings, _created = cls.objects.get_or_create(pk=1)
        return settings
