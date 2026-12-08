"""Hook into Alliance Auth"""

# Django
from django.utils.translation import gettext_lazy as _

# Alliance Auth
from allianceauth import hooks
from allianceauth.services.hooks import MenuItemHook, UrlHook

# AA Onboarding
from onboarding import app_settings, urls
from onboarding.managers.general import GeneralManager


class OnboardingMenuItem(MenuItemHook):
    """This class ensures only authorized users will see the menu entry"""

    def __init__(self):
        super().__init__(
            f"{app_settings.ONBOARDING_APP_NAME}",
            "fas fa-book fa-fw",
            "onboarding:index",
            navactive=["onboarding:"],
        )

    def render(self, request):
        if GeneralManager.has_basic_access(request.user):
            return MenuItemHook.render(self, request)
        return ""


@hooks.register("menu_item_hook")
def register_menu():
    """Register the menu item"""

    return OnboardingMenuItem()


@hooks.register("url_hook")
def register_urls():
    """Register app urls"""

    return UrlHook(urls, "onboarding", r"^onboarding/")
