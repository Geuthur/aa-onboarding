# Standard Library
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

# Third Party
from evesde_factory.allianceauth import EveCharacterFactory
from evesde_factory.utils import add_character_to_user

# Django
from django.utils import timezone

# Alliance Auth
from allianceauth.services.modules.discord.models import DiscordUser
from allianceauth.services.modules.mumble.models import MumbleUser

# AA Onboarding
from onboarding.api.helpers import checklist
from onboarding.models.checklist import ChecklistStep
from onboarding.tests import AuthTestCase
from onboarding.tests.testdata.app import UserMainFactory
from onboarding.tests.testdata.member import ChecklistTickFactory, MemberFactory

MODULE_PATH = "onboarding.api.helpers.checklist"


def _items(sections) -> dict:
    """All items of all sections by step."""
    return {item.step: item for section in sections for item in section.items}


@patch(MODULE_PATH + ".get_character_audit_active", return_value=set())
@patch(MODULE_PATH + ".get_charlink_missing", return_value={})
@patch(MODULE_PATH + ".is_installed", return_value=True)
class TestBuildSections(AuthTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.member_user = UserMainFactory()
        cls.main = cls.member_user.profile.main_character
        cls.alt = EveCharacterFactory(character_name="Alt Pilot")
        add_character_to_user(cls.member_user, cls.alt)

    def test_should_have_three_sections(self, *_):
        sections = checklist.build_sections(self.member_user)

        self.assertEqual([s.key for s in sections], ["auth", "sigma", "goonfleet"])
        self.assertEqual(
            list(_items(sections)),
            [
                ChecklistStep.CHARLINK,
                ChecklistStep.CHARACTER_AUDIT,
                ChecklistStep.DISCORD,
                ChecklistStep.MUMBLE,
                ChecklistStep.SIGMA_CHARLINK,
                ChecklistStep.SIGMA_DISCORD,
                ChecklistStep.GOONFLEET,
            ],
        )

    def test_should_leave_out_services_that_are_not_installed(self, mock_installed, *_):
        mock_installed.side_effect = lambda app: app == checklist.DISCORD_APP

        sections = checklist.build_sections(self.member_user)

        self.assertEqual([item.step for item in sections[0].items], ["discord"])

    def test_charlink_should_mark_characters_with_missing_apps(
        self, _, mock_missing, __
    ):
        mock_missing.return_value = {self.alt.character_id: ["Member Audit"]}

        item = _items(checklist.build_sections(self.member_user))["charlink"]

        self.assertFalse(item.done)
        by_id = {char.character_id: char for char in item.characters}
        self.assertTrue(by_id[self.main.character_id].done)
        self.assertFalse(by_id[self.alt.character_id].done)
        self.assertEqual(by_id[self.alt.character_id].missing, ["Member Audit"])

    def test_character_audit_should_mark_characters_without_active_audit(
        self, _, __, mock_active
    ):
        mock_active.return_value = {self.main.character_id}

        item = _items(checklist.build_sections(self.member_user))["character_audit"]

        self.assertTrue(item.automatic)
        self.assertFalse(item.done)
        self.assertEqual(item.link, checklist.CHARACTER_AUDIT_LINK)
        by_id = {char.character_id: char for char in item.characters}
        self.assertTrue(by_id[self.main.character_id].done)
        self.assertFalse(by_id[self.alt.character_id].done)

    def test_character_audit_should_be_done_with_all_audits_active(
        self, _, __, mock_active
    ):
        mock_active.return_value = {self.main.character_id, self.alt.character_id}

        item = _items(checklist.build_sections(self.member_user))["character_audit"]

        self.assertTrue(item.done)

    def test_discord_should_be_done_with_linked_account(self, *_):
        user = UserMainFactory()
        DiscordUser.objects.create(user=user, uid=123456789)

        items = _items(checklist.build_sections(user))

        self.assertTrue(items["discord"].done)
        self.assertFalse(
            _items(checklist.build_sections(self.member_user))["discord"].done
        )

    def test_mumble_needs_account_and_connection(self, *_):
        without_account = _items(checklist.build_sections(self.member_user))["mumble"]
        user = UserMainFactory()
        account = MumbleUser.objects.create(user=user)
        never_connected = _items(checklist.build_sections(user))["mumble"]
        account.last_connect = timezone.now()
        account.save()
        connected = _items(checklist.build_sections(user))["mumble"]

        self.assertFalse(without_account.done)
        self.assertEqual(without_account.detail, "No Mumble account")
        self.assertFalse(never_connected.done)
        self.assertEqual(never_connected.detail, "Mumble account has never connected")
        self.assertTrue(connected.done)

    def test_manual_steps_follow_the_ticks(self, *_):
        user = UserMainFactory()
        ChecklistTickFactory(user=user, step=ChecklistStep.SIGMA_DISCORD)
        ChecklistTickFactory(
            user=user,
            step=ChecklistStep.SIGMA_CHARLINK,
            confirmed_by=self.superuser,
            confirmed_at=timezone.now(),
        )

        items = _items(checklist.build_sections(user))

        self.assertTrue(items["sigma_discord"].done)
        self.assertFalse(items["sigma_discord"].confirmed)
        self.assertTrue(items["sigma_charlink"].confirmed)
        self.assertEqual(
            items["sigma_charlink"].confirmed_by,
            self.superuser.profile.main_character.character_name,
        )

    def test_goonfleet_should_list_every_character(self, *_):
        ChecklistTickFactory(
            user=self.member_user, step=ChecklistStep.GOONFLEET, character=self.main
        )

        item = _items(checklist.build_sections(self.member_user))["goonfleet"]

        self.assertFalse(item.done)
        by_id = {char.character_id: char for char in item.characters}
        self.assertTrue(by_id[self.main.character_id].done)
        self.assertFalse(by_id[self.alt.character_id].done)


class TestCountOpen(AuthTestCase):
    @patch(
        MODULE_PATH + ".get_character_audit_active",
        side_effect=lambda chars: {char.character_id for char in chars},
    )
    @patch(MODULE_PATH + ".get_charlink_missing", return_value={})
    @patch(MODULE_PATH + ".is_installed", return_value=True)
    def test_should_count_characters_and_unconfirmed_ticks(self, *_):
        # Test Data: two characters, nothing done except one Goonfleet tick
        user = UserMainFactory()
        alt = EveCharacterFactory()
        add_character_to_user(user, alt)
        ChecklistTickFactory(user=user, step=ChecklistStep.GOONFLEET, character=alt)

        # Test Action
        open_count, unconfirmed = checklist.count_open(checklist.build_sections(user))

        # Expected Result: discord, mumble, 2 sigma, 1 goonfleet character open
        self.assertEqual(open_count, 5)
        self.assertEqual(unconfirmed, 1)


@patch(MODULE_PATH + ".get_charlink_missing", return_value={})
@patch(MODULE_PATH + ".is_installed", return_value=False)
class TestBuildChecklist(AuthTestCase):
    def test_should_create_member_and_report_newbie(self, *_):
        user = UserMainFactory()

        result = checklist.build_checklist(user)

        self.assertEqual(result.user_id, user.pk)
        self.assertTrue(result.is_newbie)
        self.assertTrue(hasattr(user, "onboarding_member"))
        self.assertEqual(
            result.character_name, user.profile.main_character.character_name
        )

    def test_should_report_old_member(self, *_):
        member = MemberFactory(
            user=UserMainFactory(),
            joined_corporation_at=timezone.now() - timezone.timedelta(days=365),
        )

        result = checklist.build_checklist(member.user)

        self.assertFalse(result.is_newbie)


class TestGetCharlinkMissing(AuthTestCase):
    def test_should_count_default_imports_only(self):
        # Test Data: a fake charlink with one default and one director import
        user = UserMainFactory()
        main = user.profile.main_character
        default_import = SimpleNamespace(
            field_label="Member Audit",
            default_initial_selection=True,
            get_query_id=lambda: "memberaudit_default",
        )
        director_import = SimpleNamespace(
            field_label="Corporation Audit",
            default_initial_selection=False,
            get_query_id=lambda: "corptools_corp",
        )
        character = SimpleNamespace(
            character_id=main.character_id,
            memberaudit_default=False,
            corptools_corp=False,
        )
        utils = ModuleType("charlink.utils")
        utils.get_user_linked_chars = lambda _user: {
            "apps": {
                "memberaudit": SimpleNamespace(imports=[default_import]),
                "corptools": SimpleNamespace(imports=[director_import]),
            },
            "characters": [character],
        }

        # Test Action
        with patch.dict(
            sys.modules, {"charlink": ModuleType("charlink"), "charlink.utils": utils}
        ):
            result = checklist.get_charlink_missing(user)

        # Expected Result
        self.assertEqual(result, {main.character_id: ["Member Audit"]})


class TestGetCharacterAuditActive(AuthTestCase):
    def test_should_return_characters_with_active_audit(self):
        # Test Data: corptools is not installed in the tests, fake its model
        character = EveCharacterFactory()
        model = SimpleNamespace(objects=SimpleNamespace())
        query = SimpleNamespace(
            values_list=lambda *args, **kwargs: [character.character_id]
        )
        calls = []

        def _filter(**kwargs):
            calls.append(kwargs)
            return query

        model.objects.filter = _filter

        # Test Action
        with patch(MODULE_PATH + ".apps.get_model", return_value=model) as get_model:
            result = checklist.get_character_audit_active([character])

        # Expected Result
        get_model.assert_called_once_with("corptools", "CharacterAudit")
        self.assertEqual(result, {character.character_id})
        self.assertEqual(calls, [{"character__in": [character], "active": True}])
