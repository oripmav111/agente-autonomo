import unittest
from unittest.mock import patch
from urllib.error import URLError

from scripts import http_guard


class HttpGuardTests(unittest.TestCase):
    def test_accepts_allowlisted_https_and_normalizes_fragment(self):
        self.assertEqual(
            http_guard.validate_url("https://news.ycombinator.com/rss#section"),
            "https://news.ycombinator.com/rss",
        )

    def test_rejects_non_https_private_hosts_credentials_and_ports(self):
        for value in (
            "http://news.ycombinator.com/rss",
            "https://127.0.0.1/admin",
            "https://attacker.example",
            "https://user:pass@api.github.com/repos",
            "https://api.github.com:444/repos",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                http_guard.validate_url(value)

    def test_redirect_must_remain_on_the_same_allowlisted_host(self):
        handler = http_guard._SameHostRedirect()
        request = type("Request", (), {"full_url": "https://github.com/repo"})()
        with self.assertRaises(URLError):
            handler.redirect_request(
                request,
                None,
                302,
                "Found",
                {},
                "https://api.github.com/repo",
            )

    def test_get_bytes_rejects_oversized_content(self):
        response = type(
            "Response",
            (),
            {
                "geturl": lambda self: "https://news.ycombinator.com/rss",
                "read": lambda self, size: b"012345",
                "__enter__": lambda self: self,
                "__exit__": lambda self, *args: None,
            },
        )()
        with patch("scripts.http_guard.build_opener") as build_opener:
            build_opener.return_value.open.return_value = response
            with self.assertRaisesRegex(RuntimeError, "excede"):
                http_guard.get_bytes("https://news.ycombinator.com/rss", max_bytes=5)


if __name__ == "__main__":
    unittest.main()
