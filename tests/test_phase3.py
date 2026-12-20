import unittest
from unittest.mock import patch

from scripts import (
    ab_tester,
    calibrador,
    conversion_tracker,
    decision_engine,
    income_activator,
    ingresos,
    persuasion_agent,
    seo_traffic_engine,
    traffic_distributor,
    treasury_agent,
)


class Phase3Tests(unittest.TestCase):
    def test_seo_and_traffic_are_local_dry_runs(self):
        seo = seo_traffic_engine.update(dry_run=True)
        traffic = traffic_distributor.prepare(dry_run=True)
        self.assertTrue(seo["dry_run"])
        self.assertTrue(traffic["dry_run"])
        self.assertFalse(seo["writes"])

    def test_persuasion_blocks_false_claims_and_urgency(self):
        blocked = persuasion_agent.validate("Garantizado, solo hoy y te haré rico.")
        allowed = persuasion_agent.validate("Demostración verificable; sin garantía.")
        self.assertFalse(blocked["allowed"])
        self.assertTrue(allowed["allowed"])

    def test_income_activation_never_active(self):
        with patch("scripts.income_activator.write_json") as write_json:
            result = income_activator.status(dry_run=True)
        self.assertTrue(result["dry_run"])
        write_json.assert_not_called()

    def test_income_summary_uses_only_verified_entries(self):
        data = {
            "entries": [
                {"amount": 20, "verified_human": True},
                {"amount": 100, "verified_human": False},
            ]
        }
        with (
            patch("scripts.ingresos.read_json", return_value=data),
            patch("scripts.ingresos.write_json"),
        ):
            result = ingresos.summary(dry_run=True)
        self.assertEqual(result["verified_usd"], 20.0)

    def test_treasury_and_ab_testing_have_no_spend_or_publish(self):
        treasury = treasury_agent.plan(dry_run=True)
        variants = ab_tester.create_variants(dry_run=True)
        self.assertEqual(treasury["proposals"][0]["cost_usd"], 0)
        self.assertFalse(variants["variants"]["published"])

    def test_decision_and_calibration_are_explicit(self):
        options = [
            {"id": "A", "cost_usd": 0, "time_hours": 1, "ev_7d": 10, "ev_90d": 30, "risk": "BAJO"},
            {"id": "B", "cost_usd": 5, "time_hours": 3, "ev_7d": 20, "ev_90d": 60, "risk": "MEDIO"},
        ]
        decision = decision_engine.create_decision("Elegir opción", options, dry_run=True)
        calibration = calibrador.calibrate("decision-test", "A", successes=1, samples=4, dry_run=True)
        self.assertEqual(decision["decision"]["status"], "PENDIENTE")
        self.assertEqual(calibration["calibration"]["probability"], 0.285714)


if __name__ == "__main__":
    unittest.main()
