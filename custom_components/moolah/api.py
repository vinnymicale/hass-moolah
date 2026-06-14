"""Thin async client for Moolah's read-only /api/v1 endpoints."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import NET_WORTH_PATH, SUMMARY_PATH


class MoolahApiError(Exception):
    """A request to Moolah failed for a non-auth reason (network, 5xx, bad JSON)."""


class MoolahAuthError(MoolahApiError):
    """Moolah rejected the API key (401)."""


class MoolahClient:
    """Calls Moolah with a bearer token over the local network."""

    def __init__(self, base_url: str, api_key: str, session: aiohttp.ClientSession) -> None:
        # Tolerate a trailing slash in the configured URL so "http://host:3000/"
        # and "http://host:3000" both work.
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._session = session

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        headers = {"Authorization": f"Bearer {self._api_key}"}
        try:
            async with asyncio.timeout(30):
                async with self._session.get(url, headers=headers, params=params) as resp:
                    if resp.status == 401:
                        raise MoolahAuthError("Moolah rejected the API key")
                    if resp.status != 200:
                        body = await resp.text()
                        raise MoolahApiError(f"Moolah returned HTTP {resp.status}: {body[:200]}")
                    return await resp.json()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise MoolahApiError(f"Could not reach Moolah at {url}: {err}") from err

    async def get_summary(self, timezone: str | None = None) -> dict[str, Any]:
        """Headline figures: net worth, safe-to-transfer, budget, upcoming bills."""
        params = {"tz": timezone} if timezone else None
        return await self._get(SUMMARY_PATH, params)

    async def get_net_worth(
        self, forecast_months: int, timezone: str | None = None
    ) -> dict[str, Any]:
        """Current net worth plus a month-by-month projection forecast_months out."""
        params: dict[str, Any] = {"forecast": forecast_months}
        if timezone:
            params["tz"] = timezone
        return await self._get(NET_WORTH_PATH, params)

    async def async_validate(self, timezone: str | None = None) -> dict[str, Any]:
        """Fetch once during setup to confirm the URL and key both work."""
        return await self.get_summary(timezone)
