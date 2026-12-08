"""App Configuration"""

# Django
from django.apps import AppConfig

# AA Onboarding
from onboarding import __version__


class OnboardingConfig(AppConfig):
    """App Config"""

    default_auto_field = "django.db.models.AutoField"
    name = "onboarding"
    label = "onboarding"
    verbose_name = f"Onboarding v{__version__}"
