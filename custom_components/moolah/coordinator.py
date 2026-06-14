"""Polls Moolah's /summary endpoint and shares the result across sensors."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import MoolahApiError, MoolahAuthError, MoolahClient
from .const import CONF_TIMEZONE, DEFAULT_SCAN_INTERVAL, DOMAIN, FORECAST_MONTHS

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
            summary, net_worth = await asyncio.gather(
                self._client.get_summary(self._timezone),
                self._client.get_net_worth(FORECAST_MONTHS, self._timezone),
            )
            # The forecast rides alongside the /summary payload so existing
            # sensors read it unchanged; the projection sensor reads "forecast".
            summary["forecast"] = net_worth.get("forecast", [])
            return summary
        except MoolahAuthError as err:
            # Surfaces as a re-auth prompt in the UI rather than a silent failure.
            from homeassistant.exceptions import ConfigEntryAuthFailed

            raise ConfigEntryAuthFailed(str(err)) from err
        except MoolahApiError as err:
            raise UpdateFailed(str(err)) from err
