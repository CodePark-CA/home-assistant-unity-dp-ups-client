"""Buttons for the Unity DP UPS integration."""

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import UnityDPConfigEntry, UnityDPCoordinator
from .device_info import get_ups_device_info
from .snmp import UnitySnmpError


async def async_setup_entry(
    hass: HomeAssistant,
    entry: UnityDPConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up UPS buttons based on a config entry."""
    async_add_entities([BatteryTestButton(entry.runtime_data, entry)])


class BatteryTestButton(CoordinatorEntity[UnityDPCoordinator], ButtonEntity):
    """Button that starts a battery self-test on the UPS."""

    _attr_name = "UPS Manual Battery Test"
    _attr_icon = "mdi:battery-check"

    def __init__(
        self, coordinator: UnityDPCoordinator, entry: UnityDPConfigEntry
    ) -> None:
        """Initialise the battery test button."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_manual_battery_test"
        self._attr_device_info = get_ups_device_info(entry.entry_id, coordinator.data)

    async def async_press(self) -> None:
        """Start the battery test."""
        try:
            await self.coordinator.client.async_start_battery_test()
        except UnitySnmpError as err:
            raise HomeAssistantError(f"Could not start the battery test: {err}") from err
