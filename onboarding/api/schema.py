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


class UserSettingsSchema(Schema):
    disable_notifications: bool


class UserSettingsUpdateRequest(Schema):
    disable_notifications: bool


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


# Character module


class CharacterUpdateStatusSchema(Schema):
    """Update status of one section of a character."""

    section: str
    section_label: str
    is_success: bool | None = None
    has_token_error: bool = False
    error_message: str = ""
    last_run_finished_at: datetime | None = None
    last_update_finished_at: datetime | None = None


class CharacterSchema(Schema):
    """A character owner as shown in the character list."""

    id: int
    character_id: int
    character_name: str
    corporation_id: int
    corporation_name: str
    portrait_url: str
    active: bool
    wallet_balance: float | None = None
    update_status: str
    update_status_label: str
    last_update: datetime | None = None


class CharacterDetailSchema(CharacterSchema):
    """A character owner with the status of every section."""

    sections: list[CharacterUpdateStatusSchema] = []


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
