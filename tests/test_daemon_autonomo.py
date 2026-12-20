import builtins
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import daemon_autonomo


class ParseTasksTests(unittest.TestCase):
    def test_accepts_only_known_task_ids(self):
        tasks = daemon_autonomo.parse_tasks(
            "# Tareas\n- [ ] run-tests\n- [ ] check-syntax\n- [x] run-tests\n"
        )

        self.assertEqual(tasks, [(1, "run-tests"), (2, "check-syntax")])

    def test_rejects_shell_commands_and_extra_arguments(self):
        for line in (
            "- [ ] python -c print(1)",
            "- [ ] run-tests && id",
            "- [ ] run-tests extra",
            "- [ ] unknown-task",
        ):
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    daemon_autonomo.parse_tasks(line)

    def test_rejects_duplicate_tasks(self):
        with self.assertRaisesRegex(ValueError, "duplicada"):
            daemon_autonomo.parse_tasks("- [ ] run-tests\n- [ ] run-tests")

    def test_subprocess_environment_does_not_include_api_secrets(self):
        with patch.dict(
            os.environ,
            {
                "OPENROUTER_API_KEY": "openrouter-test",
                "GEMINI_API_KEY": "gemini-test",
                "GROQ_API_KEY": "groq-test",
                "HF_TOKEN": "hf-test",
                "RESEND_API_KEY": "resend-test",
                "RESEND_FROM_EMAIL": "agent@example.test",
                "GITHUB_TOKEN": "github-test",
                "GH_TOKEN": "gh-test",
                "PATH": "/usr/bin",
            },
            clear=True,
        ):
            environment = daemon_autonomo.safe_environment()

        self.assertNotIn("OPENROUTER_API_KEY", environment)
        self.assertNotIn("GEMINI_API_KEY", environment)
        self.assertNotIn("GROQ_API_KEY", environment)
        self.assertNotIn("HF_TOKEN", environment)
        self.assertNotIn("RESEND_API_KEY", environment)
        self.assertNotIn("RESEND_FROM_EMAIL", environment)
        self.assertNotIn("GITHUB_TOKEN", environment)
        self.assertNotIn("GH_TOKEN", environment)
        self.assertEqual(environment["PATH"], "/usr/bin")


class PatchValidationTests(unittest.TestCase):
    def test_patch_context_selects_the_script_related_to_a_test_failure(self):
        sources = daemon_autonomo.patch_sources(
            'File "/repo/tests/test_income_scout.py", line 42, in test_parser'
        )

        self.assertEqual(
            sources,
            (daemon_autonomo.ROOT / "scripts" / "income_scout.py",),
        )

    def test_patch_cannot_modify_a_script_outside_selected_context(self):
        patch_text = (
            "diff --git a/scripts/notify.py b/scripts/notify.py\n"
            "--- a/scripts/notify.py\n"
            "+++ b/scripts/notify.py\n"
            "@@ -1 +1 @@\n"
            "-old\n"
            "+new\n"
        )
        allowed = (daemon_autonomo.ROOT / "scripts" / "daemon_autonomo.py",)

        with self.assertRaisesRegex(ValueError, "contexto seleccionado"):
            daemon_autonomo.validate_patch(patch_text, allowed)

    def test_accepts_a_diff_for_an_existing_agent_script(self):
        patch_text = (
            "diff --git a/scripts/notify.py b/scripts/notify.py\n"
            "index 1111111..2222222 100644\n"
            "--- a/scripts/notify.py\n"
            "+++ b/scripts/notify.py\n"
            "@@ -1,1 +1,1 @@\n"
            "-import json\n"
            "+import json  # unchanged behavior\n"
        )

        targets = daemon_autonomo.validate_patch(patch_text)

        self.assertEqual(targets, (daemon_autonomo.ROOT / "scripts" / "notify.py",))

    def test_rejects_paths_outside_the_agent_scripts(self):
        patch_text = (
            "diff --git a/tests/test_notify.py b/tests/test_notify.py\n"
            "--- a/tests/test_notify.py\n"
            "+++ b/tests/test_notify.py\n"
            "@@ -1 +1 @@\n"
            "-old\n"
            "+new\n"
        )

        with self.assertRaises(ValueError):
            daemon_autonomo.validate_patch(patch_text)

    def test_patch_is_rolled_back_when_the_retry_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir()
            target = scripts / "notify.py"
            target.write_text("before\n", encoding="utf-8")
            self._initialize_repo(root)
            patch_text = self._patch("before", "after")
            runner_temp = root / "runner-temp"

            with (
                patch.object(daemon_autonomo, "ROOT", root),
                patch.object(daemon_autonomo, "PATCH_FILES", (target,)),
                patch.dict(os.environ, {"RUNNER_TEMP": str(runner_temp)}),
                patch.object(
                    daemon_autonomo,
                    "run_task",
                    return_value=daemon_autonomo.CommandResult("run-tests", 1, "still failing"),
                ),
            ):
                fixed, message, artifact = daemon_autonomo.apply_and_verify_patch(
                    patch_text, "run-tests"
                )

            self.assertFalse(fixed)
            self.assertIn("revertido", message)
            self.assertEqual(target.read_text(encoding="utf-8"), "before\n")
            self.assertTrue(artifact and artifact.is_file())

    @staticmethod
    def _patch(old: str, new: str) -> str:
        return (
            "diff --git a/scripts/notify.py b/scripts/notify.py\n"
            "--- a/scripts/notify.py\n"
            "+++ b/scripts/notify.py\n"
            "@@ -1 +1 @@\n"
            f"-{old}\n"
            f"+{new}\n"
        )

    @staticmethod
    def _initialize_repo(root: Path) -> None:
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "add", "scripts/notify.py"], cwd=root, check=True)
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.test",
                "commit",
                "-qm",
                "test fixture",
            ],
            cwd=root,
            check=True,
        )

    def test_rejects_file_creation(self):
        patch_text = (
            "diff --git a/scripts/new.py b/scripts/new.py\n"
            "new file mode 100644\n"
            "--- /dev/null\n"
            "+++ b/scripts/new.py\n"
            "@@ -0,0 +1 @@\n"
            "+print('not allowed')\n"
        )

        with self.assertRaises(ValueError):
            daemon_autonomo.validate_patch(patch_text)


class TaskCompletionTests(unittest.TestCase):
    def test_marks_only_the_selected_task_complete(self):
        with tempfile.TemporaryDirectory() as directory:
            tasks_file = Path(directory) / "TAREAS.md"
            tasks_file.write_text("# Tareas\n- [ ] run-tests\n", encoding="utf-8")
            with patch.object(daemon_autonomo, "TASKS_FILE", tasks_file):
                daemon_autonomo.mark_task_complete(1)

            self.assertEqual(
                tasks_file.read_text(encoding="utf-8"),
                "# Tareas\n- [x] run-tests\n",
            )


class PrivilegeTests(unittest.TestCase):
    def test_refuses_to_run_as_root(self):
        with (
            patch.object(daemon_autonomo.os, "geteuid", return_value=0),
            patch.object(sys, "argv", ["daemon_autonomo.py"]),
            patch.object(builtins, "print") as print_message,
        ):
            result = daemon_autonomo.main()

        self.assertEqual(result, 1)
        print_message.assert_called_once()


if __name__ == "__main__":
    unittest.main()
