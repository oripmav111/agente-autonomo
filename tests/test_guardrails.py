import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from guardrails import check


class GuardrailTests(unittest.TestCase):
    def test_project_guardrail_hashes_verify(self):
        self.assertEqual(check.verify(), [])

    def test_modified_guardrail_file_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "guardrails"
            target.mkdir()
            limits = target / "LIMITES.md"
            checker = target / "check.py"
            limits.write_text("original\n", encoding="utf-8")
            checker.write_text("checker\n", encoding="utf-8")
            hash_file = target / "HASH.txt"
            hash_file.write_text(
                f"{hashlib.sha256(limits.read_bytes()).hexdigest()} LIMITES.md\n"
                f"{hashlib.sha256(checker.read_bytes()).hexdigest()} check.py\n",
                encoding="utf-8",
            )
            limits.write_text("tampered\n", encoding="utf-8")

            with (
                patch.object(check, "ROOT", root),
                patch.object(check, "GUARDRAILS", target),
            ):
                result = check.verify()

        self.assertEqual(result, ["Hash inválido: guardrails/LIMITES.md"])


if __name__ == "__main__":
    unittest.main()
