"""Constants for the Unity DP UPS integration."""

from datetime import timedelta

DOMAIN = "unity_dp_ups"

CONF_AUTH_KEY = "auth_key"
CONF_PRIV_KEY = "priv_key"

# SNMPv3 (RFC 3414) does not allow shorter passphrases.
MIN_KEY_LENGTH = 8

UPDATE_INTERVAL = timedelta(seconds=2)
