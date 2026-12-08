"""
Seed and verify Onboarding data across the Alliance Auth 5 -> 6 database upgrade.

Usage (from the repository root, DJANGO_SETTINGS_MODULE must be set):
    python .github/scripts/aa6_migration_check.py seed <snapshot.json>
    python .github/scripts/aa6_migration_check.py verify <snapshot.json>

``seed`` runs under Alliance Auth 5 after ``migrate``: it creates test data and
writes a snapshot of it. ``verify`` runs under Alliance Auth 6 after ``migrate``
and compares the data in the database against that snapshot. Records are keyed
by EVE IDs, not by database IDs, because Alliance Auth 6 switches the primary
key of EveCharacter to the EVE character ID.

Copy this file to a new app and adjust ``snapshot()`` and ``seed()`` to its
models: seed every model that references EveCharacter (or another eveonline
model) and snapshot it by EVE ID.
"""

# Standard Library
import json
import os
import sys

# The repository root holds the testauth settings package
sys.path.insert(0, os.getcwd())

# Django
import django  # noqa: E402

django.setup()

# AA Onboarding App
from onboarding.models import ChecklistTick  # noqa: E402

CHARACTERS = [
    # (character_id, character_name)
    (90000001, "Migration Pilot One"),
    (90000002, "Migration Pilot Two"),
]


def snapshot() -> dict:
    """Return the app data in the database, keyed by EVE IDs."""
    ticks = []
    for tick in ChecklistTick.objects.select_related("character", "user").order_by(
        "character__character_id"
    ):
        ticks.append(
            {
                "character_id": tick.character.character_id,
                "character_name": tick.character.character_name,
                "username": tick.user.username,
                "step": tick.step,
                "confirmed": tick.confirmed_at is not None,
            }
        )
    # JSON round trip, so tuples and lists compare equal
    return json.loads(json.dumps({"ticks": ticks}))


def seed(path: str) -> None:
    """Create test data under Alliance Auth 5 and write the snapshot."""
    # Standard Library
    from datetime import datetime, timezone

    # Alliance Auth (External Libs)
    from evesde_factory.allianceauth import EveCharacterFactory, UserFactory

    user = UserFactory(username="migration_user")
    for index, (character_id, character_name) in enumerate(CHARACTERS):
        character = EveCharacterFactory(
            character_id=character_id, character_name=character_name
        )
        ChecklistTick.objects.create(
            user=user,
            step="goonfleet",
            character=character,
            confirmed_at=None if index else datetime(2026, 1, 1, tzinfo=timezone.utc),
        )

    data = snapshot()
    if len(data["ticks"]) != len(CHARACTERS):
        sys.exit(f"Seed failed: expected {len(CHARACTERS)} ticks, got {data}")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)
    print(f"Seeded {len(CHARACTERS)} ticks, snapshot written to {path}")


def verify(path: str) -> None:
    """Compare the data under Alliance Auth 6 with the snapshot."""
    with open(path, encoding="utf-8") as file:
        expected = json.load(file)
    actual = snapshot()
    if actual != expected:
        print("Expected:", json.dumps(expected, indent=2))
        print("Actual:", json.dumps(actual, indent=2))
        sys.exit("Data changed during the Alliance Auth 6 migration")

    # Alliance Auth 6 uses the EVE character ID as primary key of EveCharacter
    for character_id, _ in CHARACTERS:
        tick = ChecklistTick.objects.get(character__character_id=character_id)
        if tick.character.pk != character_id:
            sys.exit(
                f"EveCharacter {character_id} has pk {tick.character.pk}, "
                "expected the EVE character ID"
            )
    print(f"Verified {len(actual['ticks'])} ticks, all data preserved")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("seed", "verify"):
        sys.exit(__doc__)
    {"seed": seed, "verify": verify}[sys.argv[1]](sys.argv[2])
