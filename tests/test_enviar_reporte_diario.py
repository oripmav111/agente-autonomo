import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import enviar_reporte_diario


class ReportTests(unittest.TestCase):
    def test_builds_weekly_report_from_project_records(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "LOG.md").write_text(
                "# Registro\n- 2026-12-19T20:00:00+00:00: tareas comprobadas\n",
                encoding="utf-8",
            )
            (root / "TAREAS.md").write_text("# Tareas\n- [ ] run-tests\n", encoding="utf-8")
            (root / "PENDIENTES_SEMANA.md").write_text(
                "# Pendientes\n- Revisar el resultado\n",
                encoding="utf-8",
            )
            with patch.object(enviar_reporte_diario, "ROOT", root):
                report = enviar_reporte_diario.build_report(weekly=True)

        self.assertIn("Resumen semanal", report)
        self.assertIn("tareas comprobadas", report)
        self.assertIn("Revisar el resultado", report)
        self.assertIn("No se publicaron contenidos", report)

    def test_build_only_writes_report_to_the_runner_temp_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "weekly.md"
            with (
                patch.dict(
                    os.environ,
                    {"RUNNER_TEMP": directory, "REPORT_PATH": str(path)},
                ),
                patch.object(
                    sys,
                    "argv",
                    ["enviar_reporte_diario.py", "--weekly", "--build-only"],
                ),
            ):
                result = enviar_reporte_diario.main()

            self.assertEqual(result, 0)
            self.assertIn("Resumen semanal", path.read_text(encoding="utf-8"))

    def test_send_existing_uses_resend_without_rebuilding_the_report(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "weekly.md"
            path.write_text("weekly report body", encoding="utf-8")
            with (
                patch.dict(
                    os.environ,
                    {"RUNNER_TEMP": directory, "REPORT_PATH": str(path)},
                ),
                patch.object(
                    sys,
                    "argv",
                    ["enviar_reporte_diario.py", "--weekly", "--send-existing"],
                ),
                patch("scripts.enviar_reporte_diario.send_email", return_value="email-1") as send,
            ):
                result = enviar_reporte_diario.main()

        self.assertEqual(result, 0)
        send.assert_called_once_with("Reporte semanal del agente autónomo", "weekly report body")


if __name__ == "__main__":
    unittest.main()
