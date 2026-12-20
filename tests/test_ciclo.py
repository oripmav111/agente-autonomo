import unittest
import os
from unittest.mock import patch

from scripts import jarvis_core


class CicloTests(unittest.TestCase):
    def test_dry_run_is_network_and_write_free(self):
        result = jarvis_core.run_cycle(dry_run=True)

        self.assertTrue(result["dry_run"])
        self.assertFalse(result["network"])
        self.assertFalse(result["writes"])
        self.assertIn("brain recall", result["stages"])
        self.assertIn("public forum scan", result["stages"])

    def test_missing_email_configuration_skips_notification_without_failing_cycle(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("scripts.jarvis_core.notificar.send_notification") as send_notification,
            patch("scripts.jarvis_core.append_log"),
        ):
            result = jarvis_core._send_cycle_notifications([])

        self.assertFalse(result["sent"])
        self.assertIn("RESEND_API_KEY", result["reason"])
        send_notification.assert_not_called()


if __name__ == "__main__":
    unittest.main()
