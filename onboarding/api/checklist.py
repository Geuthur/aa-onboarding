"""Checklist API endpoints: the own checklist and the overview of the mentors."""

# Standard Library
from http import HTTPStatus

# Third Party
from ninja import NinjaAPI

# Django
from django.core.handlers.wsgi import WSGIRequest
from django.utils import timezone
from django.utils.translation import gettext as _

# Alliance Auth
from allianceauth.authentication.models import User
from allianceauth.eveonline.models import EveCharacter

# AA Onboarding
from onboarding.api import schema
from onboarding.api.helpers.checklist import build_checklist
from onboarding.helpers.eveonline import get_character_portrait_url
from onboarding.managers.general import GeneralManager
from onboarding.models.checklist import ChecklistStep, ChecklistTick
from onboarding.models.member import Member
from onboarding.models.settings import ChecklistSettings
from onboarding.providers import logger


def _validate_step(user: User, step: str, character_id: int | None):
    """
    Check a manual step and its character.

    Returns:
        tuple: (error message or None, EveCharacter or None)
    """
    error = None
    if step not in ChecklistStep.manual_steps():
        error = _("This step can not be ticked")
    elif not ChecklistSettings.get_solo().is_step_enabled(step):
        error = _("This step is switched off")
    if error:
        return error, None

    if step not in ChecklistStep.character_steps():
        if character_id is not None:
            return _("This step has no characters"), None
        return None, None

    if character_id is None:
        return _("This step needs a character"), None

    character = EveCharacter.objects.filter(
        character_id=character_id, character_ownership__user=user
    ).first()
    if character is None:
        return _("Character not found"), None
    return None, character


def _get_member_user(user_id: int) -> User | None:
    """The user of an active member, None if there is none."""
    member = (
        Member.objects.filter(user_id=user_id, active=True)
        .select_related("user")
        .first()
    )
    return member.user if member else None


