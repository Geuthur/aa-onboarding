# Standard Library
from types import SimpleNamespace
from unittest.mock import patch

# Django
from django.core.cache import cache
from django.utils import timezone

# Alliance Auth
from allianceauth.services.modules.discord.models import DiscordUser
from allianceauth.services.modules.mumble.models import MumbleUser

# Alliance Auth (External Libs)
from evesde_factory.allianceauth import EveCharacterFactory, EveCorporationInfoFactory
from evesde_factory.utils import add_character_to_user

# AA Onboarding
from onboarding.api.helpers import checklist
from onboarding.models.checklist import ChecklistStep
from onboarding.models.settings import ChecklistSettings
from onboarding.tests import AuthTestCase
from onboarding.tests.testdata.app import UserMainFactory
from onboarding.tests.testdata.member import ChecklistTickFactory, MemberFactory

MODULE_PATH = "onboarding.api.helpers.checklist"


def _items(sections) -> dict:
    """All items of all sections by step."""
    return {item.step: item for section in sections for item in section.items}


@patch(MODULE_PATH + ".get_character_audit_active", return_value=set())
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
                ChecklistStep.CHARACTERS_REGISTERED,
                ChecklistStep.DISCORD,
                ChecklistStep.MUMBLE,
                ChecklistStep.SIGMA_CHARLINK,
                ChecklistStep.SIGMA_DISCORD,
                ChecklistStep.SIGMA_MUMBLE,
                ChecklistStep.GOONFLEET,
            ],
        )

    def test_should_leave_out_services_that_are_not_installed(self, mock_installed, *_):
        mock_installed.side_effect = lambda app: app == checklist.DISCORD_APP

        sections = checklist.build_sections(self.member_user)

        self.assertEqual([item.step for item in sections[0].items], ["discord"])

    def test_characters_registered_should_mark_characters_without_active_audit(
        self, _, mock_active
    ):
        mock_active.return_value = {self.main.character_id}

        item = _items(checklist.build_sections(self.member_user))[
            "characters_registered"
        ]

        self.assertTrue(item.automatic)
        self.assertFalse(item.done)
        self.assertEqual(item.link, checklist.CHARLINK_LINK)
        by_id = {char.character_id: char for char in item.characters}
        self.assertTrue(by_id[self.main.character_id].done)
        self.assertFalse(by_id[self.alt.character_id].done)

    def test_characters_registered_should_be_done_with_all_audits_active(
        self, _, mock_active
    ):
        mock_active.return_value = {self.main.character_id, self.alt.character_id}

        item = _items(checklist.build_sections(self.member_user))[
            "characters_registered"
        ]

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

    def test_mentor_steps_are_done_with_the_tick_of_the_mentor(self, *_):
        user = UserMainFactory()
        # An old tick of the member without confirmation does not count
        ChecklistTickFactory(user=user, step=ChecklistStep.SIGMA_DISCORD)
        ChecklistTickFactory(
            user=user,
            step=ChecklistStep.SIGMA_MUMBLE,
            confirmed_by=self.member_user,
            confirmed_at=timezone.now(),
        )

        items = _items(checklist.build_sections(user))

        self.assertFalse(items["sigma_discord"].done)
        self.assertTrue(items["sigma_discord"].mentor_only)
        self.assertTrue(items["sigma_mumble"].done)
        self.assertTrue(items["sigma_mumble"].mentor_only)
        # Mumble of this auth is another step
        self.assertFalse(items["mumble"].done)

    def test_sigma_charlink_is_ticked_by_the_scan_and_confirmed_by_a_mentor(self, *_):
        user = UserMainFactory()
        main = user.profile.main_character
        alt = EveCharacterFactory()
        add_character_to_user(user, alt)
        ChecklistTickFactory(
            user=user, step=ChecklistStep.SIGMA_CHARLINK, character=main
        )
        ChecklistTickFactory(
            user=user,
            step=ChecklistStep.SIGMA_CHARLINK,
            character=alt,
            confirmed_by=self.superuser,
            confirmed_at=timezone.now(),
        )

        charlink = _items(checklist.build_sections(user))["sigma_charlink"]

        self.assertFalse(charlink.mentor_only)
        self.assertEqual(
            {
                char.character_id: (char.done, char.confirmed)
                for char in charlink.characters
            },
            {main.character_id: (True, False), alt.character_id: (True, True)},
        )
        self.assertTrue(charlink.done)
        self.assertFalse(charlink.confirmed)

    def test_goonfleet_should_list_every_character(self, *_):
        ChecklistTickFactory(
            user=self.member_user, step=ChecklistStep.GOONFLEET, character=self.main
        )

        item = _items(checklist.build_sections(self.member_user))["goonfleet"]

        self.assertFalse(item.done)
        self.assertEqual(item.link, checklist.GOONFLEET_LINK)
        by_id = {char.character_id: char for char in item.characters}
        self.assertTrue(by_id[self.main.character_id].done)
        self.assertFalse(by_id[self.alt.character_id].done)


