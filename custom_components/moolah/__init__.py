"""The Moolah integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import entity_registry as er

from .api import MoolahClient
from .const import CONF_API_KEY, CONF_BASE_URL, DOMAIN
from .coordinator import MoolahCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]

# Sensor keys this integration used to create. Moolah dropped the underlying
# figures, so the entities would sit permanently unavailable in installs that
# predate their removal. Purged from the registry on setup.
REMOVED_SENSOR_KEYS = ("safe_to_transfer",)

type MoolahConfigEntry = ConfigEntry[MoolahCoordinator]


def _purge_removed_entities(hass: HomeAssistant, entry: MoolahConfigEntry) -> None:
    registry = er.async_get(hass)
    for key in REMOVED_SENSOR_KEYS:
        entity_id = registry.async_get_entity_id(
            Platform.SENSOR, DOMAIN, f"{entry.entry_id}_{key}"
        )
        if entity_id:
            registry.async_remove(entity_id)


async def async_setup_entry(hass: HomeAssistant, entry: MoolahConfigEntry) -> bool:
    """Set up Moolah from a config entry."""
    _purge_removed_entities(hass, entry)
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
