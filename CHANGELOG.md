# Changelog

All notable changes to this project will be documented in this file.

## [1.4.0] - 2026-12-17

### Added
- **User Device Stats Sensors:** Added `sensor.{username}_h_index` (`BggHIndexSensor`), `sensor.{username}_unplayed` (`Unplayed Games`), and `sensor.{username}_prev_owned` (`Previously Owned`) to the `{Username}` device.
- **Extended Game Sensor Attributes:** Exposed `best_players`, `recommended_players`, `min_age`, `user_rating`, `categories`, and `mechanics` on `BggGameSensor` (`bgg-pi>=0.1.3`).

### Changed
- **Dependencies:** Updated `bgg-pi` requirement to `>=0.1.3`.

### Removed
- **Deprecated Game Attributes:** Removed `stddev` and `median` from `BggGameSensor.extra_state_attributes`.

## [1.3.4] - 2026-12-11

### Added
- **Home Assistant Marketplace Metadata:** Added `"connectivity": ["cloud"]` to `manifest.json` and wrapped GitHub-only badges and HACS installation instructions in `README.md` with `ha-marketplace:exclude` markers.
- **Home Assistant 2026.12 `UpdateFailedUnreachable` Support:** Updated `BggDataUpdateCoordinator` to raise `UpdateFailedUnreachable` on BGG API communication errors, with a backwards-compatible `ImportError` fallback to `UpdateFailed` for older Home Assistant versions.

## [1.3.3] - 2026-12-09

### Fixed
- **Home Assistant 2026.10 `async_get_device` Deprecation:** Switched parent device lookup in `build_shelf_device_info` from deprecated `async_get_device` to `async_get_device_by_identifier`.

## [1.3.2] - 2026-12-09

### Changed
- **Minimum Home Assistant Version:** Set the minimum Home Assistant version to `2026.10.0` in `hacs.json`.

### Fixed
- **Home Assistant 2026.10 `via_device` Deprecation:** Registered the parent user device in `device_registry` during `async_setup_entry` and migrated child shelf devices (`BggShelfForceSyncButton`, `BggShelfLastSyncSensor`, `BggGameSensor`, `BggCollectionTodoList`) from `via_device` to `via_device_id`.

## [1.3.1] - 2026-11-07

### Added
- **Sync OK Diagnostic Sensor:** Added a `Sync OK` diagnostic sensor (`sensor.{username}_sync_ok`) on the User device that reports `True` when the latest BGG sync succeeded and `False` if any API endpoint failed, making it easy to monitor and alert on sync issues.

### Fixed
- **Cloudflare 403 Responses:** Upgraded to `bgg-pi>=0.1.2` and configured explicit `BGGSync` `User-Agent` identification (`BGGSync/1.3.1 (+https://github.com/seanmccabe/bgg-sync)`) with `Accept: application/xml` headers to prevent Cloudflare `403 Forbidden` responses on BoardGameGeek's XML API (#11, #12).
- **Unavailable State & Name Preservation on Sync Failure:** Game sensors now keep their real names from the Home Assistant Entity Registry (rather than falling back to `BGG Game <id>`), automatically heal any existing `BGG Game <id>` registry names once BGG responds, and report `Unavailable` instead of a misleading `0` play count when a sync fails.
- **Resilience During API Outages:** Preserved previously fetched collection, play counts, and game details in `BggDataUpdateCoordinator` when BoardGameGeek API endpoints return non-200 errors (`403`, `500`), and skipped per-game play fetches when the Plays API is unavailable to avoid log spam.
- **CI / GitHub Actions:** Updated GitHub Actions (`actions/checkout@v7`, `actions/setup-python@v7`) to target Node.js 24 and added Dependabot configuration.

## [1.3.0] - 2026-11-07

### Changed
- **Device Separation:** Split entities into two separate devices:
    - **{Username}:** Contains user stats (plays, collection counts, last sync).
    - **{Username}'s Shelf:** Contains individual game sensors and the shelf To-do list.
- **New Shelf Controls:** Added a duplicate "Last Sync" sensor and "Force Sync" button specifically to the Shelf device for convenience.
- **Architectural Rewrite:** Replaced internal API logic with the newly created, standalone `bgg-pi` Python package (`v0.1.1`). This isolates all BGG API interactions into a dedicated library.
- **Service Stability:** The integration now leverages `bgg-pi` for all network operations. This client is built from the ground up with `aiohttp` to be fully asynchronous and non-blocking.
- **Reliability:** By offloading API complexity to an external library with its own 100% test coverage, the integration core is leaner and more robust. `bgg-sync` itself maintains 100% coverage on the integration layer.
- **Internal Cleanup:** Refactored `coordinator.py` to use a helper method for game data mapping, strictly enforcing DRY principles and Type Hinting.

## [1.2.3] - 2026-02-22

