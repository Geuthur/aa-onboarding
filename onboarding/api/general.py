# Standard Library
from http import HTTPStatus

# Third Party
from ninja import NinjaAPI

# Django
from django.utils.translation import gettext as _

# AA Onboarding
from onboarding.api import schema
from onboarding.api.helpers.checklist import (
    build_checklist,
    count_members_with_open_points,
)
from onboarding.helpers.eveonline import get_character_portrait_url
from onboarding.managers.general import GeneralManager


class ApiEndpoints:
    tags = ["General"]

    def __init__(self, api: NinjaAPI):
        @api.get(
            "menu/",
            response={
                HTTPStatus.OK: schema.MenuSchema,
                HTTPStatus.FORBIDDEN: schema.ErrorSchema,
            },
            tags=self.tags,
            summary="Get Onboarding navigation menu",
        )
        def get_menu(request):
            checklist = build_checklist(request.user)
            left_menu: list[schema.MenuLink] = []
            left_menu.append(
                schema.MenuLink(
                    name=_("Checklist"),
                    link="/",
                    badge=checklist.open_count or None,
                    has_errors=checklist.open_count > 0,
                )
            )
            if GeneralManager.has_management_access(request.user):
                # Accounts with open points, old members too, at most 1 per account
                open_members = count_members_with_open_points()
                left_menu.append(
                    schema.MenuLink(
                        name=_("Members"),
                        link="/members/",
                        badge=open_members or None,
                        has_errors=open_members > 0,
                    )
                )

            right_menu: list[schema.MenuLink] = []
            return schema.MenuSchema(
                left_links=left_menu,
                right_links=right_menu,
            )

        @api.get(
            "user/",
            response={
                HTTPStatus.OK: schema.UserData,
                HTTPStatus.FORBIDDEN: schema.ErrorSchema,
            },
            tags=self.tags,
        )
        def get_user(request):
            try:
                character_id = request.user.profile.main_character.character_id
                character_name = request.user.profile.main_character.character_name
                corporation_id = request.user.profile.main_character.corporation_id
                corporation_name = request.user.profile.main_character.corporation_name
                alliance_id = request.user.profile.main_character.alliance_id
                alliance_name = request.user.profile.main_character.alliance_name
            except AttributeError:
                character_id = 0
                character_name = ""
                corporation_id = 0
                corporation_name = ""
                alliance_id = None
                alliance_name = None

            portrait_url = (
                get_character_portrait_url(
                    character_id=character_id,
                    character_name=character_name,
                    as_html=False,
                )
                if character_id
                else None
            )

            is_admin = GeneralManager.has_management_access(request.user)

            return HTTPStatus.OK, schema.UserData(
                user_id=request.user.id,
                character_id=character_id,
                character_name=character_name,
                corporation_id=corporation_id,
                corporation_name=corporation_name,
                alliance_id=alliance_id,
                alliance_name=alliance_name,
                portrait=portrait_url,
                is_admin=is_admin,
            )
