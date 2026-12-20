import unittest
from unittest.mock import patch

from scripts import strategy_scorer


class StrategyScorerTests(unittest.TestCase):
    def test_applies_roi_formula_and_leaves_unknown_values_unscored(self):
        opportunity = {
            "id": "job-1",
            "source": "remotive",
            "title": "Automation role",
            "payout_potential_usd": 100,
            "success_probability": 0.5,
            "effort_hours": 10,
            "risk_factor": 2,
        }
        unknown = {"id": "job-2", "payout_potential_usd": None}
        state = {
            "deprecation_threshold_cycles": 42,
            "strategies": [
                {
                    "id": "remote-software-work",
                    "status": "ACTIVA",
                    "cycles_without_traction": 0,
                    "traction_count": 0,
                    "last_traction_count": 0,
                }
            ],
        }
        with (
            patch("scripts.strategy_scorer.read_json", side_effect=[
                {"opportunities": [opportunity, unknown]},
                state,
            ]),
            patch("scripts.strategy_scorer.write_json") as write_json,
            patch("scripts.strategy_scorer.write_text"),
            patch("scripts.strategy_scorer.append_log"),
        ):
            result = strategy_scorer.score_opportunities()

        saved = write_json.call_args_list[0].args[1]["opportunities"]
        self.assertEqual(result["scored_count"], 1)
        self.assertEqual(saved[0]["roi_estimated_usd_per_hour"], 2.5)
        self.assertEqual(saved[1]["status"], "PENDIENTE_ESTIMACION_HUMANA")

    def test_strategy_deprecates_after_configured_no_traction_cycles(self):
        state = {
            "deprecation_threshold_cycles": 3,
            "strategies": [
                {
                    "id": "remote-software-work",
                    "status": "ACTIVA",
                    "cycles_without_traction": 2,
                    "traction_count": 0,
                    "last_traction_count": 0,
                }
            ],
        }
        data = {
            "opportunities": [
                {
                    "id": "job",
                    "source": "remotive",
                    "payout_potential_usd": 100,
                    "success_probability": 0.1,
                    "effort_hours": 1,
                    "risk_factor": 1,
                }
            ]
        }
        with (
            patch("scripts.strategy_scorer.read_json", side_effect=[data, state]),
            patch("scripts.strategy_scorer.write_json"),
            patch("scripts.strategy_scorer.write_text"),
            patch("scripts.strategy_scorer.append_log"),
        ):
            strategy_scorer.score_opportunities()

        self.assertEqual(state["strategies"][0]["status"], "DEPRECATED")

    def test_deprecation_pivots_to_highest_scored_alternative_strategy(self):
        state = {
            "deprecation_threshold_cycles": 1,
            "active_strategy_id": "remote-software-work",
            "strategies": [
                {
                    "id": "remote-software-work",
                    "status": "ACTIVA",
                    "cycles_without_traction": 0,
                    "traction_count": 0,
                    "last_traction_count": 0,
                },
                {
                    "id": "digital-product-ideas",
                    "status": "INACTIVA",
                    "cycles_without_traction": 0,
                    "traction_count": 0,
                },
            ],
        }
        data = {
            "opportunities": [
                {
                    "id": "job",
                    "kind": "job",
                    "title": "Job",
                    "payout_potential_usd": 100,
                    "success_probability": 0.1,
                    "effort_hours": 1,
                    "risk_factor": 1,
                },
                {
                    "id": "trend",
                    "kind": "trend",
                    "title": "Product trend",
                    "payout_potential_usd": 100,
                    "success_probability": 0.5,
                    "effort_hours": 1,
                    "risk_factor": 1,
                },
            ]
        }
        with (
            patch("scripts.strategy_scorer.read_json", side_effect=[data, state]),
            patch("scripts.strategy_scorer.write_json"),
            patch("scripts.strategy_scorer.write_text"),
            patch("scripts.strategy_scorer.append_log"),
        ):
            result = strategy_scorer.score_opportunities()

        self.assertEqual(result["pivoted_from"], "remote-software-work")
        self.assertEqual(result["active_strategy_id"], "digital-product-ideas")
        self.assertEqual(state["strategies"][0]["status"], "DEPRECATED")

    def test_dry_run_does_not_persist(self):
        with (
            patch("scripts.strategy_scorer.read_json", side_effect=[
                {"opportunities": []},
                strategy_scorer.DEFAULT_STATE,
            ]),
            patch("scripts.strategy_scorer.write_json") as write_json,
            patch("scripts.strategy_scorer.write_text") as write_text,
        ):
            result = strategy_scorer.score_opportunities(dry_run=True)

        self.assertEqual(result["scored_count"], 0)
        write_json.assert_not_called()
        write_text.assert_not_called()


if __name__ == "__main__":
    unittest.main()
