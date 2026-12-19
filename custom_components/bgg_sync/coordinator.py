"""Coordinator for BGG Sync integration."""
from __future__ import annotations

import logging
from typing import Any
from datetime import timedelta

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

try:
    from homeassistant.helpers.update_coordinator import UpdateFailedUnreachable
except ImportError:
    UpdateFailedUnreachable = UpdateFailed
from homeassistant.util import dt as dt_util

from bgg_pi import BggClient
from .const import (
    BGG_URL,
    DOMAIN,
    IMAGE_CACHE_DIR,
    CONF_CUSTOM_IMAGE,
    USER_AGENT,
)
import os
from PIL import Image
import io

_LOGGER = logging.getLogger(__name__)


def build_shelf_device_info(coordinator: BggDataUpdateCoordinator) -> DeviceInfo:
    """Build DeviceInfo for the user's shelf child device."""
    via_device_id: str | None = None
    hass = getattr(coordinator, "hass", None)
    config_entry = getattr(coordinator, "config_entry", None)
    config_entry_id = getattr(config_entry, "entry_id", None)
    if (
        isinstance(hass, HomeAssistant)
        and dr.DATA_REGISTRY in hass.data
        and isinstance(config_entry_id, str)
    ):
        parent = dr.async_get(hass).async_get_device_by_identifier(
            (DOMAIN, coordinator.username), config_entry_id
        )
        if parent is not None:
            via_device_id = parent.id

    info = DeviceInfo(
        identifiers={(DOMAIN, f"{coordinator.username}_shelf")},
        name=f"{coordinator.username}'s Shelf",
        manufacturer="BoardGameGeek",
        model="Board Game Collection",
        configuration_url=f"{BGG_URL}/collection/user/{coordinator.username}",
    )
    if via_device_id is not None:
        info["via_device_id"] = via_device_id
    return info


class BggDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching BGG data."""

    def __init__(
        self,
        hass: HomeAssistant,
        username: str,
        password: str | None,
        api_token: str | None,
        game_ids: list[int],
        game_data: dict | None = None,
        config_entry: Any | None = None,
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=f"BGG Data - {username}",
            update_interval=timedelta(minutes=30),
        )
        self.username = username
        self.game_ids = game_ids
        # Normalize game_data keys to ints
        self.game_data = {}
        if game_data:
            for k, v in game_data.items():
                try:
                    self.game_data[int(k)] = v
                except ValueError:
                    continue

        session = async_get_clientsession(hass)
        self.client = BggClient(
            session, username, password, api_token, user_agent=USER_AGENT
        )

    @staticmethod
    def _map_item_to_game(item: dict[str, Any]) -> dict[str, Any]:
        """Map API item to internal game object."""
        out = {
            "bgg_id": item.get("objectid") or item.get("id"),
            "name": item.get("name"),
            "image": item.get("image"),
            "thumbnail": item.get("thumbnail"),
            "year": item.get("yearpublished"),
            "sub_type": item.get("type") or item.get("subtype"),
            "min_players": item.get("minplayers"),
            "max_players": item.get("maxplayers"),
            "best_players": item.get("best_players"),
            "recommended_players": item.get("recommended_players"),
            "min_age": item.get("minage"),
            "playing_time": item.get("playingtime"),
            "min_playtime": item.get("minplaytime"),
            "max_playtime": item.get("maxplaytime"),
            "rank": item.get("rank"),
            "rating": item.get("rating"),
            "bayes_rating": item.get("bayes_rating"),
            "user_rating": item.get("user_rating"),
            "weight": item.get("weight"),
            "users_rated": item.get("users_rated"),
            "categories": item.get("categories"),
            "mechanics": item.get("mechanics"),
            "owned_by": item.get("numowned") or item.get("owned"),
            "coll_id": item.get("collid"),
        }
        if "numplays" in item:
            out["numplays"] = str(item["numplays"])
        return out

    async def _download_image(self, url: str, game_id: int) -> str | None:
        """Download image and save locally, returning local path."""
        if not url:
            return None

        # Determine file path
        try:
            # Create www/bgg_images dir if not exists
            # Note: We must ensure we are writing to a path that HA can serve
            # In HA, hass.config.path("www") maps to /local/
            www_dir = self.hass.config.path("www")
            cache_dir = os.path.join(www_dir, IMAGE_CACHE_DIR)

            # Ensure directory exists (sync op, but fast/rare)
            if not os.path.exists(cache_dir):
                await self.hass.async_add_executor_job(os.makedirs, cache_dir)

            # Parse extension
            ext = "jpg"
            if ".png" in url.lower():
                ext = "png"
            elif ".webp" in url.lower():
                ext = "webp"

            filename = f"{game_id}.{ext}"
            file_path = os.path.join(cache_dir, filename)
            meta_path = f"{file_path}.url"

            # Check if we have a valid cache
            cached_url = None
            if os.path.exists(meta_path) and os.path.exists(file_path):

                def read_meta():
                    with open(meta_path) as f:
                        return f.read().strip()

                try:
                    cached_url = await self.hass.async_add_executor_job(read_meta)
                except Exception:
                    pass

            # If file exists and URL matches, return local path
            if cached_url == url:
                return f"/local/{IMAGE_CACHE_DIR}/{filename}"

            # Download
            session = async_get_clientsession(self.hass)
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36"
            }
            async with session.get(url, headers=headers, timeout=15) as resp:
                if resp.status == 200:
                    data = await resp.read()

                    # Write file and metadata in executor
                    def write_file():
                        # Optimize image size
                        try:
                            with Image.open(io.BytesIO(data)) as img:
                                # Convert to RGB if necessary (e.g. PNG with transparency to JPG)
                                # But we want to keep transparency if PNG.
                                # Just resize.
                                img.thumbnail((500, 500))
                                img.save(file_path, optimize=True, quality=85)
                        except Exception as e:
                            _LOGGER.warning(
                                f"Error resizing image {game_id}, saving original: {e}"
                            )
                            with open(file_path, "wb") as f:
                                f.write(data)

                        with open(meta_path, "w") as f:
                            f.write(url)

                    await self.hass.async_add_executor_job(write_file)
                    _LOGGER.debug("Downloaded image for game %s", game_id)
                    return f"/local/{IMAGE_CACHE_DIR}/{filename}"
                else:
                    _LOGGER.warning(
                        "Failed to download image for %s: %s", game_id, resp.status
                    )
                    return None

        except Exception as e:
            _LOGGER.warning(f"Error caching image for {game_id}: {e}")
            return None

    async def _cache_images(self, data: dict):
        """Download images for all games in details."""
        details = data.get("game_details", {})

        # We limit concurrency to avoid blocking too much
        # But for now, let's just do it sequentially or simple gather if list isn't huge?
        # A simple sequential check is safer for start

        for g_id, info in details.items():
            # Determine source URL: Custom overrides BGG
            # game_data keys are normalized to int in init
            custom_img = self.game_data.get(g_id, {}).get(CONF_CUSTOM_IMAGE)

            img_url = custom_img or info.get("image")

            if img_url and not img_url.startswith("/local/"):
                # Check if we already have it in a previous run?
                # We re-check file existence in _download_image so it's idempotent
                local_path = await self._download_image(img_url, g_id)
                if local_path:
                    # Update the data dict to point to local
                    data["game_details"][g_id]["original_image"] = img_url
                    data["game_details"][g_id]["image"] = local_path
                    # Also update thumbnail fallback?
                    data["game_details"][g_id]["thumbnail"] = local_path

        return

    async def _async_update_data(self):
        """Fetch data from BGG."""
        if (
            self.client.password
            and not self.client.logged_in
            and not self.client.api_token
        ):
            await self.client.login()

        try:
            prev = self.data or {}
            prev_plays = prev.get("game_plays", {})
            data = {
                "total_plays": prev.get("total_plays", 0),
                "last_play": dict(prev.get("last_play") or {}),
                "total_collection": prev.get("total_collection", 0),
                "h_index": prev.get("h_index", 0),
                "game_plays": {},
                "collection": {},
                "game_details": {
                    k: dict(v) for k, v in prev.get("game_details", {}).items()
                },
                "counts": {
                    "owned": 0,
                    "owned_boardgames": 0,
                    "owned_expansions": 0,
                    "unplayed": 0,
                    "prev_owned": 0,
                    "wishlist": 0,
                    "want_to_play": 0,
                    "want_to_buy": 0,
                    "for_trade": 0,
                    "preordered": 0,
                },
            }

            # 1. Fetch Plays
            plays_resp = await self.client.fetch_plays()
            plays_ok = plays_resp["status"] == 200
            if plays_ok:
                data["total_plays"] = plays_resp["total"]
                if plays_resp["last_play"]:
                    data["last_play"] = plays_resp["last_play"]
            elif plays_resp["status"] == 202:
                _LOGGER.info(
                    "BGG is generating play data for %s, will try again next poll",
                    self.username,
                )
            elif plays_resp["status"] == 401:
                _LOGGER.error(
                    "BGG API 401 Unauthorised for %s. Ensure you have a valid API Token configured.",
                    self.username,
                )
            else:
                _LOGGER.warning(
                    "Plays API returned status %s for %s",
                    plays_resp["status"],
                    self.username,
                )

            # 2. Fetch Collection
            all_items = []
            collection_ok = True
            for subtype in ["boardgame", "boardgameexpansion"]:
                coll_resp = await self.client.fetch_collection(subtype)
                if coll_resp["status"] == 200:
                    all_items.extend(coll_resp["items"])
                elif coll_resp["status"] == 202:
                    _LOGGER.info(
                        "BGG is (202) generating collection data for %s (%s)",
                        self.username,
                        subtype,
                    )
                    raise UpdateFailed("BGG is processing collection, retrying later")
                else:
                    collection_ok = False
                    _LOGGER.warning(
                        "Collection API returned status %s for %s (%s)",
                        coll_resp["status"],
                        self.username,
                        subtype,
                    )

            if collection_ok:
                for item in all_items:
                    g_id = item["objectid"]
                    subtype = item["subtype"]
                    game_obj = self._map_item_to_game(item)
                    plays_count = int(game_obj["numplays"])

                    if item["own"]:
                        data["counts"]["owned"] += 1
                        if subtype == "boardgame":
                            data["counts"]["owned_boardgames"] += 1
                            if plays_count == 0:
                                data["counts"]["unplayed"] += 1
                        elif subtype == "boardgameexpansion":
                            data["counts"]["owned_expansions"] += 1

                    if item.get("prevowned"):
                        data["counts"]["prev_owned"] += 1
                    if item["wishlist"]:
                        data["counts"]["wishlist"] += 1
                    if item["wanttoplay"]:
                        data["counts"]["want_to_play"] += 1
                    if item["wanttobuy"]:
                        data["counts"]["want_to_buy"] += 1
                    if item["fortrade"]:
                        data["counts"]["for_trade"] += 1
                    if item["preordered"]:
                        data["counts"]["preordered"] += 1

                    data["game_details"][g_id] = game_obj
                    if item["own"]:
                        data["collection"][g_id] = game_obj
                    data["game_plays"][g_id] = plays_count

                data["total_collection"] = data["counts"]["owned"]
            elif prev:
                data["collection"] = {
                    k: dict(v) for k, v in prev.get("collection", {}).items()
                }
                data["counts"] = dict(prev.get("counts", data["counts"]))
                data["game_plays"] = dict(prev_plays)

            # 3. Fetch Specific Game Plays
            if plays_ok:
                for game_id in self.game_ids:
                    if game_id not in data["game_plays"]:
                        count = await self.client.fetch_game_plays(game_id)
                        data["game_plays"][game_id] = count

            if collection_ok or plays_ok:
                play_counts = sorted(data["game_plays"].values(), reverse=True)
                data["h_index"] = sum(
                    1 for idx, count in enumerate(play_counts, start=1) if count >= idx
                )

            # 4. Fetch Rich Game Details
            all_ids = set(self.game_ids)
            all_ids.update(data["collection"].keys())
            all_ids_list = list(all_ids)

            BATCH_SIZE = 20
            for i in range(0, len(all_ids_list), BATCH_SIZE):
                batch_ids = all_ids_list[i : i + BATCH_SIZE]
                details = await self.client.fetch_thing_details(batch_ids)

                for item in details:
                    new_data = self._map_item_to_game(item)
                    g_id = new_data["bgg_id"]

                    existing = data["game_details"].get(g_id, {})

                    updates = {k: v for k, v in new_data.items() if v is not None}
                    existing.update(updates)

                    data["game_details"][g_id] = existing

            # 5. Cache Images Locally
            await self._cache_images(data)

            sync_ok = plays_ok and collection_ok
            data["sync_ok"] = sync_ok
            data["last_sync"] = dt_util.now() if sync_ok else prev.get("last_sync")
            return data

        except UpdateFailed:
            raise
        except Exception as err:
            _LOGGER.error(
                "Error communicating with BGG API for %s: %s", self.username, err
            )
            raise UpdateFailedUnreachable(
                f"Error communicating with BGG API: {err}"
            ) from err
