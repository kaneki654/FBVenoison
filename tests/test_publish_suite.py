"""The published suite package and manifest.json, as the Release center reads them."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import tools_publish_suite as publish  # noqa: E402
import updater  # noqa: E402


class PublishSuiteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.build = Path(self.temp.name) / "FBVenoison"
        (self.build / "FBPoison").mkdir(parents=True)
        (self.build / "FBVenom").mkdir()
        (self.build / "FBVenoison.exe").write_bytes(b"MZ hub")
        (self.build / "FBPoison" / "FBPoison.exe").write_bytes(b"MZ poison")
        (self.build / "FBVenom" / "FBVenom.exe").write_bytes(b"MZ venom")
        # private state that must never ship
        (self.build / "boxes.json").write_text("{}")
        (self.build / "FBPoison" / "poison_private.json").write_text('{"update_token": "x"}')
        (self.build / "FBVenom" / "venom_ai.json").write_text('{"key": "x"}')
        self.out = Path(self.temp.name) / "release"

    def test_package_and_manifest_pass_the_release_centers_own_checks(self):
        package, manifest, skipped = publish.package_suite(self.build, self.out, "3.0.1", "notes")
        self.assertEqual(package.name, "FBVenoison-3.0.1.zip")
        self.assertEqual(manifest["url"],
                         "https://github.com/kaneki654/FBVenoison/releases/download/v3.0.1/FBVenoison-3.0.1.zip")
        self.assertEqual(manifest["sha256"], hashlib.sha256(package.read_bytes()).hexdigest())
        written = json.loads((self.out / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(written, manifest)
        checked = updater.validate_manifest(written)       # what every PC runs
        self.assertEqual(checked["suffix"], ".zip")
        self.assertTrue(updater.is_newer("3.0.1", "3.0.0"))

    def test_private_files_never_ship(self):
        package, _, skipped = publish.package_suite(self.build, self.out, "3.0.1")
        names = zipfile.ZipFile(package).namelist()
        self.assertIn("FBVenoison/FBVenom/FBVenom.exe", names)
        for private in ("boxes.json", "poison_private.json", "venom_ai.json"):
            self.assertFalse(any(name.endswith(private) for name in names), private)
        self.assertEqual(len(skipped), 3)

    def test_the_release_center_checks_the_latest_release_address(self):
        with patch.dict("os.environ", {"FBVENOISON_UPDATE_URL": ""}):
            self.assertEqual(updater.update_address(),
                             "https://github.com/kaneki654/FBVenoison/releases/latest/download/manifest.json")

    def test_a_missing_build_or_a_bad_version_is_refused(self):
        with self.assertRaises(SystemExit):
            publish.package_suite(Path(self.temp.name) / "nothing", self.out, "3.0.1")
        with self.assertRaises(SystemExit):
            publish.package_suite(self.build, self.out, "latest")


if __name__ == "__main__":
    unittest.main()
