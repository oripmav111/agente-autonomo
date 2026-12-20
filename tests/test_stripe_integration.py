import os
import unittest
from unittest.mock import patch

from scripts import stripe_integration


class StripeIntegrationTests(unittest.TestCase):
    def test_accepts_only_stripe_buy_payment_links(self):
        self.assertEqual(
            stripe_integration.validate_payment_link("https://buy.stripe.com/test_123"),
            "https://buy.stripe.com/test_123",
        )
        with self.assertRaisesRegex(ValueError, "buy.stripe.com"):
            stripe_integration.validate_payment_link("https://example.com/payment")

    def test_prepare_in_dry_run_never_returns_secrets(self):
        with (
            patch("scripts.stripe_integration.read_payment_link", return_value="https://buy.stripe.com/test_123"),
            patch.dict(os.environ, {"STRIPE_SECRET_KEY": "sk_test_super_secret"}, clear=False),
        ):
            result = stripe_integration.prepare(dry_run=True)

        self.assertTrue(result["dry_run"])
        self.assertEqual(result["stripe"]["payment_link"], "https://buy.stripe.com/test_123")
        self.assertNotIn("sk_test_super_secret", str(result))

    def test_checkout_requires_explicit_opt_in_and_credentials(self):
        with patch.dict(os.environ, {}, clear=True):
            result = stripe_integration.create_checkout_session(
                success_url="https://example.com/success",
                cancel_url="https://example.com/cancel",
                dry_run=True,
            )

        self.assertFalse(result["created"])
        self.assertIn("STRIPE_CHECKOUT_APPROVED", result["reason"])

    def test_checkout_dry_run_never_calls_network(self):
        with (
            patch.dict(os.environ, {
                "STRIPE_SECRET_KEY": "sk_test_abc",
                "STRIPE_PRICE_ID": "price_test_abc",
                "STRIPE_CHECKOUT_APPROVED": "true",
            }, clear=True),
            patch("scripts.stripe_integration.build_opener") as opener,
        ):
            result = stripe_integration.create_checkout_session(
                success_url="https://example.com/success",
                cancel_url="https://example.com/cancel",
                dry_run=True,
            )

        self.assertTrue(result["dry_run"])
        opener.assert_not_called()


if __name__ == "__main__":
    unittest.main()
