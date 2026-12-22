"""
Build the checklist of a member.

The steps of this auth are checked live: All Characters Registered (every
character has an active audit in corptools, the green tick of Character
Audit; CharLink adds a character to every app at once), Discord (account
linked) and Mumble (account exists and has connected once). A step whose
service is not installed is left out. The steps of the Sigma auth and of Goonfleet can not be checked: the
member ticks them, a mentor confirms them. Both sections can be switched off
in the Django admin (`ChecklistSettings`).
"""

# Django
from django.apps import apps
from django.core.cache import cache
from django.db.models import QuerySet
from django.utils.translation import gettext as _

# Alliance Auth
from allianceauth.authentication.models import User
from allianceauth.eveonline.models import EveCharacter

# AA Onboarding
from onboarding.api import schema
from onboarding.helpers.eveonline import get_character_portrait_url
from onboarding.models.checklist import ChecklistStep, ChecklistTick
from onboarding.models.member import Member
from onboarding.models.settings import ChecklistSettings
from onboarding.providers import logger

CORPTOOLS_APP = "corptools"
DISCORD_APP = "allianceauth.services.modules.discord"
MUMBLE_APP = "allianceauth.services.modules.mumble"

SERVICES_LINK = "/services/"
CHARLINK_LINK = "/charlink/"
GOONFLEET_LINK = "https://gice.goonfleet.com/Manage/Characters"

# The count of the mentors is shown on every page of the auth (menu hook), so it is cached
OPEN_MEMBERS_CACHE_KEY = "onboarding:members-with-open-points"
OPEN_MEMBERS_CACHE_SECONDS = 300


def step_label(step: str) -> str:
    """The text of a step."""
    return str(dict(ChecklistStep.choices)[step])


def is_installed(app_name: str) -> bool:
    """Check if an app is in INSTALLED_APPS."""
    return apps.is_installed(app_name)


def get_user_characters(user: User) -> QuerySet[EveCharacter]:
    """The characters of a user, sorted by name."""
    return EveCharacter.objects.filter(character_ownership__user=user).order_by(
        "character_name"
    )


def get_character_audit_active(characters) -> set[int]:
    """
    Return the IDs of the characters with an active Character Audit.

    corptools shows the green tick of a character from `CharacterAudit.active`.
    """
    character_audit = apps.get_model("corptools", "CharacterAudit")
    return set(
        character_audit.objects.filter(
            character__in=characters, active=True
        ).values_list("character__character_id", flat=True)
    )


def _characters_registered_item(
    characters, video_url: str | None = None
) -> schema.ChecklistItemSchema:
    active = get_character_audit_active(characters)
    character_items = [
        schema.ChecklistCharacterSchema(
            character_id=character.character_id,
            character_name=character.character_name,
            portrait_url=get_character_portrait_url(character.character_id, size=32),
            done=character.character_id in active,
        )
        for character in characters
    ]
    return schema.ChecklistItemSchema(
        step=ChecklistStep.CHARACTERS_REGISTERED,
        label=step_label(ChecklistStep.CHARACTERS_REGISTERED),
        automatic=True,
        done=all(item.done for item in character_items),
        # CharLink adds a character to every app, Character Audit included
        link=CHARLINK_LINK,
        video_url=video_url,
        characters=character_items,
    )


def _discord_item(
    user: User, video_url: str | None = None
) -> schema.ChecklistItemSchema:
    discord_user = apps.get_model("discord", "DiscordUser")
    done = discord_user.objects.filter(user=user).exists()
    return schema.ChecklistItemSchema(
        step=ChecklistStep.DISCORD,
        label=step_label(ChecklistStep.DISCORD),
        automatic=True,
        done=done,
        detail=None if done else _("No Discord account linked"),
        link=SERVICES_LINK,
        video_url=video_url,
    )


def _mumble_item(user: User) -> schema.ChecklistItemSchema:
    mumble_user = apps.get_model("mumble", "MumbleUser")
    account = mumble_user.objects.filter(user=user).first()
    done = account is not None and account.last_connect is not None
    if account is None:
        detail = _("No Mumble account")
    elif not done:
        detail = _("Mumble account has never connected")
    else:
        detail = None
    return schema.ChecklistItemSchema(
        step=ChecklistStep.MUMBLE,
        label=step_label(ChecklistStep.MUMBLE),
        automatic=True,
        done=done,
        detail=detail,
        link=SERVICES_LINK,
    )


def _tick_fields(tick: ChecklistTick | None, step: str) -> dict:
    """
    The fields of a manual step from its tick.

    A step of a mentor is only done with the confirmation of the mentor; an old
    tick of the member without confirmation does not count.
    """
    if tick is None or (
        step in ChecklistStep.mentor_steps() and tick.confirmed_at is None
    ):
        return {"done": False, "confirmed": False}
    confirmed_by = None
    if tick.confirmed_by_id:
        main = getattr(tick.confirmed_by.profile, "main_character", None)
        confirmed_by = main.character_name if main else tick.confirmed_by.username
    return {
        "done": True,
        "done_at": tick.done_at,
        "confirmed": tick.confirmed_at is not None,
        "confirmed_by": confirmed_by,
        "confirmed_at": tick.confirmed_at,
    }


def _manual_item(
    step: ChecklistStep, ticks: dict, video_url: str | None = None
) -> schema.ChecklistItemSchema:
    return schema.ChecklistItemSchema(
        step=step,
        label=step_label(step),
        automatic=False,
        mentor_only=step in ChecklistStep.mentor_steps(),
        video_url=video_url,
        **_tick_fields(ticks.get((step.value, None)), step),
    )


