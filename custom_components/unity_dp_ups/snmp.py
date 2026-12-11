"""SNMPv3 client for Unity DP cards."""

from __future__ import annotations

import asyncio

from pysnmp.error import PySnmpError
from pysnmp.hlapi.v3arch.asyncio import (
    ContextData,
    ObjectIdentity,
    ObjectType,
    SnmpEngine,
    UdpTransportTarget,
    UsmUserData,
    get_cmd,
    set_cmd,
    usmAesCfb128Protocol,
    usmHMACSHAAuthProtocol,
)
from pysnmp.proto import errind
from pysnmp.proto.rfc1902 import Integer32, ObjectIdentifier
from pysnmp.proto.rfc1905 import EndOfMibView, NoSuchInstance, NoSuchObject
from pysnmp.smi import view

SNMP_PORT = 161
TIMEOUT = 1.5
RETRIES = 2

# Keeps replies comfortably inside a single UDP packet.
MAX_OIDS_PER_REQUEST = 30

# Rebuild the SNMP engine after this many failed requests in a row. A fresh
# engine rediscovers the card, which recovers from restarts and address changes.
FAILURES_BEFORE_RESET = 3

# Vertiv (LGP) point table. Values are indexed by the same point numbers the
# card's web interface uses; 1.2.1 holds readings and 1.2.100 holds alarms.
_POINT = "1.3.6.1.4.1.476.1.42.3.9.20.1.20.1.2.1."
_ALARM = "1.3.6.1.4.1.476.1.42.3.9.20.1.20.1.2.100."
_AGENT = "1.3.6.1.4.1.476.1.42.2.1."

# Read on every update.
POLLED_OIDS: dict[str, str] = {
    "battery_charge": f"{_POINT}4153",
    "battery_time_remaining": f"{_POINT}4150",
    "battery_charge_status": f"{_POINT}5799",
    "dc_bus_voltage": f"{_POINT}4148",
    "battery_charger_state": f"{_POINT}6192",
    "input_voltage": f"{_POINT}4096",
    "input_current": f"{_POINT}4113",
    "input_frequency": f"{_POINT}4105",
    "input_nominal_voltage": f"{_POINT}4102",
    "output_voltage": f"{_POINT}4385",
    "output_current": f"{_POINT}4204",
    "output_frequency": f"{_POINT}4207",
    "output_power": f"{_POINT}4208",
    "output_power_percent": f"{_POINT}5861",
    "output_apparent_power": f"{_POINT}4209",
    "output_source": f"{_POINT}4872",
    "blackout_count": f"{_POINT}4120",
    "brownout_count": f"{_POINT}4119",
    "input_power_problem": f"{_ALARM}4122",
    "input_undervoltage": f"{_ALARM}5568",
    "on_battery": f"{_ALARM}4168",
}

# Only change when the hardware or firmware does, so read once.
STATIC_OIDS: dict[str, str] = {
    "manufacturer": f"{_POINT}4333",
    "model": f"{_POINT}4240",
    "agent_model": f"{_AGENT}2.0",
    "agent_firmware_version": f"{_AGENT}3.0",
}

# Standard UPS-MIB (RFC 1628) objects for starting a test.
_UPS_TEST_ID = "1.3.6.1.2.1.33.1.7.1.0"
_UPS_TEST_SPIN_LOCK = "1.3.6.1.2.1.33.1.7.2.0"
_UPS_TEST_QUICK_BATTERY = "1.3.6.1.2.1.33.1.7.7.4"

_AUTH_ERRORS = (
    errind.AuthenticationError,
    errind.AuthenticationFailure,
    errind.DecryptionError,
    errind.NoAccessEntry,
    errind.NoGroupName,
    errind.UnknownSecurityName,
    errind.UnknownUserName,
    errind.UnsupportedSecurityLevel,
    errind.WrongDigest,
)

# What the card reports for points this UPS model does not have.
_UNSUPPORTED_VALUES = {"", "--", "No Support"}


class UnitySnmpError(Exception):
    """The card could not be reached or rejected a request."""


class UnitySnmpAuthError(UnitySnmpError):
    """The card rejected the SNMPv3 credentials."""


