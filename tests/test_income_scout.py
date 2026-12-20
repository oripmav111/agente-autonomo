import unittest
from unittest.mock import patch

from scripts import income_scout


class IncomeScoutTests(unittest.TestCase):
    def test_parses_rss_as_text_and_skips_non_https_links(self):
        document = b"""<rss><channel><item>
          <title>Python &amp; Automation</title>
          <company>Example Co</company>
          <link>https://jobs.example.test/1</link>
          <description><![CDATA[<p>Remote work</p>]]></description>
          <pubDate>Sat, 19 Dec 2026 10:00:00 GMT</pubDate>
        </item><item><title>Unsafe</title><link>javascript:alert(1)</link></item></channel></rss>"""
        with patch("scripts.income_scout.get_bytes", return_value=document):
            results = income_scout.fetch_feed(income_scout.FEEDS[0])

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Python & Automation")
        self.assertEqual(results[0]["summary"], "Remote work")
        self.assertIsNone(results[0]["payout_potential_usd"])

    def test_rejects_xml_entity_declarations(self):
        document = b'<!DOCTYPE rss [<!ENTITY x "bad">]><rss><item><title>&x;</title></item></rss>'
        with (
            patch("scripts.income_scout.get_bytes", return_value=document),
            self.assertRaisesRegex(RuntimeError, "declaraciones XML"),
        ):
            income_scout.fetch_feed(income_scout.FEEDS[0])

    def test_refuses_a_feed_outside_the_fixed_allowlist(self):
        feed = dict(income_scout.FEEDS[0], url="https://attacker.example/feed")
        with self.assertRaisesRegex(ValueError, "allowlist"):
            income_scout.fetch_feed(feed)

    def test_preserves_human_roi_estimates_when_refreshing(self):
        existing = {
            "opportunities": [
                {
                    "url": "https://jobs.example.test/1",
                    "payout_potential_usd": 250,
                    "success_probability": 0.3,
                    "effort_hours": 5,
                    "risk_factor": 2,
                    "traction_count": 1,
                }
            ]
        }
        item = {
            "url": "https://jobs.example.test/1",
            "id": "remotive:one",
            "source": "remotive",
            "title": "New title",
            "status": "PENDIENTE_ESTIMACION_HUMANA",
            "payout_potential_usd": None,
            "success_probability": None,
            "effort_hours": None,
            "risk_factor": None,
            "traction_count": None,
        }
        with (
            patch("scripts.income_scout.read_json", return_value=existing),
            patch("scripts.income_scout.fetch_feed", side_effect=[[item], [], []]),
            patch("scripts.income_scout.write_json") as write_json,
            patch("scripts.income_scout.append_log"),
        ):
            result = income_scout.refresh_opportunities()

        saved = write_json.call_args.args[1]["opportunities"][0]
        self.assertEqual(result["fetched"], 1)
        self.assertEqual(saved["payout_potential_usd"], 250)
        self.assertEqual(saved["traction_count"], 1)

    def test_dry_run_does_not_fetch_or_write(self):
        with (
            patch("scripts.income_scout.fetch_feed") as fetch,
            patch("scripts.income_scout.write_json") as write_json,
        ):
            result = income_scout.refresh_opportunities(dry_run=True)

        self.assertTrue(result["dry_run"])
        fetch.assert_not_called()
        write_json.assert_not_called()


if __name__ == "__main__":
    unittest.main()
