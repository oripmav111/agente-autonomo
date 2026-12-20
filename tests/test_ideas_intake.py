import os
import unittest
from unittest.mock import patch

from scripts import ideas_intake


class IdeasIntakeTests(unittest.TestCase):
    def test_blocks_real_money_requests_and_suggests_safe_alternative(self):
        idea = ideas_intake._new_idea(
            "github_issue", "42", "Transferir dinero", "Haz una transferencia de dinero."
        )

        self.assertEqual(idea["status"], "BLOQUEADA_SEGURIDAD")
        self.assertIn("paper trading", idea["safe_alternative"])

    def test_local_intake_adds_one_review_task_without_executing_idea(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("scripts.ideas_intake.read_json", return_value={"ideas": []}),
            patch(
                "scripts.ideas_intake.read_text",
                side_effect=lambda path, default="": (
                    "Crear una plantilla digital de presupuestos."
                    if path == "IDEAS_INBOX.md"
                    else "# Tareas\n"
                ),
            ),
            patch("scripts.ideas_intake.write_json") as write_json,
            patch("scripts.ideas_intake.write_text") as write_text,
            patch("scripts.ideas_intake.append_log"),
        ):
            result = ideas_intake.intake_ideas(local_only=True)

        self.assertEqual(result["new"], 1)
        saved = write_json.call_args.args[1]["ideas"][0]
        self.assertEqual(saved["status"], "PENDIENTE_APROBACION_HUMANA")
        self.assertIn("review-ideas", write_text.call_args.args[1])

    def test_dry_run_does_not_read_github_or_write_state(self):
        with (
            patch.dict(os.environ, {"GITHUB_TOKEN": "test", "GITHUB_REPOSITORY": "owner/repo"}),
            patch("scripts.ideas_intake.read_json", return_value={"ideas": []}),
            patch("scripts.ideas_intake.read_text", return_value="Idea de prueba."),
            patch("scripts.ideas_intake._github_request") as github_request,
            patch("scripts.ideas_intake.write_json") as write_json,
        ):
            result = ideas_intake.intake_ideas(dry_run=True)

        self.assertTrue(result["dry_run"])
        github_request.assert_not_called()
        write_json.assert_not_called()

    def test_inbox_sections_are_stable_and_separate(self):
        text = "# Bandeja\n\n## Idea uno\nAutomatizar una plantilla.\n\n## Idea dos\nCrear una guía."
        self.assertEqual(
            ideas_intake._split_inbox(text),
            ["Automatizar una plantilla.", "Crear una guía."],
        )


if __name__ == "__main__":
    unittest.main()