class ApiEndpoints:
    tags = ["Checklist"]

    def __init__(self, api: NinjaAPI):
        @api.get(
            "checklist/",
            response={
                HTTPStatus.OK: schema.ChecklistSchema,
                HTTPStatus.FORBIDDEN: schema.ErrorSchema,
            },
            tags=self.tags,
            summary="Get the checklist of the user",
        )
        def get_checklist(request: WSGIRequest):
            return HTTPStatus.OK, build_checklist(request.user)

        @api.post(
            "checklist/tick/",
            response={
                HTTPStatus.OK: schema.ChecklistSchema,
                HTTPStatus.BAD_REQUEST: schema.ErrorSchema,
                HTTPStatus.FORBIDDEN: schema.ErrorSchema,
            },
            tags=self.tags,
            summary="Untick a step of the own checklist that the screenshot scan ticked",
        )
        def tick_step(request: WSGIRequest, payload: schema.ChecklistTickRequest):
            error, character = _validate_step(
                request.user, payload.step, payload.character_id
            )
            if not error and payload.step in ChecklistStep.mentor_steps():
                error = _("This step is ticked by a mentor")
            elif not error and payload.done:
                # SIGMA CharLink and Goonfleet: only the screenshot scan ticks, the member can undo it
                error = _("This step is ticked by the screenshot scan")
            if error:
                return HTTPStatus.BAD_REQUEST, {"error": error}

            if payload.done:
                ChecklistTick.objects.get_or_create(
                    user=request.user, step=payload.step, character=character
                )
            else:
                # Unticking removes the confirmation of the mentor as well
                ChecklistTick.objects.filter(
                    user=request.user, step=payload.step, character=character
                ).delete()
            logger.debug(
                "%s set %s (%s) to %s",
                request.user,
                payload.step,
                character,
                payload.done,
            )
            return HTTPStatus.OK, build_checklist(request.user)

        @api.post(
            "checklist/tick-characters/",
            response={
                HTTPStatus.OK: schema.ChecklistSchema,
                HTTPStatus.BAD_REQUEST: schema.ErrorSchema,
                HTTPStatus.FORBIDDEN: schema.ErrorSchema,
            },
            tags=self.tags,
            summary="Tick a character step for several own characters at once",
        )
        def tick_characters(
            request: WSGIRequest, payload: schema.ChecklistTickCharactersRequest
        ):
            # Used by the screenshot scans of the SIGMA and the Goonfleet auth in the frontend
            if payload.step not in ChecklistStep.scan_steps():
                return HTTPStatus.BAD_REQUEST, {
                    "error": _("This step can not be ticked with a screenshot")
                }
            character_ids = set(payload.character_ids)
            characters = list(
                EveCharacter.objects.filter(
                    character_id__in=character_ids,
                    character_ownership__user=request.user,
                )
            )
            if not character_ids or len(characters) != len(character_ids):
                return HTTPStatus.BAD_REQUEST, {"error": _("Character not found")}

            for character in characters:
                ChecklistTick.objects.get_or_create(
                    user=request.user, step=payload.step, character=character
                )
            logger.debug(
                "%s ticked %s for %s characters",
                request.user,
                payload.step,
                len(characters),
            )
            return HTTPStatus.OK, build_checklist(request.user)

        @api.get(
            "members/",
            response={
                HTTPStatus.OK: list[schema.MemberSchema],
                HTTPStatus.FORBIDDEN: schema.ErrorSchema,
            },
            tags=self.tags,
            summary="List the members with their open steps (mentors only)",
        )
        def list_members(request: WSGIRequest, newbies_only: bool = True):
            if not GeneralManager.has_management_access(request.user):
                return HTTPStatus.FORBIDDEN, {"error": _("Permission Denied")}

            members = (
                Member.objects.active()
                .filter(ChecklistSettings.get_solo().checked_users_q("user__"))
                .select_related("user__profile__main_character")
            )
            result = []
            for member in members:
                if newbies_only and not member.is_newbie:
                    continue
                checklist = build_checklist(member.user)
                main = member.main_character
                result.append(
                    schema.MemberSchema(
                        user_id=member.user_id,
                        character_id=checklist.character_id,
                        character_name=checklist.character_name,
                        portrait_url=(
                            get_character_portrait_url(main.character_id, size=32)
                            if main
                            else None
                        ),
                        corporation_name=main.corporation_name if main else None,
                        joined_corporation_at=member.joined_corporation_at,
                        is_newbie=member.is_newbie,
                        open_count=checklist.open_count,
                        unconfirmed_count=checklist.unconfirmed_count,
                    )
                )
            result.sort(key=lambda item: item.character_name.lower())
            return HTTPStatus.OK, result

        @api.get(
            "members/{user_id}/checklist/",
            response={
                HTTPStatus.OK: schema.ChecklistSchema,
                HTTPStatus.FORBIDDEN: schema.ErrorSchema,
                HTTPStatus.NOT_FOUND: schema.ErrorSchema,
            },
            tags=self.tags,
            summary="Get the checklist of a member (mentors only)",
        )
        def get_member_checklist(request: WSGIRequest, user_id: int):
            if not GeneralManager.has_management_access(request.user):
                return HTTPStatus.FORBIDDEN, {"error": _("Permission Denied")}

            user = _get_member_user(user_id)
            if user is None:
                return HTTPStatus.NOT_FOUND, {"error": _("Member not found")}
            return HTTPStatus.OK, build_checklist(user)

        @api.post(
            "members/{user_id}/confirm/",
            response={
                HTTPStatus.OK: schema.ChecklistSchema,
                HTTPStatus.BAD_REQUEST: schema.ErrorSchema,
                HTTPStatus.FORBIDDEN: schema.ErrorSchema,
                HTTPStatus.NOT_FOUND: schema.ErrorSchema,
            },
            tags=self.tags,
            summary="Tick a Sigma step or confirm a Goonfleet character of a member (mentors only)",
        )
        def confirm_step(
            request: WSGIRequest,
            user_id: int,
            payload: schema.ChecklistConfirmRequest,
        ):
            if not GeneralManager.has_management_access(request.user):
                return HTTPStatus.FORBIDDEN, {"error": _("Permission Denied")}

            user = _get_member_user(user_id)
            if user is None:
                return HTTPStatus.NOT_FOUND, {"error": _("Member not found")}

            error, character = _validate_step(user, payload.step, payload.character_id)
            if error:
                return HTTPStatus.BAD_REQUEST, {"error": error}

            if payload.confirmed:
                # The mentor checks the step together with the member,
                # so confirming also ticks a step that is not ticked yet.
                tick = ChecklistTick.objects.get_or_create(
                    user=user, step=payload.step, character=character
                )[0]
                tick.confirmed_by = request.user
                tick.confirmed_at = timezone.now()
            else:
                ticks = ChecklistTick.objects.filter(
                    user=user, step=payload.step, character=character
                )
                if payload.step in ChecklistStep.mentor_steps():
                    # The tick of a mentor step is the confirmation: untick it
                    ticks.delete()
                    return HTTPStatus.OK, build_checklist(user)
                tick = ticks.first()
                if tick is None:
                    return HTTPStatus.OK, build_checklist(user)
                tick.confirmed_by = None
                tick.confirmed_at = None
            tick.save(update_fields=["confirmed_by", "confirmed_at"])
            logger.info(
                "%s set confirmation of %s (%s) for %s to %s",
                request.user,
                payload.step,
                character,
                user,
                payload.confirmed,
            )
            return HTTPStatus.OK, build_checklist(user)
