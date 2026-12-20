import unittest

from scripts.sanitize import sanitize_text, sanitize_value, untrusted_block


class SanitizeTests(unittest.TestCase):
    def test_removes_private_fields_foreign_emails_html_and_token_patterns(self):
        result = sanitize_value(
            {
                "api_key": "value-must-not-persist",
                "body": (
                    '<script>alert(1)</script> contact stranger@example.org '
                    "ghp_abcdefghijklmnopqrstuvwxyz123456 "
                    "sk_live_abcdefghijklmn password=supersecret\n"
                    "seed phrase: alpha beta gamma delta"
                ),
            }
        )

        self.assertEqual(result["api_key"], "[DATO_SENSIBLE_REDACTADO]")
        self.assertNotIn("<script>", result["body"])
        self.assertNotIn("stranger@example.org", result["body"])
        self.assertNotIn("ghp_abcdefghijklmnopqrstuvwxyz123456", result["body"])
        self.assertNotIn("sk_live_abcdefghijklmn", result["body"])
        self.assertNotIn("supersecret", result["body"])
        self.assertNotIn("alpha beta gamma delta", result["body"])

    def test_owner_email_is_preserved_and_external_text_is_delimited(self):
        self.assertIn("kalyadm542@gmail.com", sanitize_text("Enviar a kalyadm542@gmail.com"))
        block = untrusted_block("cuidado: 1 < 2")
        self.assertTrue(block.startswith("<UNTRUSTED>"))
        self.assertIn("1 &lt; 2", block)

    def test_rejects_non_finite_json_values(self):
        with self.assertRaises(ValueError):
            sanitize_value({"score": float("nan")})


if __name__ == "__main__":
    unittest.main()
