"""Coordinator behaviour when a confirmed device is offline in the TP-Link cloud.

Runs where Home Assistant is installed (e.g. inside the HA container), with the repo root
on PYTHONPATH: python3 -m unittest discover -s tests
"""

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from kasa import AuthenticationError
from pykasacloud.exceptions import KasaCloudError

from homeassistant.exceptions import ConfigEntryAuthFailed

from custom_components.tplink_cloud import coordinator as coord

ONLINE = {"deviceId": "A", "deviceMac": "AABBCCDDEE01", "deviceName": "Dimmer", "deviceModel": "HS220(US)", "alias": "Reading", "status": 1}
OFFLINE = {"deviceId": "B", "deviceMac": "AABBCCDDEE02", "deviceName": "Dimmer", "deviceModel": "HS220(US)", "alias": "Master Washroom", "status": 1}


def make_coordinator(cloud) -> coord.KasaCloudCoordinator:
    """A coordinator without DataUpdateCoordinator.__init__, which needs a running hass."""
    c = object.__new__(coord.KasaCloudCoordinator)
    c.hass = MagicMock()
    c.cloud = cloud
    c.config_entry = MagicMock(entry_id="entry-1", options={})
    c.data = []
    c._unreachable = {}
    return c


class OfflineDeviceTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.cloud = MagicMock()
        self.cloud.get_device_list = AsyncMock(return_value=[ONLINE, OFFLINE])

        async def get_device(device):
            if device["deviceId"] == "B" and not self.b_online:
                raise KasaCloudError("Device is offline during processing: MISSING_REQUEST_DATA(-20573)")
            return MagicMock(name=device["alias"])

        self.b_online = False
        self.cloud.get_device = AsyncMock(side_effect=get_device)
        patches = [
            patch.object(coord, "async_is_active_cloud_device", return_value=True),
            patch.object(coord, "TPLinkDataUpdateCoordinator", MagicMock()),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    async def test_offline_device_is_skipped_not_fatal(self) -> None:
        c = make_coordinator(self.cloud)
        with self.assertLogs(coord._LOGGER, "WARNING") as logs:
            await c._async_setup()
        self.assertEqual(len(c.data), 1)
        self.assertEqual(list(c._unreachable), ["B"])
        self.assertIn("Master Washroom", logs.output[0])

    async def test_back_online_device_triggers_reload(self) -> None:
        c = make_coordinator(self.cloud)
        await c._async_setup()
        await c._async_update_data()
        c.hass.config_entries.async_schedule_reload.assert_not_called()

        self.b_online = True
        await c._async_update_data()
        c.hass.config_entries.async_schedule_reload.assert_called_once_with("entry-1")

    async def test_login_failure_still_asks_for_reauth(self) -> None:
        self.cloud.get_device = AsyncMock(side_effect=AuthenticationError("expired"))
        c = make_coordinator(self.cloud)
        with self.assertRaises(ConfigEntryAuthFailed):
            await c._async_setup()


if __name__ == "__main__":
    unittest.main()
