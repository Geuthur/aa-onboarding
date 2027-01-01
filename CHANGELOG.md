# Changelog

## [In Development] - Unreleased

<!--
> [!NOTE]
>

> [!TIP]
>

> [!IMPORTANT]
>

> [!WARNING]
>

> [!CAUTION]
>

Section Order:

### Added
### Fixed
### Changed
### Removed
-->

<!-- Your changes go here -->

### Fixed

- Development dependencies: `minimatch` 11.0.10 → 11.0.31 in both lockfiles (Dependabot alert GHSA-p9q2-3w37-w9wr, CPU DoS); the app itself is not affected
- Development dependencies: `js-yaml` 4.3.2 → 4.3.3 in the frontend lockfile (Dependabot alert GHSA-2xrw-5p2q-h55j, resource consumption); the app itself is not affected

## [0.3.2] - 2026-12-27

### Changed

- ESI compatibility date raised to `2026-11-19`
- The translation scanner strips TypeScript with Vite; the unmaintained `i18next-scanner-typescript` is removed
- CI: pull requests test the required combinations and Python 3.14 (6 jobs instead of 17); all combinations, Alliance Auth 6 and the migration check run weekly, by hand and in release pull requests

## [0.3.1] - 2026-12-22

> [!IMPORTANT]
>
> Run `migrate` after the update.

### Added

- Alliance Auth: "Activate Discord" has a "Show example" with an explanation and an example video, set in the Django admin (Checklist settings)

## [0.3.0] - 2026-12-22

> [!IMPORTANT]
>
> Run `migrate` after the update. With the SIGMA Auth section switched on, every checked member has one more open step until a mentor ticks SIGMA Mumble.

### Added

- SIGMA Auth: new step "Install Mumble and connect", ticked by a mentor, with an explanation and an example video
- Videos in "Show example" of "All Characters Registered" (Alliance Auth and SIGMA) and Goonfleet with a switch between video and pictures, set in the Django admin (Checklist settings), and an explanation of the screenshot check

### Fixed

- Example pictures no longer run out of the page on a phone
- The SIGMA example describes "Character/Corp Audits" > "Character Audit" > "Add Character" instead of CharLink, the screenshot comes from the "Account List"

### Changed

- Checklist: characters are shown side by side with the open ones first, more than 8 finished characters are folded
- Ruff replaces flake8, isort, black, pyupgrade, yesqa, black-disable-checker, pygrep-hooks and the pre-commit hooks `check-ast`, `debug-statements` and `check-builtin-literals`; `.flake8` and `.isort.cfg` move to `.ruff.toml`; pylint runs on all CPU cores (`--jobs=0`)

## [0.2.1] - 2026-12-20

### Changed

- Frontend: aa-geuthur-react 2.1.0, more contrast for small texts, tables can be sorted with the keyboard, button styles come from the package

## [0.2.0] - 2026-12-20

### Changed

- Frontend: aa-geuthur-react 2.0.1, the language files are revalidated on every page load, so new translations show up without a hard reload

## [0.1.0] - 2026-12-09

### Added

- App scaffold from the aa-example template
- Onboarding checklist: CharLink, Discord and Mumble checked automatically, Sigma Auth and Goonfleet ticked by the member and confirmed by mentors
- All Characters Registered: checked through Character Audit (`CharacterAudit.active`) instead of the CharLink imports
- Goonfleet: scan a screenshot of the GSF Auth characters page in the browser and tick the characters with status OK
- Sigma Auth and Goonfleet sections can be switched off in the Django admin
- Badge with the open checklist steps at the Onboarding entry of the Alliance Auth menu
- Mentors: badge with the accounts that have open or unconfirmed steps (new and old members, 1 per account) at Members and in the Alliance Auth menu
- Corporations and alliances to check can be selected in the checklist settings
- Selected corporations and alliances check every main, also without `basic_access`
- Users whose main is outside the selected corporations and alliances have no open steps and no menu badge; the alts of a checked main stay in the checklist
- Django translation files for cs_CZ, fr_FR, it_IT, ko_KR, nl_NL and pl_PL
- Test: the English translation template must not contain `_plural` keys or a plain key next to its `_one`/`_other` forms (Weblate reports them as duplicate strings)

### Fixed

- Translation template regenerated, so Weblate no longer links to removed source files; Weblate project slug corrected to `allianceauth`
- Log entries show the calling module again (e.g. `onboarding.tasks`) instead of `onboarding.providers` for every message: `AppLogger` names each entry after the module it comes from

### Changed

- Members list opens the checklist with a button instead of a click on the row; checklist buttons use the theme colors
- Goonfleet screenshot scan shows an example of the GSF Auth characters page
- Sigma Auth is ticked by mentors, CharLink once per character; Goonfleet is only ticked by the screenshot scan
- SIGMA Auth: section renamed, All Characters Registered with CharLink example images and Show example next to the step name, ticked by a screenshot scan of the Character Audit (green border per character) and confirmed by mentors
- Goonfleet: link to the characters page of the GSF Auth
- Mentors: Confirm instead of Done for SIGMA Discord, Confirm all per step with characters, Reset for a scanned character without confirmation, no links of the member
- Screenshot scan: reads small text again at a larger size, a wrong letter in a name only counts when Tesseract mixes the two up

<!-- Links -->

[0.1.0]: https://github.com/Geuthur/aa-onboarding/releases/tag/v0.1.0 "v0.1.0"
[0.2.0]: https://github.com/Geuthur/aa-onboarding/compare/v0.1.0...v0.2.0 "v0.2.0"
[0.2.1]: https://github.com/Geuthur/aa-onboarding/compare/v0.2.0...v0.2.1 "v0.2.1"
[0.3.0]: https://github.com/Geuthur/aa-onboarding/compare/v0.2.1...v0.3.0 "v0.3.0"
[0.3.1]: https://github.com/Geuthur/aa-onboarding/compare/v0.3.0...v0.3.1 "v0.3.1"
[0.3.2]: https://github.com/Geuthur/aa-onboarding/compare/v0.3.1...v0.3.2 "v0.3.2"
[in development]: https://github.com/Geuthur/aa-onboarding/compare/v0.3.2...HEAD "In Development"
