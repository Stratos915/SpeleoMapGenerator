"""Headless regression tests using generated LAS records; no real survey data."""
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from SpeleoMapGenerator.smg_las_header import read_las_header, read_raw_las, read_xyz
from SpeleoMapGenerator import smg_export_3d as viewer


def las_bytes(minor=2, fmt=0, record_length=20, points=((123, -456, 789), (200, 300, -100)),
              scale=(0.01, 0.02, 0.05), origin=(1000.0, 2000.0, 50.0)):
    hs = (227, 227, 227, 235, 375)[minor]
    h = bytearray(hs)
    h[:4] = b"LASF"
    h[24:26] = bytes((1, minor))
    struct.pack_into("<HII", h, 94, hs, hs, 0)
    h[104] = fmt
    struct.pack_into("<HI", h, 105, record_length, len(points) if fmt < 6 else 0)
    struct.pack_into("<3d", h, 131, *scale)
    struct.pack_into("<3d", h, 155, *origin)
    if minor == 4:
        struct.pack_into("<Q", h, 247, len(points))
    recs = bytearray()
    for i, point in enumerate(points):
        r = bytearray(record_length)
        struct.pack_into("<3i", r, 0, *point)
        if fmt == 7:
            struct.pack_into("<3H", r, 30, 256 * (10 + i), 256 * 20, 256 * 30)
        recs.extend(r)
    return bytes(h + recs)


class LasTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "synthetic.las"
        self.addCleanup(self.temp.cleanup)

    def save(self, data):
        self.path.write_bytes(data)
        return self.path

    def reject_all_readers(self, data, pattern):
        p = self.save(data)
        for reader in (read_xyz, read_raw_las, viewer.read_las_sample):
            with self.subTest(reader=reader.__name__):
                with self.assertRaisesRegex(RuntimeError, pattern):
                    reader(p)

    def test_xyz_known_coordinates_and_raw_records(self):
        p = self.save(las_bytes())
        expected = np.array([[1001.23, 1990.88, 89.45], [1002.0, 2006.0, 45.0]])
        np.testing.assert_allclose(np.column_stack(read_xyz(p)), expected)
        raw = read_raw_las(p)
        np.testing.assert_allclose(raw["xyz"], expected)
        self.assertEqual(raw["rec"].shape, (2, 20))
        self.assertEqual(len(raw["header"]), 227)

    def test_las14_extended_count_and_rgb(self):
        p = self.save(las_bytes(4, 7, 36))
        self.assertEqual(read_las_header(p).point_count, 2)
        xyz, rgb, count = viewer.read_las_sample(p)
        self.assertEqual(count, 2)
        self.assertEqual(xyz.shape, (2, 3))
        np.testing.assert_array_equal(rgb, [[10, 20, 30], [11, 20, 30]])

    def test_random_sample_reproducible(self):
        p = self.save(las_bytes(points=tuple((i, i * 2, i * 3) for i in range(10))))
        a, _, count = viewer.read_las_sample(p, max_points=3, seed=7)
        b, _, _ = viewer.read_las_sample(p, max_points=3, seed=7)
        self.assertEqual(count, 10)
        self.assertEqual(a.shape, (3, 3))
        np.testing.assert_array_equal(a, b)
        with self.assertRaises(ValueError):
            viewer.read_las_sample(p, max_points=0)

    def test_invalid_signature(self):
        self.reject_all_readers(b"NOTLAS", "non e' un LAS valido")

    def test_truncated_header(self):
        self.reject_all_readers(b"LASF" + bytes(12), "Intestazione LAS incompleta")

    def test_truncated_payload(self):
        self.reject_all_readers(las_bytes()[:-1], "Dati LAS troncati")

    def test_bad_offset(self):
        b = bytearray(las_bytes())
        struct.pack_into("<I", b, 96, 100)
        self.reject_all_readers(b, "offset dei punti LAS non valido")

    def test_bad_record_length(self):
        b = bytearray(las_bytes())
        struct.pack_into("<H", b, 105, 11)
        self.reject_all_readers(b, "Lunghezza record LAS insufficiente")

    def test_unsupported_format(self):
        b = bytearray(las_bytes())
        b[104] = 15
        self.reject_all_readers(b, "Formato dei punti LAS")

    def test_compressed_flag(self):
        for flag in (0x80, 0x40):
            b = bytearray(las_bytes())
            b[104] = flag
            self.reject_all_readers(b, "LAZ compresso")

    def test_empty(self):
        self.reject_all_readers(las_bytes(points=()), "non contiene punti")

    def test_scale_and_offset(self):
        for bad in (0.0, -0.01, math.nan, math.inf):
            self.reject_all_readers(las_bytes(scale=(bad, 0.02, 0.05)), "Fattori di scala")
        self.reject_all_readers(las_bytes(origin=(math.nan, 2000.0, 50.0)), "Offset")

    def test_unsupported_version(self):
        b = bytearray(las_bytes())
        b[25] = 5
        self.reject_all_readers(b, "Versione LAS")

    def test_huge_count_rejected_before_map(self):
        b = bytearray(las_bytes(4, 7, 36))
        struct.pack_into("<Q", b, 247, 10**12)
        with patch("SpeleoMapGenerator.smg_las_header.np.memmap") as memmap:
            self.reject_all_readers(b, "Dati LAS troncati")
            memmap.assert_not_called()


