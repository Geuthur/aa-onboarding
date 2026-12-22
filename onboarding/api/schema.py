# Standard Library
from datetime import datetime
from typing import Any

# Third Party
from ninja import Schema


class UserData(Schema):
    """
    Schema for user data, including character ID and character name.

    Parameters:
        user_id (int): The ID of the user.
        character_id (int): The ID of the character associated with the user.
        character_name (str): The name of the character.
        corporation_id (int): The ID of the corporation associated with the user.
        corporation_name (str): The name of the corporation associated with the user.
        alliance_id (int | None): The ID of the alliance associated with the user, if any.
        alliance_name (str | None): The name of the alliance associated with the user, if any.
        portrait (str | None): The URL or path to the character's portrait image.
        is_admin (boolean): The admin status for the user.
    """

    user_id: int
    character_id: int
    character_name: str
    corporation_id: int
    corporation_name: str
    alliance_id: int | None = None
    alliance_name: str | None = None
    portrait: str | None = None

    is_admin: bool = False


class DataTableSchema(Schema):
    """
    Schema for a data table entry, including raw data, display text, sorting information, translation, and dropdown text.

    Parameters:
        raw (Any): The raw data for the table entry.
        display (str): The display text for the table entry.
        sort (str | None): The sorting information for the table entry.
        translation (str | None): The translation for the table entry.
        dropdown_text (str | None): The dropdown text for the table entry.
    """

    raw: Any
    display: str
    sort: str | None = None
    translation: str | None = None
    dropdown_text: str | None = None


class ErrorSchema(Schema):
    """Error response of an endpoint, e.g. for 403 and 404."""

    error: str


class ActionResponse(Schema):
    """Response of an action endpoint, e.g. after queueing a task."""

    success: bool
    message: str


class ForceRefreshRequest(Schema):
    """Request body of update endpoints."""

    force_refresh: bool = False


# Checklist module


class ChecklistCharacterSchema(Schema):
    """One character of a checklist item, e.g. for All Characters Registered or Goonfleet."""

    character_id: int
    character_name: str
    portrait_url: str
    done: bool
    confirmed: bool = False
    missing: list[str] = []


class ChecklistItemSchema(Schema):
    """
    One step of the checklist.

    Parameters:
        step (str): The step, see `ChecklistStep`.
        label (str): The text of the step.
        automatic (bool): The auth checks the step itself; the member can not tick it.
        mentor_only (bool): Only a mentor ticks the step; the tick is the confirmation.
        done (bool): The step is done (for character steps: for every character).
        detail (str | None): Why an automatic step is not done yet.
        link (str | None): Where the member does the step.
        video_url (str | None): Video of the example, set in the Django admin.
        done_at (datetime | None): When the member ticked a manual step.
        confirmed (bool): A mentor confirmed a manual step.
        confirmed_by (str | None): Name of the mentor.
        confirmed_at (datetime | None): When the mentor confirmed it.
        characters (list[ChecklistCharacterSchema] | None): The characters of the step.
    """

    step: str
    label: str
    automatic: bool
    mentor_only: bool = False
    done: bool
    detail: str | None = None
    link: str | None = None
    video_url: str | None = None
    done_at: datetime | None = None
    confirmed: bool = False
    confirmed_by: str | None = None
    confirmed_at: datetime | None = None
    characters: list[ChecklistCharacterSchema] | None = None


class ChecklistSectionSchema(Schema):
    """A group of steps, one per auth."""

    key: str
    title: str
    items: list[ChecklistItemSchema]


class ChecklistSchema(Schema):
    """The checklist of one member."""

    user_id: int
    character_id: int | None = None
    character_name: str
    portrait_url: str | None = None
    is_newbie: bool
    joined_corporation_at: datetime | None = None
    open_count: int
    unconfirmed_count: int
    sections: list[ChecklistSectionSchema]


class ChecklistTickRequest(Schema):
    """Request body to tick or untick a manual step of the own checklist."""

    step: str
    character_id: int | None = None
    done: bool


class ChecklistTickCharactersRequest(Schema):
    """Request body to tick a character step for several own characters at once."""

    step: str
    character_ids: list[int]


class ChecklistConfirmRequest(Schema):
    """Request body of a mentor to confirm a manual step of a member."""

    step: str
    character_id: int | None = None
    confirmed: bool


class ChecklistConfirmAllRequest(Schema):
    """Request body of a mentor to confirm every character of a character step."""

    step: str


class MemberSchema(Schema):
    """A member in the overview of the mentors."""

    user_id: int
    character_id: int | None = None
    character_name: str
    portrait_url: str | None = None
    corporation_name: str | None = None
    joined_corporation_at: datetime | None = None
    is_newbie: bool
    open_count: int
    unconfirmed_count: int


# React Stuff


class ModalSchema(Schema):
    """Schema for modal dialog data."""

    title: str
    text: str
    icon: str
    modal_id: str
    url: str
    color: str | None = None
    buttonText: str | None = None


class MenuLink(Schema):
    """
    Represents a link in the menu.

    Parameters:
        name (str): The name of the menu link.
        link (str | None): The URL or path the menu link points to.
        is_external (bool): Indicates if the link is an external link.
        badge (int | None): Number of issues shown as badge next to the link.
        has_errors (bool): Whether the badge pulses because of active errors.
    """

    name: str
    link: str = None
    is_external: bool = False
    badge: int | None = None
    has_errors: bool = False


class MenuCategory(MenuLink):
    """
    Represents a category in the menu, which can contain multiple links.

    Parameters:
        links (list[MenuLink]): A list of links under this category.
        name (str): The name of the menu category.
        link (str | None): The optional link for the menu category.
    """

    links: list[MenuLink] = None


class MenuModalSchema(Schema):
    """Schema for menu modals, including the onboarding modal."""

    create_onboarding: ModalSchema | None = None


class MenuSchema(Schema):
    """
    Schema for the overall menu, including links and modals.

    Parameters:
        links (list[MenuLink]): The list of links in the menu.
        modals (MenuModalSchema | None): The modals associated with the menu.
    """

    left_links: list[MenuLink] = []
    right_links: list[MenuLink] = []
    modals: MenuModalSchema | None = None
