"""Polls Moolah's /summary endpoint and shares the result across sensors."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import MoolahApiError, MoolahAuthError, MoolahClient
from .const import CONF_TIMEZONE, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class MoolahCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """One fetch per interval feeds every Moolah sensor."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: MoolahClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self._client = client
        self._timezone = entry.data.get(CONF_TIMEZONE)

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self._client.get_summary(self._timezone)
        except MoolahAuthError as err:
            # Surfaces as a re-auth prompt in the UI rather than a silent failure.
            from homeassistant.exceptions import ConfigEntryAuthFailed

            raise ConfigEntryAuthFailed(str(err)) from err
        except MoolahApiError as err:
            raise UpdateFailed(str(err)) from err
