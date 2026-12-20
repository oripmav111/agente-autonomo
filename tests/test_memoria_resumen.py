import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import memoria_resumen


class MemoriaResumenTests(unittest.TestCase):
    def test_refresh_caps_fast_memory_and_stats(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                patch("scripts.memoria_resumen.read_text", side_effect=["Estado " * 220, "Pendiente " * 220, "Entrada " * 550]),
                patch("scripts.memoria_resumen.write_text") as write_text,
                patch("scripts.memoria_resumen.brain.stats", return_value={
                    "counts": {
                        "memoria_episodica": 3,
                        "memoria_semantica": 2,
                        "memoria_procedural": 1,
                    }
                }),
            ):
                result = memoria_resumen.refresh(db_path=root / "brain.db")

        self.assertLessEqual(result["memory_summary_words"], 400)
        self.assertLessEqual(result["conversation_words"], 500)
        self.assertEqual(write_text.call_count, 2)


if __name__ == "__main__":
    unittest.main()
