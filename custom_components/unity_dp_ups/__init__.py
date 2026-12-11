"""The Unity DP UPS integration."""

from homeassistant.const import CONF_HOST, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr

from .const import CONF_AUTH_KEY, CONF_PRIV_KEY
from .coordinator import UnityDPConfigEntry, UnityDPCoordinator
from .device_info import get_agent_device_info
from .host import normalize_host
from .snmp import UnitySnmpClient

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SENSOR]


async def async_migrate_entry(hass: HomeAssistant, entry: UnityDPConfigEntry) -> bool:
    """Migrate entries created by older versions."""
    if entry.version > 2:
        return False

    if entry.version == 1:
        # Version 1 used the web interface. Its password is no longer needed, and the
        # SNMP secrets are requested when the entry is set up.
        hass.config_entries.async_update_entry(
            entry,
            data={
                CONF_HOST: normalize_host(entry.data[CONF_HOST]),
                CONF_USERNAME: entry.data[CONF_USERNAME],
            },
            version=2,
        )

    return True


async def async_setup_entry(hass: HomeAssistant, entry: UnityDPConfigEntry) -> bool:
    """Set up Unity DP UPS from a config entry."""
    if CONF_AUTH_KEY not in entry.data or CONF_PRIV_KEY not in entry.data:
        raise ConfigEntryAuthFailed("SNMPv3 credentials are required")

    # Fix entry title if it contains the old format or "None"
    if "None" in entry.title or "via" in entry.title:
        hass.config_entries.async_update_entry(
            entry, title=f"Unity DP UPS at {entry.data[CONF_HOST]}"
        )

    client = UnitySnmpClient(
        entry.data[CONF_HOST],
        entry.data[CONF_USERNAME],
        entry.data[CONF_AUTH_KEY],
        entry.data[CONF_PRIV_KEY],
    )
    entry.async_on_unload(client.close)

    coordinator = UnityDPCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    # The UPS device is linked to the card, so the card has to exist first.
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        **get_agent_device_info(entry.entry_id, coordinator.data),
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: UnityDPConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
