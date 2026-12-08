# AA Onboarding
from onboarding.api.helpers import core
from onboarding.models.member import Member
from onboarding.tests import AuthTestCase
from onboarding.tests.testdata.member import MemberFactory


class TestCoreHelpers(AuthTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.owner = MemberFactory(user=cls.user)
        cls.other_owner = MemberFactory()

    def test_get_object_with_access_should_return_own_object(self):
        # Test Data
        request = self.factory.get("/")
        request.user = self.user

        # Test Action
        perms, obj = core.get_object_with_access(
            request, Member.objects, pk=self.owner.pk
        )

        # Expected Result
        self.assertTrue(perms)
        self.assertEqual(obj, self.owner)

    def test_get_object_with_access_should_deny_foreign_object(self):
        # Test Data
        request = self.factory.get("/")
        request.user = self.user

        # Test Action
        perms, obj = core.get_object_with_access(
            request, Member.objects, manage=True, pk=self.other_owner.pk
        )

        # Expected Result
        self.assertFalse(perms)
        self.assertEqual(obj, self.other_owner)

    def test_get_object_with_access_should_return_none_for_missing_object(self):
        # Test Data
        request = self.factory.get("/")
        request.user = self.user

        # Test Action
        perms, obj = core.get_object_with_access(request, Member.objects, pk=999999)

        # Expected Result
        self.assertFalse(perms)
        self.assertIsNone(obj)