def _build_engine() -> SnmpEngine:
    """Create an engine with its MIBs loaded. Reads from disk, so run in a thread."""
    engine = SnmpEngine()
    # Requests use the view controller cached here. Without it, pysnmp would load its
    # MIBs from disk inside the event loop.
    controller = view.MibViewController(
        engine.message_dispatcher.mib_instrum_controller.get_mib_builder()
    )
    controller.mibBuilder.load_modules()
    engine.cache["mibViewController"] = controller
    return engine


def _clean(value) -> str | None:
    """Convert an SNMP value to text, or None if the UPS does not provide it."""
    if isinstance(value, (NoSuchObject, NoSuchInstance, EndOfMibView)):
        return None
    text = value.prettyPrint().strip()
    return None if text in _UNSUPPORTED_VALUES else text


class UnitySnmpClient:
    """Reads from and writes to a Unity DP card over authenticated, encrypted SNMPv3."""

    def __init__(self, host: str, username: str, auth_key: str, priv_key: str) -> None:
        """Initialise the client."""
        self._host = host
        self._user = UsmUserData(
            username,
            auth_key,
            priv_key,
            authProtocol=usmHMACSHAAuthProtocol,
            privProtocol=usmAesCfb128Protocol,
        )
        self._engine: SnmpEngine | None = None
        self._target: UdpTransportTarget | None = None
        self._connect_lock = asyncio.Lock()
        self._failures = 0

    async def async_get(self, oids: dict[str, str]) -> dict[str, str | None]:
        """Read a set of named OIDs."""
        names = list(oids)
        result: dict[str, str | None] = {}
        for start in range(0, len(names), MAX_OIDS_PER_REQUEST):
            chunk = names[start : start + MAX_OIDS_PER_REQUEST]
            values = await self._async_request(
                get_cmd, [ObjectType(ObjectIdentity(oids[name])) for name in chunk]
            )
            result.update(zip(chunk, map(_clean, values), strict=True))
        return result

    async def async_start_battery_test(self) -> None:
        """Start a quick battery test."""
        # RFC 1628: the current lock value must be sent back with the test.
        lock = (await self.async_get({"lock": _UPS_TEST_SPIN_LOCK}))["lock"]
        if lock is None:
            raise UnitySnmpError("The UPS does not support starting a battery test")
        await self._async_request(
            set_cmd,
            [
                ObjectType(ObjectIdentity(_UPS_TEST_SPIN_LOCK), Integer32(int(lock))),
                ObjectType(
                    ObjectIdentity(_UPS_TEST_ID),
                    ObjectIdentifier(_UPS_TEST_QUICK_BATTERY),
                ),
            ],
        )

    def close(self) -> None:
        """Close the connection."""
        if self._engine is not None:
            self._engine.close_dispatcher()
        self._engine = None
        self._target = None

    async def _async_connect(self) -> tuple[SnmpEngine, UdpTransportTarget]:
        """Return the engine and target, creating them if needed."""
        async with self._connect_lock:
            if self._engine is None or self._target is None:
                target = await UdpTransportTarget.create(
                    (self._host, SNMP_PORT), timeout=TIMEOUT, retries=RETRIES
                )
                loop = asyncio.get_running_loop()
                self._engine = await loop.run_in_executor(None, _build_engine)
                self._target = target
            return self._engine, self._target

    async def _async_request(self, command, var_binds: list[ObjectType]) -> list:
        """Send one request and return the values in the order requested."""
        try:
            engine, target = await self._async_connect()
            error, status, index, binds = await command(
                engine, self._user, target, ContextData(), *var_binds, lookupMib=False
            )
        except (PySnmpError, OSError) as err:
            self._record_failure()
            raise UnitySnmpError(f"SNMP request failed: {err}") from err

        if error:
            self._record_failure()
            if isinstance(error, _AUTH_ERRORS):
                raise UnitySnmpAuthError(str(error))
            raise UnitySnmpError(str(error))

        self._failures = 0
        if status:
            raise UnitySnmpError(f"{status.prettyPrint()} at item {int(index)}")
        if len(binds) != len(var_binds):
            raise UnitySnmpError("The card returned an incomplete reply")
        return [value for _, value in binds]

    def _record_failure(self) -> None:
        """Count a failure, and start afresh if they keep happening."""
        self._failures += 1
        if self._failures >= FAILURES_BEFORE_RESET:
            self._failures = 0
            self.close()
