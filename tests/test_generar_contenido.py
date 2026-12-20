import sys
import unittest
from unittest.mock import patch

from scripts import generar_contenido


class ContentDraftTests(unittest.TestCase):
    def test_dry_run_does_not_call_model_router(self):
        with (
            patch.object(
                sys,
                "argv",
                ["generar_contenido.py", "--dry-run", "tema de prueba"],
            ),
            patch("scripts.generar_contenido.generate") as generate,
        ):
            result = generar_contenido.main()

        self.assertEqual(result, 0)
        generate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
