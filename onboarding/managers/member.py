"""Managers of the member module: access, ESI fetch of the join date and update status."""

# Standard Library
from typing import TYPE_CHECKING

# Django
from django.db import models
from django.db.models import Case, Count, Q, Value, When

# AA Onboarding
from onboarding.managers.general import AccessManager, AccessQuerySet
from onboarding.models.helpers.update_manager import (
    MemberUpdateSection,
    UpdateSectionResult,
    UpdateStatus,
)
from onboarding.providers import esi, logger

if TYPE_CHECKING:
    # AA Onboarding
    from onboarding.models.member import Member, MemberUpdateStatus


class MemberQuerySet(AccessQuerySet["Member"]):
    def owned_by_q(self, user) -> Q:
        """Q object for the member row of the user."""
        return Q(user=user)

    def active(self):
        """Return members that are updated."""
        return self.filter(active=True)

    def disable_members_without_main(self) -> int:
        """Disable members whose user has no main character. Return the count."""
        count = self.filter(
            user__profile__main_character__isnull=True, active=True
        ).update(active=False)
        if count:
            logger.info("Disabled %d members without a main character", count)
        return count


class MemberManager(AccessManager["Member"]):
    def get_queryset(self):
        return MemberQuerySet(self.model, using=self._db)

    def active(self):
        """Return members that are updated."""
        return self.get_queryset().active()

    def disable_members_without_main(self) -> int:
        """Disable members whose user has no main character. Return the count."""
        return self.get_queryset().disable_members_without_main()

    def get_or_create_for_user(self, user) -> "Member":
        """Return the member of a user, create it on the first visit."""
        member, created = self.get_or_create(user=user)
        if created:
            logger.info("Created member for %s", user)
        elif not member.active and getattr(user.profile, "main_character", None):
            member.active = True
            member.save(update_fields=["active"])
        return member

    # ESI section: the member's `update_<section>` method calls this
    def update_corporation_history_esi(
        self, owner: "Member", force_refresh: bool = False
    ) -> UpdateSectionResult:
        """Update the corporation join date of a member from ESI."""
        return owner.update_manager.update_section_if_changed(
            section=MemberUpdateSection.CORPORATION_HISTORY,
            fetch_func=self._fetch_corporation_history_esi,
            force_refresh=force_refresh,
        )

    def _fetch_corporation_history_esi(
        self, owner: "Member", force_refresh: bool = False
    ):
        """
        Fetch the public corporation history of the main character from ESI.

        The newest record (highest `record_id`) is the current corporation, its
        `start_date` is the join date. An unchanged history answers with HTTP
        304, the UpdateManager then keeps the stored date.
        """
        main = owner.main_character
        if main is None:
            raise ValueError(f"{owner} has no main character")

        history = esi.client.Character.GetCharactersCharacterIdCorporationhistory(
            character_id=main.character_id,
        ).result(force_refresh=force_refresh)
        if not history:
            raise ValueError(f"Corporation history of {main} is empty")

        current = max(history, key=lambda record: record.record_id)
        owner.corporation_id = current.corporation_id
        owner.joined_corporation_at = current.start_date
        owner.save(update_fields=["corporation_id", "joined_corporation_at"])
        return owner.joined_corporation_at


class MemberUpdateStatusQuerySet(models.QuerySet["MemberUpdateStatus"]):
    def get_status(self) -> UpdateStatus:
        """Return the current aggregate update status."""
        total_update_status = (
            self.annotate_total_update_status()
            .values_list("total_update_status", flat=True)
            .order_by("total_update_status")
            .first()
        )

        if total_update_status is None:
            return UpdateStatus.INCOMPLETE
        return UpdateStatus(total_update_status)

    def annotate_total_update_status(self):
        """Annotate one aggregate status per owner over all sections."""
        sections = MemberUpdateSection.get_sections()
        total_sections = len(sections)
        qs = (
            self.values("owner_id", "owner__active")
            .annotate(num_sections_found=Count("pk", filter=Q(section__in=sections)))
            .annotate(
                num_sections_ok=Count(
                    "pk", filter=Q(section__in=sections, is_success=True)
                )
            )
            .annotate(
                num_sections_failed=Count(
                    "pk", filter=Q(section__in=sections, is_success=False)
                )
            )
            .annotate(
                num_sections_token_error=Count(
                    "pk", filter=Q(section__in=sections, has_token_error=True)
                )
            )
            # pylint: disable=no-member
            .annotate(
                total_update_status=Case(
                    When(owner__active=False, then=Value(UpdateStatus.DISABLED)),
                    When(
                        num_sections_token_error__gt=0,
                        then=Value(UpdateStatus.TOKEN_ERROR),
                    ),
                    When(num_sections_failed__gt=0, then=Value(UpdateStatus.ERROR)),
                    When(num_sections_ok=total_sections, then=Value(UpdateStatus.OK)),
                    When(
                        num_sections_found__lt=total_sections,
                        then=Value(UpdateStatus.INCOMPLETE),
                    ),
                    default=Value(UpdateStatus.IN_PROGRESS),
                )
            )
        )

        return qs


class MemberUpdateStatusManager(models.Manager["MemberUpdateStatus"]):
    def get_queryset(self):
        return MemberUpdateStatusQuerySet(model=self.model, using=self._db)

    def get_status(self) -> UpdateStatus:
        """Return the current aggregate update status."""
        return self.get_queryset().get_status()

    def annotate_total_update_status(self):
        """Annotate one aggregate status per owner over all sections."""
        return self.get_queryset().annotate_total_update_status()
