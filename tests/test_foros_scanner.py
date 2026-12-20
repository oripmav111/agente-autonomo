import unittest
from unittest.mock import patch

from scripts import foros_scanner


class ForosScannerTests(unittest.TestCase):
    def test_scan_source_accepts_only_https_links(self):
        document = b"""<rss><channel><item>
          <title>Freelance &amp; SaaS</title>
          <link>https://example.test/post</link>
        </item><item><title>Unsafe</title><link>javascript:alert(1)</link></item></channel></rss>"""
        with patch("scripts.foros_scanner.get_bytes", return_value=document):
            items = foros_scanner.scan_source("test", "https://reddit.com/r/test/.rss")

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "Freelance & SaaS")

    def test_rejects_xml_entities(self):
        document = b'<!DOCTYPE rss [<!ENTITY x "bad">]><rss><channel></channel></rss>'
        with (
            patch("scripts.foros_scanner.get_bytes", return_value=document),
            self.assertRaisesRegex(RuntimeError, "XML bloqueado"),
        ):
            foros_scanner.scan_source("test", "https://reddit.com/r/test/.rss")

    def test_dry_run_has_no_writes_or_fetches(self):
        with (
            patch("scripts.foros_scanner.get_bytes") as get_bytes,
            patch("scripts.foros_scanner.write_json") as write_json,
        ):
            result = foros_scanner.scan(dry_run=True)

        self.assertTrue(result["dry_run"])
        get_bytes.assert_not_called()
        write_json.assert_not_called()


if __name__ == "__main__":
    unittest.main()
