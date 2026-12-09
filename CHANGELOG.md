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

### Changed

- Members list opens the checklist with a button instead of a click on the row; checklist buttons use the theme colors
- Goonfleet screenshot scan shows an example of the GSF Auth characters page
- Migrations squashed into a single `0001_initial` (no release yet)
- Sigma Auth is ticked by mentors, CharLink once per character; Goonfleet is only ticked by the screenshot scan
- SIGMA Auth: section renamed, CharLink step named All Characters Registered with CharLink example images; Show example next to the step name, also for All Characters Registered of this auth
- SIGMA Auth: All Characters Registered is ticked by a screenshot scan of the Character Audit (green border per character) and confirmed by mentors
- Goonfleet: link to the characters page of the GSF Auth
- Mentors: Confirm instead of Done for SIGMA Discord, Confirm all per step with characters, Reset for a scanned character without confirmation, no links of the member
- Screenshot scan: reads small text again at a larger size, a wrong letter in a name only counts when Tesseract mixes the two up

### Fixed

- Translation template regenerated, so Weblate no longer links to removed source files; Weblate project slug corrected to `allianceauth`

<!-- Links -->

[in development]: https://github.com/Geuthur/aa-onboarding/commits/master "In Development"
