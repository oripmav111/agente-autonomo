import unittest

from scripts import jarvis_core


class CicloTests(unittest.TestCase):
    def test_dry_run_is_network_and_write_free(self):
        result = jarvis_core.run_cycle(dry_run=True)

        self.assertTrue(result["dry_run"])
        self.assertFalse(result["network"])
        self.assertFalse(result["writes"])
        self.assertIn("brain recall", result["stages"])
        self.assertIn("public forum scan", result["stages"])


if __name__ == "__main__":
    unittest.main()
