# Standard Library
from http import HTTPStatus
from unittest.mock import MagicMock, patch

# Django
from django.urls import reverse

# AA Onboarding
from onboarding.tests import AuthTestCase
from onboarding.tests.testdata.app import UserMainFactory

BUILD_CHECKLIST = "onboarding.api.general.build_checklist"
COUNT_MEMBERS = "onboarding.api.general.count_members_with_open_points"


class TestGeneralApi(AuthTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.api_url = reverse("onboarding:index") + "api/"

    def test_get_user_should_return_user_data_with_basic_access(self):
        # Test Data
        self.client.force_login(self.user)

        # Test Action
        response = self.client.get(self.api_url + "user/")

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertEqual(response.json()["user_id"], self.user.id)
        self.assertFalse(response.json()["is_admin"])

    def test_get_user_should_mark_full_access_as_admin(self):
        # Test Data
        admin = UserMainFactory(
            permissions__=["onboarding.basic_access", "onboarding.full_access"]
        )
        self.client.force_login(admin)

        # Test Action
        response = self.client.get(self.api_url + "user/")

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertTrue(response.json()["is_admin"])

    def test_get_user_should_return_forbidden_without_basic_access(self):
        # Test Data
        no_access = UserMainFactory(permissions__=[])
        self.client.force_login(no_access)

        # Test Action
        response = self.client.get(self.api_url + "user/")

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.FORBIDDEN)

    @patch(BUILD_CHECKLIST)
    def test_get_menu_should_show_the_checklist_with_the_open_steps(
        self, mock_build_checklist
    ):
        # Test Data
        mock_build_checklist.return_value = MagicMock(open_count=3)
        self.client.force_login(self.user)

        # Test Action
        response = self.client.get(self.api_url + "menu/")

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.OK)
        links = response.json()["left_links"]
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]["name"], "Checklist")
        self.assertEqual(links[0]["link"], "/")
        self.assertEqual(links[0]["badge"], 3)
        self.assertTrue(links[0]["has_errors"])
        self.assertEqual(response.json()["right_links"], [])

    @patch(BUILD_CHECKLIST)
    def test_get_menu_should_hide_the_badge_without_open_steps(
        self, mock_build_checklist
    ):
        # Test Data
        mock_build_checklist.return_value = MagicMock(open_count=0)
        self.client.force_login(self.user)

        # Test Action
        response = self.client.get(self.api_url + "menu/")

        # Expected Result
        link = response.json()["left_links"][0]
        self.assertIsNone(link["badge"])
        self.assertFalse(link["has_errors"])

    @patch(COUNT_MEMBERS, return_value=0)
    @patch(BUILD_CHECKLIST)
    def test_get_menu_should_show_members_with_management_access(
        self, mock_build_checklist, _mock_count
    ):
        # Test Data
        mock_build_checklist.return_value = MagicMock(open_count=0)
        for permission in ["onboarding.manage_access", "onboarding.full_access"]:
            with self.subTest(permission=permission):
                manager = UserMainFactory(
                    permissions__=["onboarding.basic_access", permission]
                )
                self.client.force_login(manager)

                # Test Action
                response = self.client.get(self.api_url + "menu/")

                # Expected Result
                links = response.json()["left_links"]
                self.assertEqual(
                    [(link["name"], link["link"]) for link in links],
                    [("Checklist", "/"), ("Members", "/members/")],
                )

    @patch(COUNT_MEMBERS, return_value=5)
    @patch(BUILD_CHECKLIST)
    def test_get_menu_should_show_the_accounts_with_open_points_at_members(
        self, mock_build_checklist, _mock_count
    ):
        # Test Data
        mock_build_checklist.return_value = MagicMock(open_count=0)
        manager = UserMainFactory(
            permissions__=["onboarding.basic_access", "onboarding.manage_access"]
        )
        self.client.force_login(manager)

        # Test Action
        response = self.client.get(self.api_url + "menu/")

        # Expected Result
        members = response.json()["left_links"][1]
        self.assertEqual(members["name"], "Members")
        self.assertEqual(members["badge"], 5)
        self.assertTrue(members["has_errors"])

    @patch(BUILD_CHECKLIST)
    def test_get_menu_should_hide_members_without_management_access(
        self, mock_build_checklist
    ):
        # Test Data
        mock_build_checklist.return_value = MagicMock(open_count=0)
        self.client.force_login(self.user)

        # Test Action
        response = self.client.get(self.api_url + "menu/")

        # Expected Result
        names = [link["name"] for link in response.json()["left_links"]]
        self.assertNotIn("Members", names)

    def test_get_menu_should_return_forbidden_without_basic_access(self):
        # Test Data
        no_access = UserMainFactory(permissions__=[])
        self.client.force_login(no_access)

        # Test Action
        response = self.client.get(self.api_url + "menu/")

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.FORBIDDEN)

    def test_get_menu_should_count_the_open_steps_of_the_real_checklist(self):
        # Test Data
        self.client.force_login(self.user)

        # Test Action
        response = self.client.get(self.api_url + "menu/")

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.OK)
        link = response.json()["left_links"][0]
        self.assertEqual(link["has_errors"], link["badge"] is not None)
