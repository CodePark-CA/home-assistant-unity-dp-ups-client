<img src="https://gitlab.com/codepark-ca/home-assistant-unity-dp-ups-client/-/raw/master/images/unity_dp_ups_banner.svg?ref_type=heads" alt="Unity DP UPS Banner" title="Unity DP UPS Home Assistant Integration" align="center"/>

# IS Unity DP UPS - Home Assistant Integration 
[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)

Home Assistant custom component for monitoring and controlling UPS units equipped with Unity DP management cards (IS-UNITY-DP).

## Compatibility

| Card Model  | Card Firmware | UPS Model      | UPS Firmware |
|-------------|---------------|----------------|--------------|
| IS-UNITY-DP | 8.4.3.1       | GXT3-1500RT120 | U027D024     |

## Features

### Sensors
- Battery charge percentage and time remaining
- Battery status and charger state
- Input voltage, current, and frequency
- Output voltage, current, power, and load percentage
- DC bus voltage
- Output source, such as Normal or Battery
- Blackout and brownout counts

### Alarms
- Input power problem
- Input undervoltage
- On battery

Values are read every 2 seconds over encrypted SNMPv3. The card itself only refreshes measurements such as voltage and current about every 19 seconds, so use the alarms and counts to catch short power cuts.

### Controls
- Manual battery test button

## Installation

### HACS (Recommended)
1. Open HACS
2. Go to "Integrations"
3. Click the three dots in the top right
4. Select "Custom repositories"
5. Add the GitHub mirror `https://github.com/CodePark-CA/home-assistant-unity-dp-ups-client` as an integration
6. Click "Install"
7. Restart Home Assistant

### Manual Installation
1. Copy the `custom_components/unity_dp_ups` folder to your Home Assistant `custom_components` directory
2. Restart Home Assistant

## Configuration

### 1. Set up SNMPv3 on the card

In the card's web interface, under **Communications**:

1. Turn on the SNMP agent.
2. Add an SNMPv3 user with **SHA-1** authentication and **AES** privacy. Both secrets must be at least 8 characters.
3. Give the user **Read/Write** access if you want to use the battery test button. Otherwise, **Read Only** is enough.
4. Restart the card. It can take a few minutes to start reporting UPS data again.

Home Assistant needs to be able to reach the card on UDP port 161.

### 2. Add the integration

1. Go to **Settings** → **Devices & Services**
2. Click **Add Integration**
3. Search for "Unity DP UPS"
4. Enter your details:
   - **Host:** IP address of the card (e.g., `192.168.1.100`)
   - **SNMPv3 username**
   - **Authentication secret**
   - **Privacy secret**

### Upgrading from 0.1.0

Version 0.2.0 connects over SNMP instead of the web interface. After you update and restart, Home Assistant asks for the SNMPv3 login. Your existing entities and their history are kept.

## Disclaimer

This is an unofficial third-party integration for Unity DP cards.
It is not affiliated with or endorsed by any UPS manufacturer.

## Support

For issues, please open an issue on [GitLab](https://gitlab.com/codepark-ca/home-assistant-unity-dp-ups-client/-/issues).

## License

MIT