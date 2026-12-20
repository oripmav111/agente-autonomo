import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts import heartbeat


class HeartbeatTests(unittest.TestCase):
    def test_marks_stale_and_critical_components(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "jarvis.db"
            now = datetime(2026, 12, 20, tzinfo=timezone.utc)
            heartbeat.record("cloud", now=now, db_path=db_path)

            stale = heartbeat.status(now=now + timedelta(hours=13), db_path=db_path)
            critical = heartbeat.status(now=now + timedelta(hours=25), db_path=db_path)

        self.assertEqual(stale[0]["status"], "STALE")
        self.assertEqual(critical[0]["status"], "CRITICAL")

    def test_rejects_invalid_status(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                heartbeat.record(
                    "cloud",
                    status="EXECUTE",
                    db_path=Path(directory) / "jarvis.db",
                )


if __name__ == "__main__":
    unittest.main()
