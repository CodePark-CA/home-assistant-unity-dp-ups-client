"""Config flow for the Unity DP UPS integration."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_USERNAME
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import CONF_AUTH_KEY, CONF_PRIV_KEY, DOMAIN, MIN_KEY_LENGTH
from .host import normalize_host
from .snmp import STATIC_OIDS, UnitySnmpAuthError, UnitySnmpClient, UnitySnmpError

_SECRET = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))

DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_AUTH_KEY): _SECRET,
        vol.Required(CONF_PRIV_KEY): _SECRET,
    }
)


class UnityDPConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Unity DP UPS."""

    VERSION = 2

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step where the user provides connection details."""
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input[CONF_HOST] = normalize_host(user_input[CONF_HOST])
            self._async_abort_entries_match({CONF_HOST: user_input[CONF_HOST]})
            model, errors = await self._async_validate(user_input)
            if not errors:
                return self.async_create_entry(
                    title=f"{model or 'Unity DP UPS'} at {user_input[CONF_HOST]}",
                    data=user_input,
                )

        return self._async_show_form("user", user_input, errors)

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle missing or rejected SNMP credentials."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for new SNMP credentials."""
        return await self._async_update_entry(
            "reauth_confirm", self._get_reauth_entry(), user_input
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user change the connection details."""
        return await self._async_update_entry(
            "reconfigure", self._get_reconfigure_entry(), user_input
        )

    async def _async_update_entry(
        self, step_id: str, entry: ConfigEntry, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        """Show the form for an existing entry, and save it once it works."""
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input[CONF_HOST] = normalize_host(user_input[CONF_HOST])
            _, errors = await self._async_validate(user_input)
            if not errors:
                return self.async_update_reload_and_abort(entry, data=user_input)

        return self._async_show_form(step_id, user_input or entry.data, errors)

    def _async_show_form(
        self,
        step_id: str,
        values: Mapping[str, Any] | None,
        errors: dict[str, str],
    ) -> ConfigFlowResult:
        """Show the connection form, without ever sending secrets back to the browser."""
        suggested = {
            key: value
            for key, value in (values or {}).items()
            if key in (CONF_HOST, CONF_USERNAME)
        }
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(DATA_SCHEMA, suggested),
            errors=errors,
        )

    async def _async_validate(
        self, data: dict[str, Any]
    ) -> tuple[str | None, dict[str, str]]:
        """Try the connection details. Returns the UPS model and any form errors."""
        errors = {
            key: "key_too_short"
            for key in (CONF_AUTH_KEY, CONF_PRIV_KEY)
            if len(data[key]) < MIN_KEY_LENGTH
        }
        if errors:
            return None, errors

        client = UnitySnmpClient(
            data[CONF_HOST],
            data[CONF_USERNAME],
            data[CONF_AUTH_KEY],
            data[CONF_PRIV_KEY],
        )
        try:
            info = await client.async_get(STATIC_OIDS)
        except UnitySnmpAuthError:
            return None, {"base": "invalid_auth"}
        except UnitySnmpError:
            return None, {"base": "cannot_connect"}
        finally:
            client.close()
        return info["model"], {}
