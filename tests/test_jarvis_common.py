import os
import unittest
from unittest.mock import patch

from scripts.jarvis_common import redact_secrets


class JarvisCommonTests(unittest.TestCase):
    def test_redacts_known_credentials_tokens_and_private_keys(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "known-secret"}, clear=True):
            text = (
                "known-secret ghp_abcdefghijklmnopqrstuvwxyz123456 "
                "Bearer abcdefghijklmnopqrstuvwxyz012345 "
                "-----BEGIN PRIVATE KEY-----abc-----END PRIVATE KEY-----"
            )
            result = redact_secrets(text)

        self.assertNotIn("known-secret", result)
        self.assertNotIn("ghp_abcdefghijklmnopqrstuvwxyz123456", result)
        self.assertNotIn("Bearer abcdefghijklmnopqrstuvwxyz012345", result)
        self.assertNotIn("BEGIN PRIVATE KEY", result)


if __name__ == "__main__":
    unittest.main()
