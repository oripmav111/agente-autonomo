import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import media_router


class MediaRouterTests(unittest.TestCase):
    def test_video_is_skipped_without_external_provider(self):
        result = media_router.generate_video(prompt="demo")
        self.assertEqual(result["status"], "SKIPPED")

    def test_image_placeholder_is_local_and_escapes_label(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            site = root / "site"
            target = site / "placeholder.svg"
            site.mkdir()

            def safe_path(value):
                if str(value) == "site":
                    return site
                if str(value) == ".":
                    return root
                return target

            with (
                patch("scripts.media_router.safe_path", side_effect=safe_path),
                patch("scripts.media_router.write_text") as write_text,
                patch("scripts.media_router.append_log"),
            ):
                result = media_router.make_image_placeholder(
                    "site/placeholder.svg", "<script>alert(1)</script>"
                )

        self.assertEqual(result, target)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", write_text.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
