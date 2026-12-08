# Third Party
from ninja import NinjaAPI
from ninja.security import django_auth

# Django
from django.conf import settings

# AA Onboarding
from onboarding import __title__
from onboarding.api import checklist, general

api = NinjaAPI(
    title="Onboarding API",
    version="0.5.0",
    urls_namespace="onboarding:api",
    auth=django_auth,
    openapi_url=settings.DEBUG and "/openapi.json" or "",
)


def setup(ninja_api):
    checklist.ApiEndpoints(ninja_api)
    general.ApiEndpoints(ninja_api)


# Initialize API endpoints
setup(api)
