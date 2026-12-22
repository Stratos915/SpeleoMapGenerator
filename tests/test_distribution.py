"""Standard-library migration tests: no network or publication."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import verify_distribution as migration

FEED = Path(__file__).resolve().parents[1] / "plugins.xml"


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.data = FEED.read_bytes()

    def test_pinned_or_release_feed(self):
        self.assertIn(migration.verify_feed(self.data), (migration.PINNED_URL, migration.RELEASE_URL))
        original = migration.rewrite_feed(self.data, migration.LEGACY_URL)
        for url in (migration.PINNED_URL, migration.RELEASE_URL):
            staged = migration.rewrite_feed(original, url)
            self.assertEqual(staged, original.replace(migration.LEGACY_URL.encode(), url.encode()))
            self.assertEqual(migration.rewrite_feed(staged, migration.LEGACY_URL), original)

    def test_version_cannot_change(self):
        with self.assertRaises(ValueError):
            migration.verify_feed(self.data.replace(b'version="1.1"', b'version="1.2.3"'))

    def test_stable_cannot_become_experimental(self):
        with self.assertRaises(ValueError):
            migration.verify_feed(self.data.replace(b"<experimental>False</experimental>", b"<experimental>True</experimental>"))

    def test_file_name_cannot_change(self):
        with self.assertRaises(ValueError):
            migration.verify_feed(self.data.replace(b"<file_name>SpeleoMapGenerator.zip", b"<file_name>candidate.zip"))

    def test_unknown_url_refused(self):
        with self.assertRaises(ValueError):
            migration.rewrite_feed(self.data, "https://example.invalid/anything.zip")

    def test_duplicate_feed_url_refused(self):
        with self.assertRaises(ValueError):
            migration.verify_feed(self.data.replace(b"</pyqgis_plugin>", b"<download_url>" + migration.PINNED_URL.encode() + b"</download_url></pyqgis_plugin>"))

    def test_dtd_refused(self):
        with self.assertRaises(ValueError):
            migration.verify_feed(b"<!DOCTYPE plugins>" + self.data)

    def test_wrong_archive_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "wrong.zip"
            p.write_bytes(b"not the distributed ZIP")
            with self.assertRaises(ValueError):
                migration.verify_stable(p)

    def test_modified_public_asset_refused(self):
        class FakeResponse(io.BytesIO):
            status = 200
            def geturl(self):
                return migration.RELEASE_URL
        with patch.object(migration, "build_opener") as opener:
            opener.return_value.open.return_value = FakeResponse(b"other bytes")
            with self.assertRaises(ValueError):
                migration.verify_public_release()

    def test_insecure_redirect_refused(self):
        handler = migration.HttpsOnlyRedirect()
        with self.assertRaises(ValueError):
            handler.redirect_request(None, None, 302, "", {}, "http://example.invalid/asset")

    def test_release_unavailable_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "prepared.xml"
            with patch.object(migration, "verify_stable"), patch.object(migration, "verify_public_release", side_effect=ValueError("not public")), patch("sys.argv", ["verify_distribution", "--feed", str(FEED), "--stable-zip", "unused.zip", "--prepare", "release", "--output", str(out)]):
                with self.assertRaises(ValueError):
                    migration.main()
            self.assertFalse(out.exists())