class TestCountOpen(AuthTestCase):
    @patch(
        MODULE_PATH + ".get_character_audit_active",
        side_effect=lambda chars: {char.character_id for char in chars},
    )
    @patch(MODULE_PATH + ".is_installed", return_value=True)
    def test_should_count_characters_and_unconfirmed_ticks(self, *_):
        # Test Data: two characters, nothing done except one Goonfleet tick
        user = UserMainFactory()
        alt = EveCharacterFactory()
        add_character_to_user(user, alt)
        ChecklistTickFactory(user=user, step=ChecklistStep.GOONFLEET, character=alt)

        # Test Action
        open_count, unconfirmed = checklist.count_open(checklist.build_sections(user))

        # Expected Result: discord, mumble, 2 sigma characters, sigma discord,
        # sigma mumble, 1 goonfleet character open; only the scan tick waits for a mentor
        self.assertEqual(open_count, 7)
        self.assertEqual(unconfirmed, 1)


@patch(MODULE_PATH + ".build_sections", side_effect=lambda user: user)
class TestCountMembersWithOpenPoints(AuthTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.newbie = MemberFactory(user=UserMainFactory())
        cls.veteran = MemberFactory(
            user=UserMainFactory(),
            joined_corporation_at=timezone.now() - timezone.timedelta(days=400),
        )
        cls.done = MemberFactory(user=UserMainFactory())
        # Open and unconfirmed steps per user; build_sections passes the user through
        cls.counts = {
            cls.newbie.user: (3, 0),
            cls.veteran.user: (0, 2),
            cls.done.user: (0, 0),
        }

    def setUp(self):
        cache.delete(checklist.OPEN_MEMBERS_CACHE_KEY)

    def _count_open(self, user):
        return self.counts.get(user, (0, 0))

    def test_should_count_each_account_with_open_points_once(self, *_):
        with patch(MODULE_PATH + ".count_open", side_effect=self._count_open):
            self.assertEqual(checklist.count_members_with_open_points(), 2)

    def test_should_only_count_checked_corporations(self, *_):
        corporation = EveCorporationInfoFactory()
        main = self.veteran.user.profile.main_character
        main.corporation_id = corporation.corporation_id
        main.save()
        ChecklistSettings.get_solo().corporations.add(corporation)

        with patch(MODULE_PATH + ".count_open", side_effect=self._count_open):
            self.assertEqual(checklist.count_members_with_open_points(), 1)

    def test_should_cache_the_count_until_it_is_reset(self, mock_sections):
        with patch(MODULE_PATH + ".count_open", side_effect=self._count_open):
            checklist.count_members_with_open_points()
            calls = mock_sections.call_count
            self.assertEqual(checklist.count_members_with_open_points(), 2)
            self.assertEqual(mock_sections.call_count, calls)

            checklist.reset_members_with_open_points()
            checklist.count_members_with_open_points()
            self.assertGreater(mock_sections.call_count, calls)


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
