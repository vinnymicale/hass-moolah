"""Sensors derived from Moolah's /summary response."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MoolahConfigEntry
from .const import CONF_BASE_URL, DOMAIN
from .coordinator import MoolahCoordinator

# Moolah serializes money as dollars (numbers), and its data is single-currency.
# USD is the sensible default; users on another currency can override the unit
# per-entity in the HA UI.
CURRENCY = "USD"


@dataclass(frozen=True, kw_only=True)
class MoolahSensorDescription(SensorEntityDescription):
    """A sensor plus how to pull its value out of the /summary payload."""

    value_fn: Callable[[dict[str, Any]], float | int | None]


def _upcoming_total(data: dict[str, Any]) -> float:
    """Net of upcoming bills (expenses) and income over the summary window."""
    total = 0.0
    for item in data.get("upcoming", []):
        amount = item.get("amount") or 0
        total += amount if item.get("type") == "income" else -amount
    return round(total, 2)


def _forecast_net(data: dict[str, Any]) -> float | None:
    """Projected net worth at the end of the forecast horizon."""
    forecast = data.get("forecast") or []
    if not forecast:
        return None
    return forecast[-1].get("net")


def _upcoming_bills_total(data: dict[str, Any]) -> float:
    """Sum of just the expenses coming due in the window (positive number)."""
    total = sum(
        item.get("amount") or 0
        for item in data.get("upcoming", [])
        if item.get("type") != "income"
    )
    return round(total, 2)


SENSORS: tuple[MoolahSensorDescription, ...] = (
    MoolahSensorDescription(
        key="net_worth",
        name="Net worth",
        icon="mdi:scale-balance",
        native_unit_of_measurement=CURRENCY,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda d: d.get("netWorth", {}).get("net"),
    ),
    MoolahSensorDescription(
        key="assets",
        name="Assets",
        icon="mdi:cash-multiple",
        native_unit_of_measurement=CURRENCY,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda d: d.get("netWorth", {}).get("assets"),
    ),
    MoolahSensorDescription(
        key="liabilities",
        name="Liabilities",
        icon="mdi:credit-card-outline",
        native_unit_of_measurement=CURRENCY,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda d: d.get("netWorth", {}).get("liabilities"),
    ),
    MoolahSensorDescription(
        key="net_worth_forecast",
        name="Net worth (projected)",
        icon="mdi:chart-line-variant",
        native_unit_of_measurement=CURRENCY,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        value_fn=_forecast_net,
    ),
    MoolahSensorDescription(
        key="safe_to_transfer",
        name="Safe to transfer",
        icon="mdi:bank-transfer",
        native_unit_of_measurement=CURRENCY,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda d: d.get("safeToTransfer"),
    ),
    MoolahSensorDescription(
        key="budget_limit",
        name="Budget limit",
        icon="mdi:chart-pie",
        native_unit_of_measurement=CURRENCY,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda d: d.get("budget", {}).get("limit"),
    ),
    MoolahSensorDescription(
        key="budget_spent",
        name="Budget spent",
        icon="mdi:cart",
        native_unit_of_measurement=CURRENCY,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda d: d.get("budget", {}).get("spent"),
    ),
    MoolahSensorDescription(
        key="budget_remaining",
        name="Budget remaining",
        icon="mdi:wallet",
        native_unit_of_measurement=CURRENCY,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda d: d.get("budget", {}).get("remaining"),
    ),
    MoolahSensorDescription(
        key="upcoming_bills",
        name="Upcoming bills",
        icon="mdi:calendar-clock",
        native_unit_of_measurement=CURRENCY,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        value_fn=_upcoming_bills_total,
    ),
    MoolahSensorDescription(
        key="upcoming_net",
        name="Upcoming net",
        icon="mdi:calendar-arrow-right",
        native_unit_of_measurement=CURRENCY,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        value_fn=_upcoming_total,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MoolahConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Moolah sensors from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities(
        MoolahSensor(coordinator, entry, description) for description in SENSORS
    )


class MoolahSensor(CoordinatorEntity[MoolahCoordinator], SensorEntity):
    """A single figure pulled from the shared /summary payload."""

    entity_description: MoolahSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: MoolahCoordinator,
        entry: MoolahConfigEntry,
        description: MoolahSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Moolah",
            manufacturer="Moolah",
            configuration_url=entry.data[CONF_BASE_URL],
        )

    @property
    def native_value(self) -> float | int | None:
        return self.entity_description.value_fn(self.coordinator.data or {})

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        data = self.coordinator.data or {}
        attrs: dict[str, Any] = {}
        as_of = data.get("asOf")
        if as_of:
            attrs["as_of"] = as_of
        if self.entity_description.key.startswith("budget"):
            attrs["month"] = data.get("budget", {}).get("month")
        if self.entity_description.key.startswith("upcoming"):
            attrs["items"] = data.get("upcoming", [])
        if self.entity_description.key == "net_worth_forecast":
            attrs["points"] = data.get("forecast", [])
        return attrs or None