class ViewerTests(unittest.TestCase):
    def test_missing_local_library_fails_without_writing(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(viewer, "_vendor_dir", return_value=d):
                with self.assertRaisesRegex(RuntimeError, "Libreria 3D mancante"):
                    viewer._three_sources()
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_incomplete_library_fails(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "three.min.js").write_text("truncated")
            with patch.object(viewer, "_vendor_dir", return_value=d):
                with self.assertRaises(RuntimeError):
                    viewer._three_sources()

    def test_local_libraries_used(self):
        with tempfile.TemporaryDirectory() as d:
            sources = ["/*" + "t" * 1000 + "*/", "/*" + "o" * 1000 + "*/"]
            for fn, body in zip(viewer._VENDOR, sources):
                (Path(d) / fn).write_text(body, encoding="utf-8")
            with patch.object(viewer, "_vendor_dir", return_value=d):
                self.assertEqual(viewer._three_sources(), (sources, True))

    def test_script_context_escaped_and_placeholders_not_replaced_twice(self):
        title = "__LIBS__ </ScRiPt><script>unexpected()</script>&"
        data = {"name": title, "station": "__POS__"}
        html = viewer._render_viewer_html(title, ["/* bundled code */"], data, "Zg==", "")
        self.assertNotIn("<script>unexpected()</script>", html.lower())
        self.assertNotIn('src="https://', html)
        self.assertIn("__LIBS__ &lt;/ScRiPt&gt;", html)
        start = html.index("const META = ") + len("const META = ")
        end = html.index(";\nconst POS_B64", start)
        self.assertEqual(json.loads(html[start:end]), data)
        self.assertIn(r"\u003c/ScRiPt\u003e", html)

    def test_write_viewer_synthetic_data_offline(self):
        with tempfile.TemporaryDirectory() as d:
            p, out = Path(d) / "synthetic.las", Path(d) / "view.html"
            p.write_bytes(las_bytes())
            tour = [(0.0, 1001.23, 1990.88, 89.45), (2.0, 1002.0, 2006.0, 45.0)]
            with patch.object(viewer, "_three_sources", return_value=(["/* test library */"], True)):
                result = viewer.write_viewer(str(out), p, tour, [], [], "Synthetic", "LOCAL",
                                             max_points=10, tour=tour)
            self.assertEqual(result["points"], 2)
            self.assertTrue(result["offline"])
            self.assertIn("const META =", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
