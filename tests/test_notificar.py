import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts import notificar


class NotificarTests(unittest.TestCase):
    def test_daily_dry_run_has_exact_subject_without_sending(self):
        now = datetime(2026, 12, 19, 12, tzinfo=timezone.utc)
        with (
            patch("scripts.notificar.read_json", return_value={"daily_sent_on": ""}),
            patch("scripts.notificar._report_body", return_value="daily body"),
            patch("scripts.notificar.send_email") as send_email,
        ):
            result = notificar.send_notification("daily", dry_run=True, now=now)

        self.assertEqual(result["subject"], "[JARVIS] Reporte diario — 2026-12-19")
        self.assertEqual(result["body"], "daily body")
        send_email.assert_not_called()

    def test_daily_deduplication_does_not_send_twice(self):
        now = datetime(2026, 12, 19, 12, tzinfo=timezone.utc)
        with (
            patch("scripts.notificar.read_json", return_value={"daily_sent_on": "2026-12-19"}),
            patch("scripts.notificar.send_email") as send_email,
        ):
            result = notificar.send_notification("daily", now=now)

        self.assertFalse(result["sent"])
        send_email.assert_not_called()

    def test_weekly_subject_uses_required_format(self):
        now = datetime(2026, 12, 20, tzinfo=timezone.utc)
        with (
            patch("scripts.notificar.read_json", return_value={"weekly_sent_iso": ""}),
            patch("scripts.notificar._report_body", return_value="weekly body"),
        ):
            result = notificar.send_notification("weekly", dry_run=True, now=now)

        self.assertEqual(result["subject"], "[JARVIS] Resumen semanal + pendientes")

    def test_build_only_report_is_confined_to_runner_temp(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.md"
            with (
                patch.dict(os.environ, {"RUNNER_TEMP": directory, "REPORT_PATH": str(output)}),
                patch("scripts.notificar._report_body", return_value="weekly report"),
            ):
                result = notificar.build_only_report("weekly")

            self.assertEqual(result, output)
            self.assertEqual(output.read_text(encoding="utf-8"), "weekly report\n")


if __name__ == "__main__":
    unittest.main()
