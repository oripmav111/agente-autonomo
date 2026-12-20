import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts import registrar


class RegistrarTests(unittest.TestCase):
    def test_writes_sanitized_jsonl_to_date_partition(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "20261220.jsonl"
            with patch("scripts.registrar.safe_path", return_value=path):
                result = registrar.registrar(
                    "brain",
                    "remember",
                    "ok",
                    detalles={"api_key": "redacted"},
                    now=datetime(2026, 12, 20, tzinfo=timezone.utc),
                )
            record = json.loads(path.read_text(encoding="utf-8"))

        self.assertEqual(result, path)
        self.assertEqual(record["detalles"]["api_key"], "[DATO_SENSIBLE_REDACTADO]")


if __name__ == "__main__":
    unittest.main()
