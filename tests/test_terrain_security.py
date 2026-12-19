"""Regression cases for archive filtering and per-run online permission."""
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from SpeleoMapGenerator import smg_terrain_security as sec

TIFF = b"II*\x00" + b"fixture"  # signature-only fixture; live GDAL test checks actual format


class TerrainSecurityTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = self.root / "source.zip"

    def zip(self, entries):
        with ZipFile(self.archive, "w", ZIP_DEFLATED) as z:
            for name, data in entries:
                z.writestr(name, data)
        return self.archive

    def test_selected_tiff_only_and_cleanup(self):
        p = self.zip([("archive/DTM.tif", TIFF), ("archive/DSM.tif", TIFF+b"DSM"),
                      ("archive/ignore.vrt", b"<VRTDataset/>"), ("archive/info.txt", b"readme")])
        with sec.lidar_sources(p) as sources:
            self.assertEqual(len(sources), 1)
            tmp = Path(sources[0]).parent
            self.assertEqual(Path(sources[0]).read_bytes(), TIFF)
            self.assertEqual(len(list(tmp.iterdir())), 1)
        self.assertFalse(tmp.exists())

    def test_reject_unsafe_paths_even_when_ignored(self):
        for name in ("../bad.txt", "/absolute.txt", "a/../bad.txt", "C:/bad.txt", "a\\bad.txt",
                     "a//bad.txt", "a/./bad.txt"):
            with self.subTest(name=name):
                self.zip([("valid.tif", TIFF), (name, b"ignored")])
                with self.assertRaises(ValueError), sec.lidar_sources(self.archive):
                    self.fail("unsafe archive accepted")

    def test_symlink(self):
        i = ZipInfo("malicious.tif")
        i.create_system = 3
        i.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.zip([("valid.tif", TIFF), (i, b"target")])
        with self.assertRaises(ValueError), sec.lidar_sources(self.archive):
            self.fail("symlink accepted")

    def test_case_collision(self):
        self.zip([("Tile.tif", TIFF), ("tile.TIF", TIFF)])
        with self.assertRaises(ValueError), sec.lidar_sources(self.archive):
            self.fail("duplicate accepted")

    def test_fake_tiff(self):
        self.zip([("DTM.tif", b"<VRTDataset/>")])
        with self.assertRaises(ValueError), sec.lidar_sources(self.archive):
            self.fail("VRT accepted as TIFF")

    def test_archive_limits(self):
        self.zip([("a.tif", TIFF), ("b.tif", TIFF)])
        for field, cap in (("MAX_MEMBERS", 1), ("MAX_TIFFS", 1), ("MAX_MEMBER_BYTES", 5),
                           ("MAX_TOTAL_BYTES", len(TIFF))):
            with self.subTest(field=field), patch.object(sec, field, cap):
                with self.assertRaises(ValueError), sec.lidar_sources(self.archive):
                    self.fail("archive limit ignored")

    def test_local_directory_filters(self):
        (self.root / "dtm.TIFF").write_bytes(TIFF)
        (self.root / "bad.tif.aux.xml").write_bytes(TIFF)
        (self.root / "bad.vrt").write_bytes(TIFF)
        (self.root / "bad.tif").write_bytes(b"<VRTDataset/>")
        (self.root / "link.tif").symlink_to(self.root / "dtm.TIFF")
        with sec.lidar_sources(self.root) as sources:
            self.assertEqual(sources, [str(self.root / "dtm.TIFF")])

    def test_empty_source_rejected(self):
        with self.assertRaises(ValueError), sec.lidar_sources(""):
            self.fail("empty input accepted")

    def test_explicit_permission(self):
        settings = dict(enable=True, basemap="esri", catasto=True, dem="copernicus")
        for value in (None, False, "true", 1):
            t = sec.terrain_policy(dict(settings, allow_online=value))
            self.assertFalse(t["allow_online"])
            self.assertEqual((t["basemap"], t["catasto"], t["dem"]), ("", False, "auto"))
        t = sec.terrain_policy(dict(settings, allow_online=True))
        self.assertEqual((t["basemap"], t["catasto"], t["dem"]), ("esri", True, "copernicus"))
        self.assertEqual(sec.terrain_policy({"dem":"lidar"})["dem"], "lidar")
        self.assertEqual(sec.terrain_policy({"dem":"file"})["dem"], "file")

    def test_url_guard(self):
        with self.assertRaises(PermissionError):
            sec.https_url("https://example.invalid/", False)
        for url in ("http://example.invalid/", "file:///tmp/x", "https://user@example.invalid/x"):
            with self.assertRaises(ValueError):
                sec.https_url(url, True)
        self.assertEqual(sec.https_url("https://example.invalid/", True), "https://example.invalid/")

    def test_pixel_limits(self):
        self.assertEqual(sec.check_pixels(10, 10, 1), (10, 10))
        for args in ((1,1,0), (float("inf"),1,1), (100000,100000,1)):
            with self.assertRaises(ValueError):
                sec.check_pixels(*args)

    def test_protect_original(self):
        src = self.root / "source.tif"
        src.write_bytes(TIFF)
        with self.assertRaises(ValueError):
            sec.protect_input(src, src)
        hard = self.root / "hardlink.tif"
        hard.hardlink_to(src)
        with self.assertRaises(ValueError):
            sec.protect_input(src, hard)
        sec.protect_input(src, self.root / "output.tif")
