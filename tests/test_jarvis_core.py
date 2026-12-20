import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import jarvis_core


class JarvisCoreTests(unittest.TestCase):
    def test_dry_run_does_not_run_stages_or_write_state(self):
        with (
            patch("scripts.jarvis_core.ideas_intake.intake_ideas") as ideas,
            patch("scripts.jarvis_core.income_scout.refresh_opportunities") as scout,
            patch("scripts.jarvis_core.publish_state_branch") as publish,
        ):
            result = jarvis_core.run_cycle(dry_run=True)

        self.assertTrue(result["dry_run"])
        self.assertFalse(result["network"])
        self.assertFalse(result["writes"])
        ideas.assert_not_called()
        scout.assert_not_called()
        publish.assert_not_called()

    def test_workflow_script_entrypoint_runs_from_repository_root(self):
        result = subprocess.run(
            [sys.executable, "scripts/jarvis_core.py", "--dry-run"],
            cwd=jarvis_core.ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("'dry_run': True", result.stdout)

    def test_task_merge_preserves_main_tasks_and_saved_completion(self):
        main = "# Tareas\n- [ ] run-tests\n- [ ] check-syntax\n"
        stored = "# Tareas\n- [x] run-tests\n- [x] review-ideas\n"

        merged = jarvis_core._merge_tasks(main, stored)

        self.assertIn("- [x] run-tests", merged)
        self.assertIn("- [ ] check-syntax", merged)
        self.assertIn("- [x] review-ideas", merged)

    def test_state_allowlist_excludes_source_and_executable_files(self):
        self.assertTrue(jarvis_core._state_allowed("OPORTUNIDADES.json"))
        self.assertTrue(jarvis_core._state_allowed("drafts/proposal.md"))
        self.assertTrue(jarvis_core._state_allowed("dashboard/index.html"))
        self.assertFalse(jarvis_core._state_allowed("scripts/jarvis_core.py"))
        self.assertFalse(jarvis_core._state_allowed("drafts/subdir/unsafe.md"))
        self.assertFalse(jarvis_core._state_allowed("dashboard/app.js"))

    def test_state_is_never_pushed_outside_actions(self):
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "false"}, clear=True):
            result = jarvis_core.publish_state_branch()
        self.assertFalse(result["published"])

    def test_state_restore_refuses_symlink_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.json"
            source.write_text('{"safe": true}', encoding="utf-8")
            destination = root / "worktree"
            destination.mkdir()
            outside = root / "outside.json"
            outside.write_text("do not overwrite", encoding="utf-8")
            (destination / "IDEAS.json").symlink_to(outside)

            with (
                patch.object(jarvis_core, "STATE_FILES", ("IDEAS.json",)),
                patch.object(jarvis_core, "STATE_DIRS", ()),
                patch("scripts.jarvis_core.safe_path", return_value=source),
            ):
                with self.assertRaisesRegex(RuntimeError, "Destino de estado no seguro"):
                    jarvis_core._collect_state(destination)


if __name__ == "__main__":
    unittest.main()
