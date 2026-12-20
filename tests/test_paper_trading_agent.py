import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import paper_trading_agent


class PaperTradingTests(unittest.TestCase):
    def test_simulates_local_csv_without_orders_or_network(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "prices.csv"
            csv_path.write_text(
                "date,close\n" + "".join(f"2026-01-{index:02d},{100 + index}\n" for index in range(1, 23)),
                encoding="utf-8",
            )
            with patch("scripts.paper_trading_agent.safe_path", return_value=csv_path):
                result = paper_trading_agent.simulate_csv("prices.csv")

        self.assertTrue(result["simulation_only"])
        self.assertEqual(result["rows"], 22)
        self.assertIn("baseline_return", result)

    def test_dry_run_has_no_writes(self):
        with patch("scripts.paper_trading_agent.write_json") as write_json:
            result = paper_trading_agent.run_simulation("data.csv", dry_run=True)

        self.assertTrue(result["dry_run"])
        self.assertEqual(result["orders"], False)
        write_json.assert_not_called()

    def test_without_csv_skips_downloads_and_orders(self):
        with patch("scripts.paper_trading_agent.write_json") as write_json:
            result = paper_trading_agent.run_simulation(None)

        self.assertEqual(result["status"], "SKIPPED")
        self.assertEqual(result["orders"], 0)
        self.assertIn("no se descargan", result["reason"])
        write_json.assert_called_once()


if __name__ == "__main__":
    unittest.main()
