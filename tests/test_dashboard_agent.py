import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import dashboard_agent


class DashboardAgentTests(unittest.TestCase):
    def test_escapes_untrusted_titles_and_urls(self):
        with tempfile.TemporaryDirectory() as directory:
            drafts = Path(directory) / "drafts"
            drafts.mkdir()
            with (
                patch("scripts.dashboard_agent.read_json", side_effect=[
                    {
                        "opportunities": [
                            {
                                "title": "<script>alert(1)</script>",
                                "url": 'https://example.test/" onmouseover="alert(1)',
                                "roi_estimated_usd_per_hour": 2.5,
                            }
                        ]
                    },
                    {"status": "SKIPPED"},
                ]),
                patch("scripts.dashboard_agent.read_text", side_effect=[
                    "- `remote-software-work`: **ACTIVA**",
                    "- Meta: USD 100 por semana",
                ]),
                patch("scripts.dashboard_agent.safe_path", return_value=drafts),
            ):
                page = dashboard_agent.render_dashboard()

        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertNotIn("<script>", page)
        self.assertNotIn('onmouseover="alert(1)', page)

    def test_dry_run_does_not_write_dashboard(self):
        with (
            patch("scripts.dashboard_agent.render_dashboard", return_value="<html></html>"),
            patch("scripts.dashboard_agent.write_text") as write_text,
        ):
            result = dashboard_agent.update_dashboard(dry_run=True)

        self.assertTrue(result["dry_run"])
        write_text.assert_not_called()


if __name__ == "__main__":
    unittest.main()
