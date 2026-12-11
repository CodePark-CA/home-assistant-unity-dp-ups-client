"""Device descriptions for the Unity DP UPS integration."""

from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN


def get_ups_device_info(entry_id: str, data: dict[str, str | None]) -> DeviceInfo:
    """Return device info for the UPS."""
    manufacturer = data.get("manufacturer") or "Vertiv"

    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry_id}_ups")},
        name=f"{manufacturer} UPS",
        manufacturer=manufacturer,
        model=data.get("model") or "Unity DP",
        via_device=(DOMAIN, f"{entry_id}_agent"),
    )


def get_agent_device_info(entry_id: str, data: dict[str, str | None]) -> DeviceInfo:
    """Return device info for the Agent (Unity Card)."""
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry_id}_agent")},
        name="Vertiv™ Liebert© IntelliSlot™ Unity Card",
        manufacturer="Vertiv",
        model=data.get("agent_model") or "IntelliSlot Unity",
    )
