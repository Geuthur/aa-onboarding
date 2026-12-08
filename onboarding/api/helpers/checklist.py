"""
Build the checklist of a member.

The steps of this auth are checked live: CharLink (every character added to
every app it offers by default), Character Audit (every character has an
active audit in corptools), Discord (account linked) and Mumble (account
exists and has connected once). A step whose service is not installed is left
out. The steps of the Sigma auth and of Goonfleet can not be checked: the
member ticks them, a mentor confirms them.
"""

# Django
from django.apps import apps
from django.contrib.auth.models import User
from django.db.models import QuerySet
from django.utils.translation import gettext as _

# Alliance Auth
from allianceauth.eveonline.models import EveCharacter

# AA Onboarding
from onboarding.api import schema
from onboarding.helpers.eveonline import get_character_portrait_url
from onboarding.models.checklist import ChecklistStep, ChecklistTick
from onboarding.models.member import Member
from onboarding.providers import logger

CHARLINK_APP = "charlink"
CORPTOOLS_APP = "corptools"
DISCORD_APP = "allianceauth.services.modules.discord"
MUMBLE_APP = "allianceauth.services.modules.mumble"

SERVICES_LINK = "/services/"
CHARLINK_LINK = "/charlink/"
CHARACTER_AUDIT_LINK = "/audit/r/"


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


# pylint: disable=import-outside-toplevel
def get_charlink_missing(user: User) -> dict[int, list[str]]:
    """
    Return the CharLink apps each character of a user is missing.

    Only the imports CharLink offers the user and selects by default count
    (`default_initial_selection`); imports for directors, e.g. corporation
    audits, are not required.

    Returns:
        dict: character_id -> labels of the missing imports
    """
    # Third Party
    from charlink.utils import get_user_linked_chars

    linked = get_user_linked_chars(user)
    imports = [
        import_
        for app_imports in linked["apps"].values()
        for import_ in app_imports.imports
        if getattr(import_, "default_initial_selection", True)
    ]
    return {
        character.character_id: [
            str(import_.field_label)
            for import_ in imports
            if not getattr(character, import_.get_query_id(), False)
        ]
        for character in linked["characters"]
    }


def _charlink_item(user: User, characters) -> schema.ChecklistItemSchema:
    missing = get_charlink_missing(user)
    character_items = [
        schema.ChecklistCharacterSchema(
            character_id=character.character_id,
            character_name=character.character_name,
            portrait_url=get_character_portrait_url(character.character_id, size=32),
            done=not missing.get(character.character_id, []),
            missing=missing.get(character.character_id, []),
        )
        for character in characters
    ]
    return schema.ChecklistItemSchema(
        step=ChecklistStep.CHARLINK,
        label=step_label(ChecklistStep.CHARLINK),
        automatic=True,
        done=all(item.done for item in character_items),
        link=CHARLINK_LINK,
        characters=character_items,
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


def _character_audit_item(characters) -> schema.ChecklistItemSchema:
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
        step=ChecklistStep.CHARACTER_AUDIT,
        label=step_label(ChecklistStep.CHARACTER_AUDIT),
        automatic=True,
        done=all(item.done for item in character_items),
        link=CHARACTER_AUDIT_LINK,
        characters=character_items,
    )


def _discord_item(user: User) -> schema.ChecklistItemSchema:
    discord_user = apps.get_model("discord", "DiscordUser")
    done = discord_user.objects.filter(user=user).exists()
    return schema.ChecklistItemSchema(
        step=ChecklistStep.DISCORD,
        label=step_label(ChecklistStep.DISCORD),
        automatic=True,
        done=done,
        detail=None if done else _("No Discord account linked"),
        link=SERVICES_LINK,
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


def _tick_fields(tick: ChecklistTick | None) -> dict:
    """The fields of a manual step from its tick."""
    if tick is None:
        return {"done": False}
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


def _manual_item(step: ChecklistStep, ticks: dict) -> schema.ChecklistItemSchema:
    return schema.ChecklistItemSchema(
        step=step,
        label=step_label(step),
        automatic=False,
        **_tick_fields(ticks.get((step.value, None))),
    )


def _goonfleet_item(characters, ticks: dict) -> schema.ChecklistItemSchema:
    character_items = []
    for character in characters:
        tick = ticks.get((str(ChecklistStep.GOONFLEET), character.pk))
        fields = _tick_fields(tick)
        character_items.append(
            schema.ChecklistCharacterSchema(
                character_id=character.character_id,
                character_name=character.character_name,
                portrait_url=get_character_portrait_url(
                    character.character_id, size=32
                ),
                done=fields["done"],
                confirmed=fields.get("confirmed", False),
            )
        )
    return schema.ChecklistItemSchema(
        step=ChecklistStep.GOONFLEET,
        label=step_label(ChecklistStep.GOONFLEET),
        automatic=False,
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


def build_sections(user: User) -> list[schema.ChecklistSectionSchema]:
    """Build the sections of the checklist of a user."""
    characters = list(get_user_characters(user))
    ticks = {
        (tick.step, tick.character_id): tick
        for tick in ChecklistTick.objects.filter(user=user).select_related(
            "confirmed_by__profile__main_character"
        )
    }

    own_items = []
    if is_installed(CHARLINK_APP):
        own_items.append(_charlink_item(user, characters))
    else:
        logger.debug("CharLink is not installed, step left out")
    if is_installed(CORPTOOLS_APP):
        own_items.append(_character_audit_item(characters))
    else:
        logger.debug("corptools is not installed, step left out")
    if is_installed(DISCORD_APP):
        own_items.append(_discord_item(user))
    if is_installed(MUMBLE_APP):
        own_items.append(_mumble_item(user))

    return [
        schema.ChecklistSectionSchema(
            key="auth", title=_("Alliance Auth"), items=own_items
        ),
        schema.ChecklistSectionSchema(
            key="sigma",
            title=_("Sigma Auth"),
            items=[
                _manual_item(ChecklistStep.SIGMA_CHARLINK, ticks),
                _manual_item(ChecklistStep.SIGMA_DISCORD, ticks),
            ],
        ),
        schema.ChecklistSectionSchema(
            key="goonfleet",
            title=_("Goonfleet"),
            items=[_goonfleet_item(characters, ticks)],
        ),
    ]


def build_checklist(user: User) -> schema.ChecklistSchema:
    """Build the whole checklist of a user, with the member data and the counters."""
    member = Member.objects.get_or_create_for_user(user)
    main = member.main_character
    sections = build_sections(user)
    open_count, unconfirmed_count = count_open(sections)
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
