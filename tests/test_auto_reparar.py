import builtins
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import auto_reparar


class RepairTaskTests(unittest.TestCase):
    def test_stops_after_a_passing_attempt(self):
        with (
            patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"}),
            patch.object(auto_reparar.agent, "source_is_clean", return_value=True),
            patch.object(auto_reparar.agent, "request_patch", side_effect=["diff 1", "diff 2"]) as request,
            patch.object(auto_reparar.agent, "validate_patch", return_value=(Path("scripts/notify.py"),)),
            patch.object(
                auto_reparar.agent,
                "apply_and_verify_patch",
                side_effect=[
                    (False, "still failing", None),
                    (True, "tests passed", Path("/tmp/repair.patch")),
                ],
            ),
            patch.object(auto_reparar, "publish_fix_branch", return_value="branch created"),
        ):
            repaired, message = auto_reparar.repair_task("run-tests", "initial failure", False)

        self.assertTrue(repaired)
        self.assertIn("tests passed", message)
        self.assertEqual(request.call_count, 2)

    def test_caps_failed_repair_attempts_at_three(self):
        with (
            patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"}),
            patch.object(auto_reparar.agent, "source_is_clean", return_value=True),
            patch.object(
                auto_reparar.agent,
                "request_patch",
                return_value="invalid diff",
            ) as request,
            patch.object(
                auto_reparar.agent,
                "validate_patch",
                side_effect=ValueError("not a diff"),
            ),
        ):
            repaired, message = auto_reparar.repair_task("run-tests", "initial failure", False)

        self.assertFalse(repaired)
        self.assertIn("3 intentos", message)
        self.assertEqual(request.call_count, 3)

    def test_dry_run_does_not_request_a_patch(self):
        with patch.object(auto_reparar.agent, "request_patch") as request:
            repaired, message = auto_reparar.repair_task("run-tests", "failure", True)

        self.assertFalse(repaired)
        self.assertIn("Dry-run", message)
        request.assert_not_called()

    def test_missing_free_provider_does_not_retry_or_call_the_model(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(auto_reparar.agent, "source_is_clean", return_value=True),
            patch.object(auto_reparar.agent, "request_patch") as request,
        ):
            repaired, message = auto_reparar.repair_task("run-tests", "failure", False)

        self.assertFalse(repaired)
        self.assertIn("proveedor gratuito", message)
        request.assert_not_called()

    def test_local_repair_does_not_push_a_branch(self):
        with (
            patch.dict(os.environ, {"GITHUB_ACTIONS": "false"}, clear=True),
            patch.object(auto_reparar, "run_git") as run_git,
        ):
            message = auto_reparar.publish_fix_branch(
                "run-tests", (Path("scripts/notify.py"),)
            )

        self.assertIn("no se creó ni subió", message)
        run_git.assert_not_called()

    def test_actions_repair_branch_is_scoped_under_fix(self):
        success = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")
        with (
            patch.dict(
                os.environ,
                {
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_RUN_ID": "42",
                    "GITHUB_RUN_ATTEMPT": "1",
                    "OPENROUTER_API_KEY": "test-key",
                },
                clear=True,
            ),
            patch.object(auto_reparar, "run_git", return_value=success) as run_git,
        ):
            message = auto_reparar.publish_fix_branch(
                "run-tests", (Path("scripts/notify.py"),)
            )

        self.assertIn("fix/auto-repair-42-1", message)
        git_commands = [call.args[0] for call in run_git.call_args_list]
        self.assertIn(["switch", "--create", "fix/auto-repair-42-1"], git_commands)
        self.assertIn(["push", "-u", "origin", "fix/auto-repair-42-1"], git_commands)


class PrivilegeTests(unittest.TestCase):
    def test_repair_script_refuses_root(self):
        with (
            patch.object(auto_reparar.os, "geteuid", return_value=0),
            patch.object(sys, "argv", ["auto_reparar.py"]),
            patch.object(builtins, "print") as print_message,
        ):
            result = auto_reparar.main()

        self.assertEqual(result, 1)
        print_message.assert_called_once()


if __name__ == "__main__":
    unittest.main()
