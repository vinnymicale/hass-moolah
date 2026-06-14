"""UI setup: the user enters their Moolah URL and an API key generated in Moolah."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import MoolahApiError, MoolahAuthError, MoolahClient
from .const import CONF_API_KEY, CONF_BASE_URL, CONF_TIMEZONE, DOMAIN

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_BASE_URL): str,
        vol.Required(CONF_API_KEY): str,
        vol.Optional(CONF_TIMEZONE): str,
    }
)


class MoolahConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial setup and re-auth for a Moolah instance."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            base_url = user_input[CONF_BASE_URL].rstrip("/")
            # One instance per URL; re-adding the same server should update, not duplicate.
            await self.async_set_unique_id(base_url)
            self._abort_if_unique_id_configured()

            client = MoolahClient(
                base_url,
                user_input[CONF_API_KEY],
                async_get_clientsession(self.hass),
            )
            try:
                await client.async_validate(user_input.get(CONF_TIMEZONE))
            except MoolahAuthError:
                errors["base"] = "invalid_auth"
            except MoolahApiError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=f"Moolah ({base_url})",
                    data={
                        CONF_BASE_URL: base_url,
                        CONF_API_KEY: user_input[CONF_API_KEY],
                        CONF_TIMEZONE: user_input.get(CONF_TIMEZONE),
                    },
                )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors
        )
