# AA Onboarding.<a name="aa-onboarding"></a>

Onboarding checklist for new members in Alliance Auth.

______________________________________________________________________

<!-- mdformat-toc start --slug=github --maxlevel=6 --minlevel=1 -->

- [AA Onboarding.](#aa-onboarding)
  - [Features](#features)
  - [Installation](#installation)
    - [Step 1 - Install the Package](#step-1---install-the-package)
    - [Step 2 - Configure Alliance Auth](#step-2---configure-alliance-auth)
    - [Step 3 - Add the Scheduled Tasks](#step-3---add-the-scheduled-tasks)
    - [Step 3.1 - (Optional) Add own Logger File](#step-31---optional-add-own-logger-file)
    - [Step 4 - Migrate & Preload EVE SDE Data](#step-4---migrate--preload-eve-sde-data)
    - [Step 4.1 - Migrate App and collect static](#step-41---migrate-app-and-collect-static)
    - [Step 5 - Setting up Permissions](#step-5---setting-up-permissions)
    - [Step 6 - (Optional) Setting up Compatibilies](#step-6---optional-setting-up-compatibilies)
  - [Frontend Development (React SPA)](#frontend-development-react-spa)
    - [Tech Stack](#tech-stack)
    - [Frontend Makefile Commands](#frontend-makefile-commands)
    - [Local Frontend Development](#local-frontend-development)
  - [Create a New Module](#create-a-new-module)
    - [Backend](#backend)
    - [Frontend](#frontend)
    - [Checklist](#checklist)
  - [Translations](#translations)
  - [Contributing](#contributing)

<!-- mdformat-toc end -->

## Features<a name="features"></a>

A checklist that walks new members through their onboarding:

- **This auth** (checked automatically):
  - **All Characters Registered**: every character has an active audit in Character Audit (corptools, the green tick); characters without one are marked. The step links to CharLink, which adds a character to every app at once
  - **Discord**: a Discord account is linked
  - **Mumble**: a Mumble account exists and has connected at least once
  - A step is left out when its service (corptools, Discord, Mumble) is not installed
- **SIGMA Auth**:
  - **All Characters Registered** (ticked by the screenshot scan, once per character): the member pastes a screenshot of the "Account List" in the Character Audit of the SIGMA Auth; "Sigma Grindset" must be at the top, and every character with a green border (active) is ticked, a red border never counts
  - **Discord** (ticked by a mentor): the mentor checks it together with the member and ticks it
  - **Mumble** (ticked by a mentor): the member activates Mumble on the SIGMA Auth and connects, the mentor ticks it
- **Goonfleet** (ticked by the screenshot scan, once per character): every character is registered; characters that are not registered stay marked, also characters added later. The member can not tick a character by hand, only undo a tick of the scan. The step links to the characters page of the GSF Auth. The member pastes a screenshot of the characters page of the GSF Auth: the browser reads it (Tesseract.js, shipped with the app, the image is not uploaded) and ticks every character with the status "OK"
- **Mentors** (`manage_access`): see the checklists of all members, filter for new members, tick SIGMA Discord and Mumble and confirm the scanned characters of SIGMA and Goonfleet, one by one or with "Confirm all" per step; "Reset" puts a scanned character without confirmation back to open. A scanned character without confirmation is shown as "Not confirmed"
- **Sections**: the SIGMA Auth and Goonfleet sections can be switched off in the Django admin (Onboarding › Checklist settings); the section of this auth is always shown
- **Example videos**: in the same settings, enter an MP4 for "All Characters Registered" and Discord of this auth, for the characters and Mumble of the SIGMA Auth and for Goonfleet; it is shown under "Show example", members can switch between the video and the pictures. Enter an address (`https://…`) or a path on this auth (`/static/…`). Another server must allow embedding: with the header `Cross-Origin-Resource-Policy: same-origin` (default of Wiki.js) the browser blocks the video
- **Checked members**: in the same settings, select the corporations and alliances whose members are checked and listed for mentors, also mains without `basic_access`; without a selection every user with access is checked. Only the main decides: a user whose main is outside the selection has no open steps and no menu badge, while the alts of a checked main stay in the checklist, whatever their corporation
- **New members**: a member counts as new while the main character is in its current corporation for at most `ONBOARDING_NEWBIE_DAYS` days (default 60). The join date comes from the public corporation history (ESI, no token needed) and is updated once a day; until it is known, the member counts as new
- **Menu badge**: the number of open steps of the user; mentors see the number of accounts with open or unconfirmed steps instead, new and old members, at most 1 per account (also at Members in the app menu, cached for 5 minutes)

![Checklist](https://raw.githubusercontent.com/Geuthur/aa-onboarding/master/onboarding/docs/images/preview-1.png)

## Installation<a name="installation"></a>

> [!NOTE]
> AA Onboarding needs at least Alliance Auth v5
> Please make sure to update your Alliance Auth before you install this APP

### Step 1 - Install the Package<a name="step-1---install-the-package"></a>

Make sure you're in your virtual environment (venv) of your Alliance Auth then install the pakage.

```shell
pip install aa-onboarding
```

### Step 2 - Configure Alliance Auth<a name="step-2---configure-alliance-auth"></a>

Configure your Alliance Auth settings (`local.py`) as follows:

```python
INSTALLED_APPS = [
    # other apps
    "eve_sde",  # only if it not already existing
    "onboarding",  # works best together with charlink, corptools, Discord and Mumble
    # other apps?
]

# This line is right below the `INSTALLED_APPS` list, if not already exist!
INSTALLED_APPS = ["modeltranslation"] + INSTALLED_APPS
```

### Step 3 - Add the Scheduled Tasks<a name="step-3---add-the-scheduled-tasks"></a>

To set up the Scheduled Tasks add following code to your `local.py`

```python
if "onboarding" in INSTALLED_APPS:
    CELERYBEAT_SCHEDULE["AA Onboarding :: Update Members"] = {
        "task": "onboarding.tasks.update_all_members",
        "schedule": crontab(minute="0", hour="*/6"),
    }
```

### Step 3.1 - (Optional) Add own Logger File<a name="step-31---optional-add-own-logger-file"></a>

To set up the Logger add following code to your `local.py`
Ensure that you have writing permission in logs folder.

```python
LOGGING["handlers"]["onboarding_file"] = {
    "level": "INFO",
    "class": "logging.handlers.RotatingFileHandler",
    "filename": os.path.join(BASE_DIR, "log/onboarding.log"),
    "formatter": "verbose",
    "maxBytes": 1024 * 1024 * 5,
    "backupCount": 5,
}
LOGGING["loggers"]["extensions.onboarding"] = {
    "handlers": ["onboarding_file"],
    "level": "DEBUG",
}
```

### Step 4 - Migrate & Preload EVE SDE Data<a name="step-4---migrate--preload-eve-sde-data"></a>

AA Onboarding uses EVE SDE data to map IDs to names for EveTypes. You will need to preload some data from SDE once.

```shell
python manage.py migrate eve_sde
python manage.py esde_load_sde
```

### Step 4.1 - Migrate App and collect static<a name="step-41---migrate-app-and-collect-static"></a>

Migrate the app and collect static.

```shell
python manage.py migrate onboarding
python manage.py collectstatic --noinput
```

### Step 5 - Setting up Permissions<a name="step-5---setting-up-permissions"></a>

With the Following IDs you can set up the permissions for the Onboarding

| ID              | Description                      | Details                                                             |
| :-------------- | :------------------------------- | :------------------------------------------------------------------ |
| `basic_access`  | Can access the Onboarding module | Every member with this permission gets a checklist.                 |
| `manage_access` | Can confirm the steps of members | Mentors: see the checklists of all members and confirm their steps. |
| `full_access`   | Full access to Onboarding module | Administrative access with full management permissions.             |

### Step 6 - (Optional) Setting up Compatibilies<a name="step-6---optional-setting-up-compatibilies"></a>

The Following Settings can be setting up in the `local.py`

- ONBOARDING_APP_NAME: `"YOURNAME"` - Set the name of the APP
- ONBOARDING_TASKS_TIME_LIMIT: `1200` - Defines the time (in seconds) a task will timeout
- ONBOARDING_NEWBIE_DAYS: `60` - Days after joining the corporation in which a member counts as new
- ONBOARDING_STALE_TYPES: `{"corporation_history": 1440}` - Minutes after which a section is fetched from ESI again

If you set up ONBOARDING_LOGGER_USE to `True` you need to add the following code below:

## Frontend Development (React SPA)<a name="frontend-development-react-spa"></a>

The user interface of AA Onboarding is built as a modern React Single-Page Application (SPA) located in the `frontend/` directory.

### Tech Stack<a name="tech-stack"></a>

- **Framework**: React 19, TypeScript
- **Shared base**: [`aa-geuthur-react`](https://github.com/Geuthur/aa-geuthur-react) (BaseTable, BaseModal, loaders, menu, hooks, `AuthBase` page layout, API client, i18next setup, user settings, design tokens and styles and its own translation namespace); the app extends it through props and wrappers and never copies its files
- **Bundler & Tooling**: Vite 8 (`@vitejs/plugin-react-swc`)
- **Styles**: `frontend/src/Styles/index.css` imports `aa-geuthur-react/styles.css`, which ships the design tokens (`--aa-*`, `--font-*`), the status indicator (`aa-status-*`) and the shared keyframes; the app only adds tokens the package does not have, overrides of package values (after the `@import`) and its own classes
- **Entry point**: `frontend/src/Main.tsx` calls `initI18n(ProjectName, "<AppName>-root")` from the package (language from the `lang` attribute of the root element, English fallback) and renders the app; it holds no i18next configuration of its own
- **UI Components & Icons**: React-Bootstrap, Lucide Icons (`lucide-react`)
- **Data & Tables**: TanStack React Query (`@tanstack/react-query`), TanStack Table (`@tanstack/react-table`)
- **API Client**: `openapi-fetch` with types generated via `openapi-typescript`
- **Testing**: Vitest with `@testing-library/react` and `jsdom`
- **Localization**: `i18next` & `react-i18next` (12 languages)

### Frontend Makefile Commands<a name="frontend-makefile-commands"></a>

You can control the frontend build, test, and development workflows directly from the repository root:

| Command                        | Description                                                             |
| :----------------------------- | :---------------------------------------------------------------------- |
| `make react-dev`               | Starts the Vite development server with proxy to backend                |
| `make react-build`             | Runs TypeScript compilation (`tsc -b`) and Vite production build        |
| `make react-test`              | Runs Vitest unit tests                                                  |
| `make react-lint`              | Runs ESLint verification                                                |
| `make react-eslint`            | Runs ESLint with automated fixes (`--fix`)                              |
| `make react-test-build`        | Runs build, asset copy, translation sync, and `collectstatic`           |
| `make react-release`           | Runs full release build (build, i18n scan, asset copy, `collectstatic`) |
| `make react-copy-assets`       | Copies Vite production build artifacts to Django's static directory     |
| `make react-copy-translations` | Copies the i18n translations of the app to Django's static directory    |
| `make react-translations`      | Scans source code and updates i18n translation files                    |
| `make react-openapi`           | Exports Django Ninja OpenAPI schema and regenerates TypeScript types    |
| `make react-clean`             | Cleans React build directory                                            |

### Local Frontend Development<a name="local-frontend-development"></a>

1. **Install dependencies**:

   ```shell
   cd frontend
   npm install
   ```

1. **Start Vite development server**:

   ```shell
   # Inside frontend/
   npm run dev

   # Or from repository root:
   make react-dev
   ```

1. **Run tests and linter**:

   ```shell
   make react-test
   make react-lint
   ```

## Create a New Module<a name="create-a-new-module"></a>

The `character` module is the pattern for every new module: an owner model with ESI
sections, its update status, a task, an API and a page. Copy its files, rename
`character` to the name of the module and adapt the fields, sections and columns.

### Backend<a name="backend"></a>

| File                                                                            | Purpose                                                                                                                                                                                                                     |
| :------------------------------------------------------------------------------ | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `onboarding/models/<module>.py`                                                 | The owner model with `UpdateManagerMixin`, `get_esi_scopes()`, `get_token()` and one `update_<section>()` method per section; its `<Module>UpdateStatus(UpdateStatusBaseModel)`                                             |
| `onboarding/models/helpers/update_manager.py`                                   | Shared: add the `<Module>UpdateSection` choices (one value per ESI section) and the stale minutes in `app_settings.ONBOARDING_STALE_TYPES`                                                                                  |
| `onboarding/managers/<module>.py`                                               | `AccessQuerySet`/`AccessManager` subclasses (`visible_to`, `manage_to`), the ESI fetch (`update_<section>_esi` → `update_section_if_changed`) and the update status manager                                                 |
| `onboarding/api/schema.py`                                                      | The Ninja schemas of the module (response and request separately)                                                                                                                                                           |
| `onboarding/api/helpers/<module>.py`                                            | `get_<entity>(request, id, manage=False)` on top of `api/helpers/core.get_object_with_access`                                                                                                                               |
| `onboarding/api/<module>.py`                                                    | `ApiEndpoints` with `tags`, `summary` and every status code in `response`; register it in `onboarding/api/__init__.py`. No check of `basic_access` here: `urls.py` does that for the whole API with `basic_access_required` |
| `onboarding/tasks.py`                                                           | `update_all_<module>s` (periodic) and `update_<module>` (per owner, inside `retry_task_on_esi_error`)                                                                                                                       |
| `onboarding/__init__.py`                                                        | Add the ESI operation ids to `__operations__`                                                                                                                                                                               |
| `onboarding/tests/testdata/<module>.py`                                         | Factories of the module (`aa-evesde-factory` for Alliance Auth objects)                                                                                                                                                     |
| `onboarding/tests/test_models/`, `test_managers/`, `test_api/`, `test_tasks.py` | Tests; ESI calls with `pook` under the real ESI URL                                                                                                                                                                         |

### Frontend<a name="frontend"></a>

| File                                  | Purpose                                                                                    |
| :------------------------------------ | :----------------------------------------------------------------------------------------- |
| `frontend/src/Api/calls/<module>.ts`  | The API calls of the module over `apiClient` and its query keys (`<module>QueryKeys`)      |
| `frontend/src/Api/schema.ts`          | Type aliases of the module schemas from the generated `OpenApi.ts`                         |
| `frontend/src/Components/<Module>/`   | The components of the module, e.g. a table on `BaseTable` from `aa-geuthur-react`          |
| `frontend/src/Pages/<Module>Page.tsx` | The page: `useQuery` for loading, `useMutation` for actions                                |
| `frontend/src/Routing.tsx`            | The route of the page; the menu link comes from `api/general.py`                           |
| `frontend/src/__tests__/...`          | Tests next to the source: calls with `vi.spyOn(apiClient, ...)`, pages with `vi.mock(...)` |

### Checklist<a name="checklist"></a>

1. Backend: models, managers, schema, helpers, endpoints, task and tests; `make migrations`, `make tox-tests`.
1. `make react-openapi` regenerates `openapi.json` and `OpenApi.ts`; commit both.
1. Frontend: calls, components, page, route and tests; `make react-translations`, `make react-test`, `make react-lint`, `make react-build`.
1. `make pre-commit-checks` and an entry in `CHANGELOG.md`.

## Translations<a name="translations"></a>

[![Translations](https://weblate.geuthur.de/widget/allianceauth/aa-onboarding/multi-auto.svg)](https://weblate.geuthur.de/engage/allianceauth/)

The texts of the app live in the namespace `translation` (`frontend/i18n/<lng>/translation.json`). The texts of the shared components live in the namespace `aa-geuthur-react`; the package bundles them and registers them with i18next itself, so the app neither copies nor loads them. Both are translated on Weblate, the package in its own component. The scanner (`make react-translations`) maintains only `en`, which holds the English text as value. The other language files hold only real translations, as Weblate writes them; a missing key falls back to English at runtime (`fallbackLng: "en"`).

Help us translate this app into your language or improve existing translations. Join our team!"

## Contributing<a name="contributing"></a>

You want to improve the project?
Please ensure you read the [Contribution Guidelines]

<!-- MD Links -->

[contribution guidelines]: https://github.com/Geuthur/aa-onboarding/blob/master/CONTRIBUTING.md "Contribution Guidelines"
