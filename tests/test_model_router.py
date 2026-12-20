import io
import json
import os
import unittest
from unittest.mock import patch

from scripts import model_router


class ModelRouterTests(unittest.TestCase):
    def test_only_uses_openrouter_free_model_without_extra_opt_in(self):
        with patch.dict(
            os.environ,
            {
                "OPENROUTER_API_KEY": "openrouter-test",
                "OPENROUTER_MODEL": "",
                "GEMINI_API_KEY": "gemini-test",
                "GEMINI_MODEL": "gemini-model",
                "GROQ_API_KEY": "groq-test",
                "GROQ_MODEL": "groq-model",
                "HF_TOKEN": "hf-test",
                "HF_MODEL": "hf/model",
            },
            clear=True,
        ):
            providers = model_router._configured_providers()

        self.assertEqual([provider.name for provider in providers], ["openrouter"])
        self.assertTrue(providers[0].model.endswith(":free"))

    def test_rejects_paid_openrouter_model(self):
        with patch.dict(
            os.environ,
            {"OPENROUTER_API_KEY": "test-key", "OPENROUTER_MODEL": "vendor/model"},
            clear=True,
        ):
            self.assertEqual(model_router.enabled_provider_names(), [])

    def test_other_providers_require_explicit_free_tier_confirmation(self):
        values = {
            "GEMINI_API_KEY": "gemini-test",
            "GEMINI_MODEL": "gemini-verified-model",
            "GEMINI_FREE_TIER_CONFIRMED": "true",
            "GROQ_API_KEY": "groq-test",
            "GROQ_MODEL": "groq-verified-model",
            "GROQ_FREE_TIER_CONFIRMED": "true",
            "HF_TOKEN": "hf-test",
            "HF_MODEL": "publisher/model",
            "HF_FREE_TIER_CONFIRMED": "true",
        }
        with patch.dict(os.environ, values, clear=True):
            providers = model_router._configured_providers()

        self.assertEqual([provider.name for provider in providers], ["gemini", "groq", "huggingface"])

    def test_falls_back_after_quota_response_without_external_access(self):
        providers = [
            model_router.Provider("openrouter", "openai", "key-a", "free-a", "https://a.test"),
            model_router.Provider("gemini", "gemini", "key-b", "free-b", "https://b.test"),
        ]
        with (
            patch.object(model_router, "_configured_providers", return_value=providers),
            patch.object(model_router, "_load_state", return_value={"providers": {}}),
            patch.object(model_router, "_is_open", return_value=False),
            patch.object(
                model_router,
                "_post",
                side_effect=[model_router.ProviderError("HTTP 429 quota", quota=True), "ok"],
            ) as post,
            patch.object(model_router, "_record_failure") as record_failure,
            patch.object(model_router, "_record_success") as record_success,
            patch.object(model_router.time, "sleep") as sleep,
        ):
            result = model_router.generate("draft prompt")

        self.assertEqual(result, "ok")
        self.assertEqual(post.call_count, 2)
        record_failure.assert_called_once()
        record_success.assert_called_once_with("gemini")
        sleep.assert_not_called()

    def test_circuit_breaker_skips_open_provider(self):
        providers = [
            model_router.Provider("openrouter", "openai", "key-a", "free-a", "https://a.test"),
            model_router.Provider("gemini", "gemini", "key-b", "free-b", "https://b.test"),
        ]
        with (
            patch.object(model_router, "_configured_providers", return_value=providers),
            patch.object(model_router, "_load_state", return_value={"providers": {}}),
            patch.object(model_router, "_is_open", side_effect=[True, False]),
            patch.object(model_router, "_post", return_value="fallback") as post,
            patch.object(model_router, "_record_success"),
        ):
            result = model_router.generate("prompt")

        self.assertEqual(result, "fallback")
        self.assertEqual(post.call_args.args[0].name, "gemini")

    def test_gemini_request_uses_documented_generate_content_shape(self):
        response = io.BytesIO(
            b'{"candidates":[{"content":{"parts":[{"text":"answer"}]}}]}'
        )
        provider = model_router.Provider(
            "gemini",
            "gemini",
            "test-api-key",
            "gemini-verified",
            "https://generativelanguage.googleapis.com/v1beta/models/",
        )
        with patch("scripts.model_router.urlopen", return_value=response) as urlopen:
            answer = model_router._post(provider, "prompt", "system", 100)

        request = urlopen.call_args.args[0]
        payload = json.loads(request.data)
        self.assertIn("models/gemini-verified:generateContent", request.full_url)
        self.assertEqual(payload["contents"][0]["parts"][0]["text"], "prompt")
        self.assertEqual(answer, "answer")

    def test_missing_providers_fails_without_network(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("scripts.model_router.urlopen") as urlopen,
        ):
            with self.assertRaisesRegex(RuntimeError, "No hay proveedores"):
                model_router.generate("prompt")
        urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
