"""
App Settings
"""

# Django
from django.conf import settings

# Set Naming on Auth Hook
ONBOARDING_APP_NAME = getattr(settings, "ONBOARDING_APP_NAME", "Onboarding")

# Days after joining the corporation in which a member counts as new
ONBOARDING_NEWBIE_DAYS = getattr(settings, "ONBOARDING_NEWBIE_DAYS", 60)

# Task Settings
# Global timeout for tasks in seconds to reduce task accumulation during outages.
ONBOARDING_TASKS_TIME_LIMIT = getattr(
    settings, "ONBOARDING_TASKS_TIME_LIMIT", 1200
)  # 20 minutes

# Maximum Number of Objects processed per run of DJANGO Batch Method
# Controls how many database records are inserted in a single batch operation.
# If you encounter "Got a packet bigger than 'max_allowed_packet' bytes" errors,
# reduce this value (e.g., to 250 or 100).
# Can be increased for better performance if your MySQL max_allowed_packet setting
# is configured higher (default is usually 16-64MB).
ONBOARDING_BULK_BATCH_SIZE = getattr(settings, "ONBOARDING_BULK_BATCH_SIZE", 500)

# Minutes after which a section counts as stale and is fetched from ESI again.
# One entry per update section (see `models/helpers/update_manager.py`).
ONBOARDING_STALE_TYPES = getattr(
    settings,
    "ONBOARDING_STALE_TYPES",
    {
        "corporation_history": 1440,
    },
)
