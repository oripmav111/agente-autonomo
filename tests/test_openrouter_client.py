import io
import json
import os
import unittest
from unittest.mock import patch

from scripts import openrouter_client


class OpenRouterTests(unittest.TestCase):
    def test_uses_the_free_model_and_returns_text(self):
        response = io.BytesIO(b'{"choices":[{"message":{"content":"draft"}}]}')
        with (
            patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"}, clear=True),
            patch("scripts.openrouter_client.urlopen", return_value=response) as urlopen,
        ):
            result = openrouter_client.complete(
                [{"role": "user", "content": "hello"}],
                max_tokens=50,
            )

        self.assertEqual(result, "draft")
        request = urlopen.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(payload["model"], "prime-intellect/intellect-4:free")
        self.assertEqual(payload["max_tokens"], 50)
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")

    def test_requires_an_api_key_without_network_access(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("scripts.openrouter_client.urlopen") as urlopen,
        ):
            with self.assertRaisesRegex(RuntimeError, "OPENROUTER_API_KEY"):
                openrouter_client.complete([{"role": "user", "content": "hello"}])

        urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