### Fixed
- **Track Game Updates:** Fixed an issue where using the `track_game` service to update custom attributes (like `nfc_tag`, `music`, or `custom_image`) required a forced reload of the integration to take effect (#7).

## [1.2.2] - 2026-01-18

### Added
- **Local Image Caching:** Game images (and custom overrides) are now downloaded and cached locally in `/config/www/bgg_images/`. This significantly improves image loading reliability and speed in the Home Assistant dashboard.
- **Image Optimisation:** Cached images are now automatically resized to a maximum of 500x500 pixels. This drastically reduces memory usage and dashboard load times, preventing crashes when displaying large collections.
- **Improved Custom Image Support:** Setting a `custom_image` for a game now handles the download and caching process automatically, ensuring your custom art is always displayed correctly even if the original URL is external.

### Fixed
- **API Stability:** Implemented intelligent rate limiting and automatic retries for BoardGameGeek API requests. This resolves `429 Too Many Requests` errors that could occur when syncing large collections, ensuring data updates are much more reliable.
- **Image Loading:** Fixed an issue where game box art images would fail to load in Home Assistant because of whitespace characters in the URLs returned by the BoardGameGeek API.
- **Todo List Name:** Removed duplicate "Shelf" from the Todo list entity name (e.g., prevented "User's Shelf Shelf").
- **Sensor Availability:** Fixed a critical bug where sensors for games tracked via service calls (but not in the BGG collection) would become "Unavailable" after a configuration update or restart.
- **Attribute Persistence:** Fixed an issue where custom attributes (NFC tags, Music links, Custom Images) for tracked games were lost upon integration reload.

### Changed
- **Australian Localisation:** Updated the `record_play` service to accept `colour` in addition to `color` for player details, allowing for correct Australian/British spelling.

## [1.2.1] - 2026-01-16

### Changed
- **Device Naming:** Updated device name to be just the BGG username (e.g. `seanmccabe`) instead of `BGG Sync {username}` for cleaner integration.
- **Documentation:** Updated README with HACS installation verification and additional details.

## [1.2.0] - 2026-01-11

### Added
- **Force Sync Button:** Added a button entity to manually trigger a synchronisation with BoardGameGeek.
- **Last Sync Sensor:** Added a diagnostic sensor (`bgg_last_sync`) to track the timestamp of the last successful data fetch.
- **String Localisation:** Added friendly localised names for the services.
- **Player Details in Recording:** The `record_play` service now supports passing player names, winners, scores, positions, colours, and ratings to BoardGameGeek.
- **Enhanced Recording Metadata:** Added support for `location`, `incomplete`, and `nowinstats` flags in the `record_play` service.

### Changed
- **Asyncio Migration:** Fully migrated all network calls to `aiohttp` to prevent thread blocking.
- **Plays Sensor Attributes:** The `last_play` attribute is now "flattened" into top-level attributes on the Plays sensor:
    - `game`
    - `bgg_id`
    - `date`
    - `comment` (Cleaned of BBCode)
    - `expansions` (Extracted from comment text)
    - `winners` (List of winners' names)
    - `players` (List of players' usernames or names)
    - `image` (Fetched from game metadata if available)
    - *NOTE:* The original nested `last_play` attribute dictionary has been removed.
- **Dependencies:** Removed `requests` dependency.
- **Cleaned Up:** Improved code comments and removed unused imports.
- **Removed:** `search_spotify` from the service schema.

### Fixed
- **Clean Attribute Text**: Fixed issue where BGG BBCode tags (e.g. `[thing=...]`) were appearing in sensor attributes (last play comments).
- **Track Game Service:** Fixed an issue where using the `track_game` service could cause existing sensors to become unavailable if BGG returned a processing status (202).


## [1.1.1] - 2026-01-11

### Changed
- **Branding**: Updated integration name to "BoardGameGeek" for consistency.
- **Timezone Accuracy**: `record_play` service now uses Home Assistant's local time instead of UTC to ensure plays are logged on the correct date.
- **Attribution**: Added "Data provided by BoardGameGeek" attribution to all entities.

## [1.1.0] - 2026-01-10

### Added
- **Collection Tracking**: New option to track your entire BGG collection as individual sensors.
- **Rich Metadata Refinement**: Added parsing for `min_players`, `max_players`, `min_playtime`, `max_playtime`, `sub_type`, `year`, `rank`, `weight`.
- **Game Tracking Service**: Enhanced `bgg_sync.track_game` service to support adding `nfc_tag` and `music` attributes to specific games.
- **Dynamic Icons**: Game sensors now display the game's box art (via `entity_picture`) if available, falling back to the dice icon.
- **Configuration**: Added "Track Collection" toggle in Options Flow.

### Changed
- **API Performance**: Optimized batch sizing (reduced to 20) for BGG API requests to prevent "400 Bad Request" errors on large collections.
- **Translations**: Improved UI labels for configuration options.
- **Attributes**: Renamed `subtype` to `sub_type` and fixed `coll_id` to only appear when relevant.
- **Reliability**: Achieved 100% test coverage and implemented strict linting (ruff) to ensure robustness and code quality.

### Fixed
- Fixed issue where game attributes (Weight, Rating, etc.) were showing as "Unknown" due to XML parsing errors.
- Fixed issue where service calls to `track_game` with `tag` or `playlist` aliases were ignored (now strictly `nfc_tag` and `music`).
- Fixed multi-user collection tracking support.

## [1.0.0] - 2024-01-01

### Added
- Initial Release.
- Basic BGG user stats (Plays, Collection Count).
- `record_play` service.
- Todo list integration.
