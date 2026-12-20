import unittest

from scripts.faltantes import inspect_environment


class FaltantesTests(unittest.TestCase):
    def test_reports_names_without_exposing_values(self):
        result = inspect_environment(
            {
                "OPENROUTER_API_KEY": "secret-value",
                "RESEND_API_KEY": "",
                "RESEND_FROM_EMAIL": "jarvis@example.test",
            }
        )

        self.assertEqual(result["missing_secrets"], ["RESEND_API_KEY"])
        self.assertEqual(result["missing_variables"], [])
        self.assertNotIn("secret-value", str(result))
        self.assertNotIn("jarvis@example.test", str(result))


if __name__ == "__main__":
    unittest.main()
