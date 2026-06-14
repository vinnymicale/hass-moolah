"""Unit tests for MoolahClient's request and error mapping.

These exercise api.py in isolation - it has no Home Assistant imports, only
aiohttp - so they run with just aiohttp + pytest + pytest-asyncio, no HA test
harness needed. The aiohttp session is faked so no network is touched.
"""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

# Load api.py without running the package __init__.py, which pulls in Home
# Assistant. api.py only needs aiohttp plus its sibling const module, so we set
# up a synthetic parent package, load const.py into it, then load api.py as a
# submodule so its `from .const import ...` resolves - keeping these tests free
# of the HA test harness.
_MODDIR = Path(__file__).resolve().parents[1] / "custom_components" / "moolah"


def _load(name: str, filename: str, package: str) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(f"{package}.{name}", _MODDIR / filename)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = package
    sys.modules[f"{package}.{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


_PKG = "moolah_isolated"
sys.modules[_PKG] = types.ModuleType(_PKG)
_load("const", "const.py", _PKG)
api = _load("api", "api.py", _PKG)

MoolahApiError = api.MoolahApiError
MoolahAuthError = api.MoolahAuthError
MoolahClient = api.MoolahClient


class FakeResponse:
    def __init__(self, status: int, payload: dict | None = None, text: str = "") -> None:
        self.status = status
        self._payload = payload or {}
        self._text = text

    async def __aenter__(self) -> "FakeResponse":
        return self

    async def __aexit__(self, *args) -> None:
        return None

    async def json(self) -> dict:
        return self._payload

    async def text(self) -> str:
        return self._text


class FakeSession:
    """Captures the last GET and returns a queued response (or raises)."""

    def __init__(self, response=None, exc: Exception | None = None) -> None:
        self._response = response
        self._exc = exc
        self.last_url: str | None = None
        self.last_headers: dict | None = None
        self.last_params: dict | None = None

    def get(self, url, headers=None, params=None):
        self.last_url = url
        self.last_headers = headers
        self.last_params = params
        if self._exc is not None:
            raise self._exc
        return self._response


@pytest.mark.asyncio
async def test_get_summary_sends_bearer_and_returns_json():
    session = FakeSession(FakeResponse(200, {"netWorth": {"net": 42}}))
    client = MoolahClient("http://host:3000", "tok123", session)

    data = await client.get_summary()

    assert data == {"netWorth": {"net": 42}}
    assert session.last_url == "http://host:3000/api/v1/summary"
    assert session.last_headers == {"Authorization": "Bearer tok123"}


@pytest.mark.asyncio
async def test_get_net_worth_sends_forecast_param():
    session = FakeSession(FakeResponse(200, {"forecast": [{"date": "2027-06-14", "net": 99}]}))
    client = MoolahClient("http://host:3000", "tok", session)

    data = await client.get_net_worth(12)

    assert data == {"forecast": [{"date": "2027-06-14", "net": 99}]}
    assert session.last_url == "http://host:3000/api/v1/net-worth"
    assert session.last_params == {"forecast": 12}


@pytest.mark.asyncio
async def test_get_net_worth_includes_timezone_when_given():
    session = FakeSession(FakeResponse(200, {}))
    client = MoolahClient("http://host:3000", "tok", session)

    await client.get_net_worth(6, "America/New_York")

    assert session.last_params == {"forecast": 6, "tz": "America/New_York"}


@pytest.mark.asyncio
async def test_base_url_trailing_slash_is_normalised():
    session = FakeSession(FakeResponse(200, {}))
    client = MoolahClient("http://host:3000/", "tok", session)

    await client.get_summary()

    assert session.last_url == "http://host:3000/api/v1/summary"


@pytest.mark.asyncio
async def test_timezone_is_passed_as_query_param():
    session = FakeSession(FakeResponse(200, {}))
    client = MoolahClient("http://host:3000", "tok", session)

    await client.get_summary("America/New_York")

    assert session.last_params == {"tz": "America/New_York"}


@pytest.mark.asyncio
async def test_no_timezone_sends_no_params():
    session = FakeSession(FakeResponse(200, {}))
    client = MoolahClient("http://host:3000", "tok", session)

    await client.get_summary()

    assert session.last_params is None


@pytest.mark.asyncio
async def test_401_raises_auth_error():
    session = FakeSession(FakeResponse(401, text="Unauthorized"))
    client = MoolahClient("http://host:3000", "bad", session)

    with pytest.raises(MoolahAuthError):
        await client.get_summary()


@pytest.mark.asyncio
async def test_auth_error_is_an_api_error_subclass():
    # The coordinator catches MoolahAuthError before MoolahApiError, so order
    # matters; assert the subclass relationship the code relies on.
    assert issubclass(MoolahAuthError, MoolahApiError)


@pytest.mark.asyncio
async def test_500_raises_api_error_not_auth_error():
    session = FakeSession(FakeResponse(500, text="boom"))
    client = MoolahClient("http://host:3000", "tok", session)

    with pytest.raises(MoolahApiError) as excinfo:
        await client.get_summary()
    assert not isinstance(excinfo.value, MoolahAuthError)


@pytest.mark.asyncio
async def test_network_error_is_wrapped_as_api_error():
    import aiohttp

    session = FakeSession(exc=aiohttp.ClientError("connection refused"))
    client = MoolahClient("http://host:3000", "tok", session)

    with pytest.raises(MoolahApiError):
        await client.get_summary()


@pytest.mark.asyncio
async def test_timeout_is_wrapped_as_api_error():
    import asyncio

    session = FakeSession(exc=asyncio.TimeoutError())
    client = MoolahClient("http://host:3000", "tok", session)

    with pytest.raises(MoolahApiError):
        await client.get_summary()


@pytest.mark.asyncio
async def test_async_validate_calls_summary():
    session = FakeSession(FakeResponse(200, {"ok": True}))
    client = MoolahClient("http://host:3000", "tok", session)

    data = await client.async_validate()

    assert data == {"ok": True}
    assert session.last_url == "http://host:3000/api/v1/summary"
