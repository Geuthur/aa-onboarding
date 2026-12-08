"""Member module: one row per user, with the date the main character joined its corporation."""

# Standard Library
from typing import TYPE_CHECKING

# Django
from django.db import models
from django.utils import timezone
from django.utils.functional import cached_property

# Alliance Auth
from allianceauth.authentication.models import User
from allianceauth.eveonline.models import EveCharacter

# AA Onboarding
from onboarding import app_settings
from onboarding.managers.member import MemberManager, MemberUpdateStatusManager
from onboarding.models.helpers.update_manager import (
    MemberUpdateSection,
    UpdateManagerMixin,
    UpdateSectionResult,
    UpdateStatusBaseModel,
)


class Member(UpdateManagerMixin, models.Model):
    """
    A user of the auth, updated from the public corporation history of the main character.

    A member is new (`is_newbie`) while the main character is in its current
    corporation for at most `ONBOARDING_NEWBIE_DAYS` days. As long as the
    join date is not known yet, e.g. right after the first registration, the
    member counts as new as well.
    """

    update_section_class = MemberUpdateSection
    update_status_model = "MemberUpdateStatus"  # set below, after the class exists

    if TYPE_CHECKING:  # Give type hints for related names
        onboarding_update_status: MemberUpdateStatusManager

    class Meta:
        default_permissions = ()

    objects: MemberManager = MemberManager()

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="onboarding_member"
    )
    active = models.BooleanField(default=True)
    corporation_id = models.PositiveBigIntegerField(null=True, default=None)
    joined_corporation_at = models.DateTimeField(null=True, default=None)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        main = self.main_character
        return str(main.character_name) if main else str(self.user.username)

    @cached_property
    def main_character(self) -> EveCharacter | None:
        """Return the main character of the user, None if there is none."""
        return getattr(self.user.profile, "main_character", None)

    @property
    def is_newbie(self) -> bool:
        """A member is new while the main is in its corporation for at most N days."""
        if self.joined_corporation_at is None:
            return True
        border = timezone.now() - timezone.timedelta(
            days=app_settings.ONBOARDING_NEWBIE_DAYS
        )
        return self.joined_corporation_at >= border

    # Task Area: one `update_<section>` method per MemberUpdateSection
    def update_corporation_history(
        self, force_refresh: bool = False
    ) -> UpdateSectionResult:
        """Update the corporation join date of the main character."""
        return Member.objects.update_corporation_history_esi(
            self, force_refresh=force_refresh
        )


class MemberUpdateStatus(UpdateStatusBaseModel):
    """The update status of one section of a Member."""

    class Meta(UpdateStatusBaseModel.Meta):
        default_permissions = ()

    objects: MemberUpdateStatusManager = MemberUpdateStatusManager()

    owner = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        related_name="onboarding_update_status",
    )
    section = models.CharField(
        max_length=32, choices=MemberUpdateSection.choices, db_index=True
    )


Member.update_status_model = MemberUpdateStatus
