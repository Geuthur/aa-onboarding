"""Factories of the member and checklist modules."""

# Third Party
import factory
import factory.fuzzy

# Django
from django.utils import timezone

# Alliance Auth (External Libs)
# AA EVE SDE Factory
from evesde_factory.allianceauth import BaseMetaFactory

# AA Onboarding
from onboarding.models.checklist import ChecklistStep, ChecklistTick
from onboarding.models.helpers.update_manager import MemberUpdateSection
from onboarding.models.member import Member, MemberUpdateStatus
from onboarding.tests.testdata.app import UserMainFactory


class MemberFactory(
    factory.django.DjangoModelFactory, metaclass=BaseMetaFactory[Member]
):
    """
    Generate a Member object.

    Args:
        user (User, optional): The user of the member. Created if not given.
        joined_corporation_at (datetime, optional): Defaults to None (unknown, counts as new).
    """

    class Meta:
        model = Member
        django_get_or_create = ("user",)

    user = factory.SubFactory(UserMainFactory)
    active = True
    corporation_id = None
    joined_corporation_at = None


class MemberUpdateStatusFactory(
    factory.django.DjangoModelFactory,
    metaclass=BaseMetaFactory[MemberUpdateStatus],
):
    """Generate a MemberUpdateStatus object for testing."""

    class Meta:
        model = MemberUpdateStatus
        django_get_or_create = ("owner", "section")

    owner = factory.SubFactory(MemberFactory)
    section = factory.fuzzy.FuzzyChoice(MemberUpdateSection.values)
    is_success = True
    error_message = ""
    has_token_error = False
    last_run_at = factory.fuzzy.FuzzyDateTime(
        start_dt=timezone.make_aware(timezone.datetime(2020, 1, 1)),
        end_dt=timezone.make_aware(timezone.datetime(2024, 12, 31)),
    )
    last_run_finished_at = factory.fuzzy.FuzzyDateTime(
        start_dt=timezone.make_aware(timezone.datetime(2020, 1, 1)),
        end_dt=timezone.make_aware(timezone.datetime(2024, 12, 31)),
    )
    last_update_at = factory.fuzzy.FuzzyDateTime(
        start_dt=timezone.make_aware(timezone.datetime(2020, 1, 1)),
        end_dt=timezone.make_aware(timezone.datetime(2024, 12, 31)),
    )
    last_update_finished_at = factory.fuzzy.FuzzyDateTime(
        start_dt=timezone.make_aware(timezone.datetime(2020, 1, 1)),
        end_dt=timezone.make_aware(timezone.datetime(2024, 12, 31)),
    )


class ChecklistTickFactory(
    factory.django.DjangoModelFactory, metaclass=BaseMetaFactory[ChecklistTick]
):
    """Generate a ChecklistTick object, by default for the Sigma Discord step."""

    class Meta:
        model = ChecklistTick

    user = factory.SubFactory(UserMainFactory)
    step = ChecklistStep.SIGMA_DISCORD
    character = None
