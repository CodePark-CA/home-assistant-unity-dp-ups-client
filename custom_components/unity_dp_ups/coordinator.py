"""Data update coordinator for the Unity DP UPS integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import UPDATE_INTERVAL
from .snmp import (
    POLLED_OIDS,
    STATIC_OIDS,
    UnitySnmpAuthError,
    UnitySnmpClient,
    UnitySnmpError,
)

_LOGGER = logging.getLogger(__name__)

type UnityDPConfigEntry = ConfigEntry[UnityDPCoordinator]


class UnityDPCoordinator(DataUpdateCoordinator[dict[str, str | None]]):
    """Polls the UPS over SNMP."""

    config_entry: UnityDPConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: UnityDPConfigEntry, client: UnitySnmpClient
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="UPS",
            update_interval=UPDATE_INTERVAL,
            # Readings rarely change between polls, so only update entities when they do.
            always_update=False,
        )
        self.client = client
        self._static: dict[str, str | None] = {}

    async def _async_update_data(self) -> dict[str, str | None]:
        """Read the current values from the UPS."""
        try:
            # The card takes a few minutes to find the UPS after a restart, so keep
            # looking until it has.
            if self._static.get("model") is None:
                self._static = await self.client.async_get(STATIC_OIDS)
            values = await self.client.async_get(POLLED_OIDS)
        except UnitySnmpAuthError as err:
            # Only ask for new credentials during setup. Raising this later would stop
            # polling for good, and a restarting card can briefly reject valid ones.
            if self.data is None:
                raise ConfigEntryAuthFailed(f"SNMP login rejected: {err}") from err
            raise UpdateFailed(f"SNMP login rejected: {err}") from err
        except UnitySnmpError as err:
            raise UpdateFailed(f"Error communicating with UPS: {err}") from err

        if all(value is None for value in values.values()):
            raise UpdateFailed("The card is not reporting any UPS data yet")

        return {**self._static, **values}
