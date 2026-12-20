import unittest
from unittest.mock import Mock, patch

from scripts import doctor_agent


class DoctorAgentTests(unittest.TestCase):
    def test_dry_run_does_not_launch_tests_repair_or_state_push(self):
        with (
            patch("scripts.doctor_agent._run_tests") as run_tests,
            patch("scripts.doctor_agent.subprocess.run") as run_subprocess,
            patch("scripts.doctor_agent.jarvis_core.publish_state_branch") as publish,
        ):
            result = doctor_agent.run_doctor(dry_run=True)

        self.assertTrue(result["dry_run"])
        run_tests.assert_not_called()
        run_subprocess.assert_not_called()
        publish.assert_not_called()

    def test_normal_run_restores_persisted_state_before_publishing(self):
        test_result = Mock(returncode=0, stdout="", stderr="")
        with (
            patch("scripts.doctor_agent.jarvis_core.restore_state", return_value={"restored": True}) as restore,
            patch("scripts.doctor_agent._run_tests", return_value=test_result),
            patch("scripts.doctor_agent.append_log"),
            patch("scripts.doctor_agent.jarvis_core.publish_state_branch", return_value={"published": True}) as publish,
        ):
            result = doctor_agent.run_doctor()

        restore.assert_called_once()
        publish.assert_called_once()
        self.assertEqual(result["restore"], {"restored": True})


if __name__ == "__main__":
    unittest.main()
