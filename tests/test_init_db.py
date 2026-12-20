import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from scripts.init_db import initialize


class InitDbTests(unittest.TestCase):
    def test_initializes_business_schema_in_wal_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            path = initialize(Path(directory) / "jarvis.db")
            with closing(sqlite3.connect(path)) as connection, connection:
                tables = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
                mode = connection.execute("PRAGMA journal_mode").fetchone()[0]

        self.assertEqual(mode.lower(), "wal")
        self.assertTrue({"conversaciones", "oportunidades", "dlq", "heartbeats"} <= tables)
        self.assertIn("bb_playbooks", tables)


if __name__ == "__main__":
    unittest.main()