def _character_item(
    step: ChecklistStep,
    characters,
    ticks: dict,
    link: str | None = None,
    video_url: str | None = None,
) -> schema.ChecklistItemSchema:
    """A manual step that is ticked once per character."""
    character_items = []
    for character in characters:
        fields = _tick_fields(ticks.get((str(step), character.pk)), step)
        character_items.append(
            schema.ChecklistCharacterSchema(
                character_id=character.character_id,
                character_name=character.character_name,
                portrait_url=get_character_portrait_url(
                    character.character_id, size=32
                ),
                done=fields["done"],
                confirmed=fields["confirmed"],
            )
        )
    return schema.ChecklistItemSchema(
        step=step,
        label=step_label(step),
        automatic=False,
        mentor_only=step in ChecklistStep.mentor_steps(),
        link=link,
        video_url=video_url,
        done=all(item.done for item in character_items),
        confirmed=all(item.confirmed for item in character_items),
        characters=character_items,
    )


def count_open(sections: list[schema.ChecklistSectionSchema]) -> tuple[int, int]:
    """
    Count the open and the unconfirmed steps.

    A step with characters counts once per character.

    Returns:
        tuple: (open steps, ticked but not confirmed manual steps)
    """
    open_count = 0
    unconfirmed_count = 0
    for section in sections:
        for item in section.items:
            if item.characters is not None:
                open_count += sum(1 for char in item.characters if not char.done)
                if not item.automatic:
                    unconfirmed_count += sum(
                        1
                        for char in item.characters
                        if char.done and not char.confirmed
                    )
            elif not item.done:
                open_count += 1
            elif not item.automatic and not item.confirmed:
                unconfirmed_count += 1
    return open_count, unconfirmed_count


def count_open_for_user(
    user: User, sections: list[schema.ChecklistSectionSchema]
) -> tuple[int, int]:
    """
    Count the open and the unconfirmed steps of a user.

    A user whose main is not in a checked corporation or alliance has nothing open.
    """
    if not ChecklistSettings.get_solo().is_user_checked(user):
        return 0, 0
    return count_open(sections)


def build_sections(user: User) -> list[schema.ChecklistSectionSchema]:
    """Build the sections of the checklist of a user."""
    characters = list(get_user_characters(user))
    ticks = {
        (tick.step, tick.character_id): tick
        for tick in ChecklistTick.objects.filter(user=user).select_related(
            "confirmed_by__profile__main_character"
        )
    }

    settings = ChecklistSettings.get_solo()
    own_items = []
    if is_installed(CORPTOOLS_APP):
        own_items.append(
            _characters_registered_item(
                characters, video_url=settings.characters_video_url or None
            )
        )
    else:
        logger.debug("corptools is not installed, step left out")
    if is_installed(DISCORD_APP):
        own_items.append(
            _discord_item(user, video_url=settings.discord_video_url or None)
        )
    if is_installed(MUMBLE_APP):
        own_items.append(_mumble_item(user))

    # The section of this auth is always shown, Sigma and Goonfleet can be
    # switched off in the Django admin (ChecklistSettings)
    sections = [
        schema.ChecklistSectionSchema(
            key="auth", title=_("Alliance Auth"), items=own_items
        )
    ]
    if settings.sigma_enabled:
        sections.append(
            schema.ChecklistSectionSchema(
                key="sigma",
                title=_("SIGMA Auth"),
                items=[
                    _character_item(
                        ChecklistStep.SIGMA_CHARLINK,
                        characters,
                        ticks,
                        video_url=settings.sigma_video_url or None,
                    ),
                    _manual_item(ChecklistStep.SIGMA_DISCORD, ticks),
                    _manual_item(
                        ChecklistStep.SIGMA_MUMBLE,
                        ticks,
                        video_url=settings.sigma_mumble_video_url or None,
                    ),
                ],
            )
        )
    if settings.goonfleet_enabled:
        sections.append(
            schema.ChecklistSectionSchema(
                key="goonfleet",
                title=_("Goonfleet"),
                items=[
                    _character_item(
                        ChecklistStep.GOONFLEET,
                        characters,
                        ticks,
                        link=GOONFLEET_LINK,
                        video_url=settings.goonfleet_video_url or None,
                    )
                ],
            )
        )
    return sections


def build_checklist(user: User) -> schema.ChecklistSchema:
    """Build the whole checklist of a user, with the member data and the counters."""
    member = Member.objects.get_or_create_for_user(user)
    main = member.main_character
    sections = build_sections(user)
    open_count, unconfirmed_count = count_open_for_user(user, sections)
    return schema.ChecklistSchema(
        user_id=user.pk,
        character_id=main.character_id if main else None,
        character_name=main.character_name if main else user.username,
        portrait_url=(
            get_character_portrait_url(main.character_id, size=64) if main else None
        ),
        is_newbie=member.is_newbie,
        joined_corporation_at=member.joined_corporation_at,
        open_count=open_count,
        unconfirmed_count=unconfirmed_count,
        sections=sections,
    )


def count_members_with_open_points() -> int:
    """
    Count the accounts with open or unconfirmed steps, at most 1 per account.

    For the mentors: every active member whose main is checked, new or not. Cached for
    a few minutes, the API resets it when a step is ticked or confirmed.
    """
    count = cache.get(OPEN_MEMBERS_CACHE_KEY)
    if count is None:
        members = (
            Member.objects.active()
            .filter(ChecklistSettings.get_solo().checked_users_q("user__"))
            .select_related("user")
        )
        count = sum(
            1 for member in members if any(count_open(build_sections(member.user)))
        )
        cache.set(OPEN_MEMBERS_CACHE_KEY, count, OPEN_MEMBERS_CACHE_SECONDS)
    return count


def reset_members_with_open_points():
    """Count the accounts with open steps again on the next request."""
    cache.delete(OPEN_MEMBERS_CACHE_KEY)
