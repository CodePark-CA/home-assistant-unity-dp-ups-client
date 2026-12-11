"""Sensors for the Unity DP UPS integration."""

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfTime,
    UnitOfApparentPower,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import UnityDPConfigEntry, UnityDPCoordinator
from .device_info import get_ups_device_info, get_agent_device_info


@dataclass(frozen=True, kw_only=True)
class UnityDPSensorEntityDescription(SensorEntityDescription):
    """Class describing Unity DP UPS sensor entities."""

    is_agent: bool = False


SENSORS: tuple[UnityDPSensorEntityDescription, ...] = (
    UnityDPSensorEntityDescription(
        key="battery_charge",
        name="Battery Charge",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="battery_time_remaining",
        name="Battery Time Remaining",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="battery_charge_status",
        name="Battery Charge Status",
    ),
    UnityDPSensorEntityDescription(
        key="dc_bus_voltage",
        name="DC Bus Voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="battery_charger_state",
        name="Battery Charger State",
    ),
    UnityDPSensorEntityDescription(
        key="input_voltage",
        name="Input Voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="input_current",
        name="Input Current",
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="input_frequency",
        name="Input Frequency",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        device_class=SensorDeviceClass.FREQUENCY,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="input_nominal_voltage",
        name="Input Nominal Voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="output_voltage",
        name="Output Voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="output_current",
        name="Output Current",
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="output_frequency",
        name="Output Frequency",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        device_class=SensorDeviceClass.FREQUENCY,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="output_power",
        name="Output Power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="output_power_percent",
        name="Output Power Percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="output_apparent_power",
        name="Output Apparent Power",
        native_unit_of_measurement=UnitOfApparentPower.VOLT_AMPERE,
        device_class=SensorDeviceClass.APPARENT_POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    UnityDPSensorEntityDescription(
        key="output_source",
        name="Output Source",
    ),
    UnityDPSensorEntityDescription(
        key="blackout_count",
        name="Blackout Count",
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    UnityDPSensorEntityDescription(
        key="brownout_count",
        name="Brownout Count",
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    UnityDPSensorEntityDescription(
        key="agent_model",
        name="Agent Model",
        is_agent=True,
    ),
    UnityDPSensorEntityDescription(
        key="agent_firmware_version",
        name="Agent Firmware Version",
        is_agent=True,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: UnityDPConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up UPS sensors based on a config entry."""
    async_add_entities(
        UnityDPSensor(entry.runtime_data, entry, description)
        for description in SENSORS
    )


class UnityDPSensor(CoordinatorEntity[UnityDPCoordinator], SensorEntity):
    """Representation of a Unity DP UPS sensor."""

    entity_description: UnityDPSensorEntityDescription

    def __init__(
        self,
        coordinator: UnityDPCoordinator,
        entry: UnityDPConfigEntry,
        description: UnityDPSensorEntityDescription,
    ) -> None:
        """Initialise the sensor with the coordinator and description."""
        super().__init__(coordinator)
        self.entity_description = description
        self._entry = entry
        self._attr_name = f"UPS {description.name}"
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information about this entity."""
        if self.entity_description.is_agent:
            return get_agent_device_info(self._entry.entry_id, self.coordinator.data)
        return get_ups_device_info(self._entry.entry_id, self.coordinator.data)

    @property
    def native_value(self) -> str | float | int | None:
        """Return the current value."""
        value = self.coordinator.data.get(self.entity_description.key)
        if value is None:
            return None

        # A unit or state class means Home Assistant expects a number.
        if (
            self.entity_description.native_unit_of_measurement
            or self.entity_description.state_class
        ):
            try:
                number = float(value)
            except ValueError:
                return None
            if self.entity_description.state_class is SensorStateClass.TOTAL_INCREASING:
                return int(number)
            return number

        return value
