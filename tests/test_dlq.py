import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts import dlq


class DlqTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temporary.name) / "jarvis.db"
        self.now = datetime(2026, 12, 20, tzinfo=timezone.utc)

    def tearDown(self):
        self.temporary.cleanup()

    def test_enqueue_backoff_and_completion(self):
        item_id = dlq.enqueue(
            "feed-fetch",
            {"url": "https://example.test", "api_key": "never-store"},
            now=self.now,
            db_path=self.db_path,
        )
        self.assertEqual(len(dlq.due_items(now=self.now, db_path=self.db_path)), 1)

        result = dlq.record_failure(item_id, "temporary", now=self.now, db_path=self.db_path)

        self.assertEqual(result["attempts"], 1)
        self.assertEqual(
            dlq.due_items(now=self.now + timedelta(seconds=59), db_path=self.db_path), []
        )
        self.assertEqual(
            len(dlq.due_items(now=self.now + timedelta(seconds=60), db_path=self.db_path)), 1
        )
        dlq.mark_complete(item_id, db_path=self.db_path)
        self.assertEqual(dlq.stats(self.db_path), {"COMPLETADO": 1})

    def test_abandons_after_six_failed_attempts(self):
        item_id = dlq.enqueue("local-task", {}, now=self.now, db_path=self.db_path)
        result = None
        for attempt in range(6):
            result = dlq.record_failure(
                item_id,
                "failure",
                now=self.now + timedelta(days=attempt),
                db_path=self.db_path,
            )
        self.assertEqual(result["status"], "ABANDONADO")
        self.assertEqual(dlq.stats(self.db_path), {"ABANDONADO": 1})


if __name__ == "__main__":
    unittest.main()
