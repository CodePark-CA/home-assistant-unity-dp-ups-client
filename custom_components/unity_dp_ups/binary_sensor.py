"""Power alarms for the Unity DP UPS integration."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import UnityDPConfigEntry, UnityDPCoordinator
from .device_info import get_ups_device_info

BINARY_SENSORS: tuple[BinarySensorEntityDescription, ...] = (
    BinarySensorEntityDescription(
        key="input_power_problem",
        name="Input Power Problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    BinarySensorEntityDescription(
        key="input_undervoltage",
        name="Input Undervoltage",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    BinarySensorEntityDescription(
        key="on_battery",
        name="On Battery",
        icon="mdi:battery-arrow-down",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: UnityDPConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up UPS alarms based on a config entry."""
    async_add_entities(
        UnityDPBinarySensor(entry.runtime_data, entry, description)
        for description in BINARY_SENSORS
    )


class UnityDPBinarySensor(CoordinatorEntity[UnityDPCoordinator], BinarySensorEntity):
    """An alarm reported by the UPS."""

    def __init__(
        self,
        coordinator: UnityDPCoordinator,
        entry: UnityDPConfigEntry,
        description: BinarySensorEntityDescription,
    ) -> None:
        """Initialise the alarm."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_name = f"UPS {description.name}"
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = get_ups_device_info(entry.entry_id, coordinator.data)

    @property
    def is_on(self) -> bool | None:
        """Return whether the alarm is active."""
        # The card reports "Active Alarm" or "Inactive Event".
        state = self.coordinator.data.get(self.entity_description.key)
        if state is None:
            return None
        return state.lower().startswith("active")
