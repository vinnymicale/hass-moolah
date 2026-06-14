"""The Moolah integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import MoolahClient
from .const import CONF_API_KEY, CONF_BASE_URL, DOMAIN
from .coordinator import MoolahCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]

type MoolahConfigEntry = ConfigEntry[MoolahCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: MoolahConfigEntry) -> bool:
    """Set up Moolah from a config entry."""
    client = MoolahClient(
        entry.data[CONF_BASE_URL],
        entry.data[CONF_API_KEY],
        async_get_clientsession(hass),
    )
    coordinator = MoolahCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MoolahConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
