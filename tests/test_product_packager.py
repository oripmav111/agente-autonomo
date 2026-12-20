import tempfile
import unittest
from pathlib import Path

from scripts import product_packager


class ProductPackagerTests(unittest.TestCase):
    def test_dry_run_does_not_create_package(self):
        result = product_packager.package_draft("drafts/example.md", dry_run=True)
        self.assertTrue(result["dry_run"])
        self.assertFalse((Path.cwd() / result["would_create"]).exists())

    def test_rejects_absolute_or_path_traversal(self):
        with self.assertRaisesRegex(ValueError, "dentro del repositorio"):
            product_packager.package_draft("/tmp/example.md")
        with self.assertRaisesRegex(ValueError, "dentro del repositorio"):
            product_packager.package_draft("../example.md")


if __name__ == "__main__":
    unittest.main()
