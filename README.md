# <img src="brand_images/icon.png" width="40"/> BoardGameGeek  (BGG Sync)

<!-- ha-marketplace:exclude-start -->
[![GitHub Release][releases-shield]][releases] [![License][license-shield]](LICENSE) [![hacs_badge](https://img.shields.io/badge/HACS-Default-orange.svg?style=for-the-badge)](https://my.home-assistant.io/redirect/hacs_repository/?owner=seanmccabe&repository=bgg-sync&category=integration) [![Tests](https://img.shields.io/github/actions/workflow/status/seanmccabe/bgg-sync/tests.yaml?style=for-the-badge)](https://github.com/seanmccabe/bgg-sync/actions/workflows/tests.yaml)
<!-- ha-marketplace:exclude-end -->

BoardGameGeek (BGG) integration for Home Assistant. A robust custom component for verifying and tracking plays and collection data. It creates sensors for your play counts and collection, and provides a service to record plays directly from Home Assistant.

<a href="https://boardgamegeek.com">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand_images/dark_logo.png">
    <img alt="Powered by BoardGameGeek" src="brand_images/logo.png" width="200">
  </picture>
</a>

## Features

*   **Game Tracking**: Option to track specific games (by ID) to get dedicated sensors with rich metadata (Box Art, Rank, Year, weight and more)!
*   **Shelf Tracker**: View your full collection as a Home Assistant To-do List.
*   **Device Handling**: Automatically organises entities into two devices: "**{Username}**" for stats/counts and "**{Username}'s Shelf**" for the physical game collection and lists.
*   **Play Logging**: Includes an action to log plays to your BGG account.
*   **Multi-User**: Supports tracking multiple BGG accounts.
*   **Wishlist & Geek Stats Monitoring**: Dedicated sensors to track your H-Index, Unplayed Games (Shelf of Shame), Owned, Previously Owned, Want-to-own, Wishlist and more!
*   **Custom Attributes**: Add custom attributes including `nfc_tag` and `music` to your sensors to track additional information about your games and create amazing automations.
*   **Async BGG Client (`bgg-pi`)**: Powered by [`bgg-pi`](https://github.com/seanmccabe/bgg-pi), a dedicated, fully asynchronous Python client for the BoardGameGeek XML API2.
*   **Authentication Support**: Supports BGG's API Token requirement for data fetching.
*   **Smart Polling**: Updates every 30 minutes to respect BGG's rate limits and server load.
*   **Force Sync**: Includes button entities on both the User and Shelf devices to manually trigger an immediate update.
*   **Diagnostics**: Includes `Sync OK` (`True`/`False`) and `Last Sync` diagnostic sensors to monitor integration health and alert on sync issues.

<!-- ha-marketplace:exclude-start -->
## Installation

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=seanmccabe&repository=bgg-sync&category=integration)

1.  Ensure you have [HACS](https://hacs.xyz/) installed.
2.  Search for "BoardGameGeek" (or BGG Sync) in HACS and download it.
3.  Restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuration

1.  Go to **Settings** > **Devices & Services**.
2.  Click **Add Integration** and search for "BoardGameGeek".
3.  Enter your **BGG Username**.
4.  **API Token (Required for Sensors)**:
    *   Go to [BGG Applications](https://boardgamegeek.com/applications).
    *   Register a new application (e.g., "Home Assistant").
    *   Click "Tokens" and generate a new token.
    *   Paste this token into the configuration dialogue.
5.  **Enable Play Logging**:
    *   Check this box if you want to use the `bgg_sync.record_play` service to log plays to BGG.
6.  **Password**:
    *   Enter your BGG password. This is ONLY required if "Enable Play Logging" is checked.

![Configuration Screenshot](images/add_integration.jpeg)

IF you want to turn on Collection tracking and not just via the to-do list, you will need to enable the "Track Collection" option.

1.  Go to **Settings** > **Devices & Services**.
2.  Search for "BoardGameGeek" and click on it.
3.  Click on the Cog icon for the user you want to enable collection tracking for.
4.  Enable the "Track Collection" option.
5.  Submit.

**Note:** Collection tracking can take a few minutes to populate. In large collections this can create hundreds of sensors, so it may take a while and may cause degradation in performance.

![Collection Screenshot](images/options.jpeg)

## Sensors

![Sensors Screenshot](images/sensors.jpeg)

The integration creates the following entities across two devices:

*   **User Device** (`{Username}`):
    *   `sensor.{username}_plays`: Total number of plays recorded.
        *   *Attributes*: `game`, `bgg_id`, `date`, `comment`, `expansions`, `winners`, `players`, `image` (cached box art of the last played game).
    *   `sensor.{username}_collection`: Total number of owned games in your collection.
    *   `sensor.{username}_h_index`: Your BGG H-Index (number of games $H$ that you have played at least $H$ times each).
    *   `sensor.{username}_{list_type}`: Counts for various collection lists:
        *   `games_owned` (`owned_boardgames`), `expansions_owned` (`owned_expansions`)
        *   `unplayed_games` (`unplayed`), `previously_owned` (`prev_owned`)
        *   `wishlist`, `want_to_play`, `want_to_buy`, `for_trade`, `preordered`
    *   `sensor.{username}_sync_ok` *(Diagnostic)*: Reports `True` when the latest BGG sync succeeded and `False` if an error occurred.
    *   `sensor.{username}_last_sync` *(Diagnostic)*: Timestamp of the last successful sync.
    *   `button.{username}_force_sync` *(Config)*: Manually triggers an immediate BGG sync.
*   **Shelf Device** (`{Username}'s Shelf`):
    *   `sensor.{game_name}`: A rich sensor for each tracked game (shows `Unavailable` if a sync fails before game data is available).
    *   **State**: Total Plays.
    *   **Entity Picture**: Locally cached game box art from BGG (or your custom override).
    *   **Attributes**:
        *   `bgg_id`, `bgg_url`, `image_url`
        *   `rank`, `year`, `weight`, `rating`, `bayes_rating`, `user_rating`
        *   `min_players`, `max_players`, `best_players`, `recommended_players`, `min_age`
        *   `playing_time`, `min_playtime`, `max_playtime`
        *   `categories`, `mechanics`
        *   `users_rated`, `owned_by`, `sub_type` (boardgame/expansion)
        *   `coll_id` (collection ID if owned)
        *   `nfc_tag` (custom), `music` (custom)
        *   `custom_image` (functional, overrides entity picture)
    *   `todo.{username}_s_shelf`: To-do list containing your owned collection.
    *   `sensor.{username}_s_shelf_last_sync` *(Diagnostic)*: Timestamp of the last successful sync.
    *   `button.{username}_s_shelf_force_sync`: Manually triggers an immediate BGG sync.

![Shelf Device Screenshot](images/shelf.jpeg)

![Shelf To-do List Screenshot](images/todo_list_collection.jpeg)

## Services

### `bgg_sync.track_game`

Dynamically adds a game to your tracked list without restarting Home Assistant.

**YAML Example:**

```yaml
service: bgg_sync.track_game
data:
  bgg_id: 822
  nfc_tag: "04-14-98-B2-84-2A-81"
  music: "spotify:playlist:3eFSbK6WDyledAmEvtmb3t"
  custom_image: "/local/boardgames/carcassonne.webp"
```

**Arguments:**

*   `bgg_id` (Required): The BoardGameGeek ID of the game.
*   `nfc_tag` (Optional): A clean tag ID to associate with this game (useful for automations).
*   `music` (Optional): A Spotify URI, URL, or search term for background music.
*   `custom_image` (Optional): A URL or local path (`/local/...`) to override the default BGG box art.
*   `username` (Optional): If you have multiple BGG accounts synced, specify which one this game belongs to.

### `bgg_sync.record_play`

Records a play to your BoardGameGeek account.

**YAML Example:**

```yaml
service: bgg_sync.record_play
data:
  username: "your_bgg_username"
  game_id: 822  # Carcassonne
  date: "2026-01-01"
  length: 60
  comments: "Great game!"
  location: "Home"
  incomplete: false
  nowinstats: false
  players:
    - name: "seanmccabe"
      winner: true
      score: 100
      position: "1"
      colour: "Blue"
      rating: 10
    - name: "Kelly"
      winner: false
      score: 85
      position: "2"
      colour: "Red"
```

**Arguments:**

*   `username` (Required): The BGG username to log the play for (must be configured in the integration).
*   `game_id` (Required): The BGG ID of the game played.
*   `date` (Optional): Date of the play (YYYY-MM-DD). Defaults to today.
*   `length` (Optional): Duration in minutes.
*   `comments` (Optional): Comments about the play.
*   `location` (Optional): Where the game was played (e.g., "Home", "Tabletop Cafe").
*   `incomplete` (Optional): Boolean (true/false). Set to true if the play was not finished.
*   `nowinstats` (Optional): Boolean (true/false). Set to true to exclude this play from win statistics.
*   `players` (Optional): A list of players. Each player can have:
    *   `name`: Display name or BGG Username.
    *   `winner`: Boolean (true/false) for winner status.
    *   `score`: Player score (string or number).
    *   `position`: Starting position or rank (string).
    *   `colour`: Player colour or team (string).
    *   `rating`: Player's rating for the game (1-10 integer).

## Troubleshooting

### Sensors show "Unavailable", `Sync OK` is `False`, or 401/403 Errors
*   Ensure you have provided a valid **API Token**. BGG requires this token for XML API requests. Check your configuration via "Configure" in the Integrations page.
*   Check the **`Sync OK`** diagnostic sensor (`sensor.{username}_sync_ok`) on the User device—if it reports `False`, BGG's API may be temporarily unavailable or returning errors. Game sensors will automatically recover once the next sync succeeds.

### Play Logging fails
The integration uses a specialised API login method. If you change your password, you must update it in the integration options. If logs show "Login failed," ensure your credentials are correct.

### Enable Debug Logging

To help troubleshoot issues, you can enable debug logging via the **Enable Debug Logging** button on the integration page, or by adding the following to your `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.bgg_sync: debug
    bgg_pi: debug
```

## Future Features (Roadmap)

The following features are planned for upcoming releases:
*   **"Hotness" Sensor**: Track the top trending games on BoardGameGeek.
*   **User Stats**: Advanced user metrics including Trade Rating.

---

## Development & Testing

This project includes a comprehensive test suite covering the coordinator, config flow, sensors, and services. We aim for high test coverage (>= 99%) to ensure reliability.

To run the tests locally:

1.  **Install test dependencies**:
    ```bash
    pip install -r requirements_test.txt
    ```

2.  **Run tests with coverage**:
    ```bash
    PYTHONPATH=. pytest --cov=custom_components.bgg_sync --cov-report term-missing tests/
    ```

3.  **Run pre-commit hooks** (Linting & Formatting):
    ```bash
    pre-commit run --all-files
    ```

---

## Disclaimer & Trademarks

**BoardGameGeek (BGG Sync)** is an independent open-source project and is not affiliated with, maintained by, or endorsed by BoardGameGeek, LLC.

* **BoardGameGeek** and **BGG** are registered trademarks of BoardGameGeek, LLC.
* This integration uses the BoardGameGeek XML API2 but is not an official BoardGameGeek product.
* All board game data and imagery provided through this integration are the property of their respective owners and BoardGameGeek.

[releases-shield]: https://img.shields.io/github/release/seanmccabe/bgg-sync.svg?style=for-the-badge
[releases]: https://github.com/seanmccabe/bgg-sync/releases
[license-shield]: https://img.shields.io/github/license/seanmccabe/bgg-sync.svg?style=for-the-badge
