"""App Tasks"""

# Third Party
from celery import Task, shared_task

# Django
from django.contrib.auth.models import User

# Alliance Auth
from allianceauth.services.tasks import QueueOnce

# AA Onboarding
from onboarding import app_settings
from onboarding.managers.general import GeneralManager
from onboarding.models.member import Member
from onboarding.models.settings import ChecklistSettings
from onboarding.providers import logger, retry_task_on_esi_error

MAX_RETRIES_DEFAULT = 3

# Default params for all tasks.
TASK_DEFAULTS = {
    "time_limit": app_settings.ONBOARDING_TASKS_TIME_LIMIT,
    "max_retries": MAX_RETRIES_DEFAULT,
}

# Default params for tasks that need bind=True.
TASK_DEFAULTS_BIND = {**TASK_DEFAULTS, **{"bind": True}}
# Default params for tasks that need bind=True and run once only.
TASK_DEFAULTS_BIND_ONCE = {**TASK_DEFAULTS, **{"bind": True, "base": QueueOnce}}
# Default params for tasks that need run once only.
TASK_DEFAULTS_ONCE = {**TASK_DEFAULTS, **{"base": QueueOnce}}
# Default params for tasks that run once per owner and are bound to the task instance.
TASK_DEFAULTS_BIND_ONCE_OWNER = {
    **TASK_DEFAULTS_BIND_ONCE,
    **{"once": {"keys": ["owner_pk"], "graceful": True}},
}


@shared_task(**TASK_DEFAULTS_ONCE)
def update_all_members(force_refresh: bool = False) -> int:
    """
    Create the members of all checked users with a main character, and queue
    an update for every active member.

    With corporations or alliances selected in the checklist settings every main
    of them is checked, also without `basic_access`, so mentors see them all.
    Without a selection only users with `basic_access` are checked.

    Returns the number of queued updates.
    """
    Member.objects.disable_members_without_main()

    checked_q = ChecklistSettings.get_solo().checked_users_q()
    users = (
        User.objects.filter(profile__main_character__isnull=False)
        .filter(checked_q)
        .exclude(onboarding_member__isnull=False)
    )
    for user in users:
        if checked_q or GeneralManager.has_basic_access(user):
            Member.objects.get_or_create_for_user(user)

    member_pks = list(Member.objects.active().values_list("pk", flat=True))
    for member_pk in member_pks:
        update_member.apply_async(
            args=[member_pk], kwargs={"force_refresh": force_refresh}
        )

    logger.info("Queued %s member updates", len(member_pks))
    return len(member_pks)


@shared_task(**TASK_DEFAULTS_BIND_ONCE_OWNER)
def update_member(self: Task, owner_pk: int, force_refresh: bool = False) -> bool:
    """
    Update the stale sections of one member.

    ESI outages and limits retry the whole task through `retry_task_on_esi_error`,
    errors of a single section end up in its update status.

    Args:
        owner_pk (int): Primary key of the Member to update.
        force_refresh (bool): If True, every section is fetched again.

    Returns:
        bool: True if at least one section was updated, False otherwise.
    """
    try:
        owner = Member.objects.select_related("user__profile__main_character").get(
            pk=owner_pk
        )
    except Member.DoesNotExist:
        logger.warning("Member with pk %s not found.", owner_pk)
        return False

    if owner.main_character is None:
        logger.info("Member %s has no main character. Skipping update.", owner)
        return False

    sections = owner.get_sections_to_update(force_refresh=force_refresh)
    if not sections:
        logger.info("No updates needed for %s", owner)
        return False

    with retry_task_on_esi_error(self):
        for section in sections:
            logger.debug("Updating %s for %s", section, owner)
            owner.execute_section(section, force_refresh=force_refresh)

    logger.debug("Executed %s section updates for %s", len(sections), owner)
    return True
