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
from decimal import Decimal

# The repository root holds the testauth settings package
sys.path.insert(0, os.getcwd())

# Django
import django  # noqa: E402

django.setup()

# AA Onboarding App
from onboarding.models import CharacterOwner, CharacterUpdateStatus  # noqa: E402

CHARACTERS = [
    # (character_id, character_name)
    (90000001, "Migration Pilot One"),
    (90000002, "Migration Pilot Two"),
]


def snapshot() -> dict:
    """Return the app data in the database, keyed by EVE IDs."""
    owners = []
    for owner in CharacterOwner.objects.select_related("character").order_by(
        "character__character_id"
    ):
        owners.append(
            {
                "character_id": owner.character.character_id,
                "character_name": owner.character.character_name,
                "active": owner.active,
                "wallet_balance": str(owner.wallet_balance),
                "update_status": sorted(
                    CharacterUpdateStatus.objects.filter(owner=owner).values_list(
                        "section", "is_success"
                    )
                ),
            }
        )
    # JSON round trip, so tuples and lists compare equal
    return json.loads(json.dumps({"owners": owners}))


def seed(path: str) -> None:
    """Create test data under Alliance Auth 5 and write the snapshot."""
    # Alliance Auth (External Libs)
    from evesde_factory.allianceauth import EveCharacterFactory

    for index, (character_id, character_name) in enumerate(CHARACTERS):
        character = EveCharacterFactory(
            character_id=character_id, character_name=character_name
        )
        owner = CharacterOwner.objects.create(
            character=character,
            active=not index,
            wallet_balance=Decimal("1000000.50") + index,
        )
        CharacterUpdateStatus.objects.create(
            owner=owner, section="wallet", is_success=True, error_message=""
        )

    data = snapshot()
    if len(data["owners"]) != len(CHARACTERS):
        sys.exit(f"Seed failed: expected {len(CHARACTERS)} owners, got {data}")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)
    print(f"Seeded {len(CHARACTERS)} characters, snapshot written to {path}")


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
        owner = CharacterOwner.objects.get(character__character_id=character_id)
        if owner.character.pk != character_id:
            sys.exit(
                f"EveCharacter {character_id} has pk {owner.character.pk}, "
                "expected the EVE character ID"
            )
    print(f"Verified {len(actual['owners'])} characters, all data preserved")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("seed", "verify"):
        sys.exit(__doc__)
    {"seed": seed, "verify": verify}[sys.argv[1]](sys.argv[2])
