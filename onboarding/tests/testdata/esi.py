"""Helpers for ESI tests with pook."""

# Django
from django.core.cache import cache

ESI_BASE_URL = "https://esi.evetech.net"


def corporation_history_url(member) -> str:
    """Return the ESI URL of the corporation history of the main of a member."""
    return (
        f"{ESI_BASE_URL}/characters/"
        f"{member.main_character.character_id}/corporationhistory"
    )


def clear_esi_limits() -> None:
    """Remove the ESI error limit from the cache (the route has no rate limit bucket)."""
    cache.delete("esi_error_limit_reset")
