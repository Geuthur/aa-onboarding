# Standard Library
from unittest.mock import patch

# Django
from django.test import RequestFactory

# AA Onboarding
from onboarding.auth_hooks import OnboardingMenuItem
from onboarding.tests import AuthTestCase
from onboarding.tests.testdata.app import UserMainFactory

MODULE_PATH = "onboarding.auth_hooks"


@patch(MODULE_PATH + ".MenuItemHook.render", return_value="menu")
class TestOnboardingMenuItem(AuthTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.member_user = UserMainFactory()

    def _render(self, user):
        request = RequestFactory().get("/")
        request.user = user
        item = OnboardingMenuItem()
        return item, item.render(request)

    @patch(MODULE_PATH + ".count_open_for_user", return_value=(3, 1))
    @patch(MODULE_PATH + ".build_sections", return_value=[])
    def test_should_show_the_open_steps_as_badge(self, mock_sections, *_):
        item, html = self._render(self.member_user)

        self.assertEqual(html, "menu")
        self.assertEqual(item.count, 3)
        mock_sections.assert_called_once_with(self.member_user)

    @patch(MODULE_PATH + ".count_open_for_user", return_value=(0, 2))
    @patch(MODULE_PATH + ".build_sections", return_value=[])
    def test_should_show_no_badge_without_open_steps(self, *_):
        item, _html = self._render(self.member_user)

        self.assertIsNone(item.count)

    @patch(MODULE_PATH + ".build_sections")
    def test_should_hide_the_menu_without_access(self, mock_sections, mock_render):
        user = UserMainFactory(permissions__=[])

        _item, html = self._render(user)

        self.assertEqual(html, "")
        mock_sections.assert_not_called()
        mock_render.assert_not_called()
