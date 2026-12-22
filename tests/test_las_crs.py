"""Synthetic LAS metadata, preflight policy and optional live-QGIS integration."""
import struct
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_las_and_viewer import las_bytes
from SpeleoMapGenerator.smg_las_crs import read_projection
from SpeleoMapGenerator import smg_crs_guard as guard


def record(rid, data, extended=False, user=b"LASF_Projection"):
    h = bytearray(60 if extended else 54)
    h[2:2+len(user)] = user
    struct.pack_into("<H", h, 18, rid)
    struct.pack_into("<Q" if extended else "<H", h, 20, len(data))
    return bytes(h) + data


def keys(*values):
    return struct.pack("<%dH" % (4 + 4 * len(values)), 1, 1, 0, len(values),
                       *(x for k, v in values for x in (k, 0, 1, v)))


def with_records(vlrs=(), evlrs=()):
    minor = 4 if evlrs else 2
    raw = las_bytes(minor)
    hs = 375 if minor == 4 else 227
    h = bytearray(raw[:hs])
    b = b"".join(vlrs)
    struct.pack_into("<II", h, 96, hs + len(b), len(vlrs))
    rest = b + raw[hs:]
    if evlrs:
        struct.pack_into("<QI", h, 235, hs + len(rest), len(evlrs))
        rest += b"".join(evlrs)
    return bytes(h) + rest


class FakeQgis:
    CrsType = SimpleNamespace(Projected=1, Vertical=2, Compound=3, Geographic2d=4)
    DistanceUnit = SimpleNamespace(Meters=1, Degrees=2, Feet=3)


class FakeCrs:
    table = {
        "EPSG:32633": (1, 1), "EPSG:32634": (1, 1), "EPSG:4326": (4, 2),
        "EPSG:2227": (1, 3), "EPSG:5703": (2, 1), "EPSG:5773": (2, 1),
        "EPSG:6360": (2, 3)
    }

    def __init__(self, value=""):
        self.value = value

    @classmethod
    def fromWkt(cls, wkt):
        # Mock only the QGIS adapter contract, not actual WKT parsing.
        return cls({"projected": "EPSG:32633", "geographic": "EPSG:4326",
                    "compound": "compound", "compound_feet": "compound_feet"}.get(wkt, ""))

    def isValid(self):
        return self.value in self.table or self.value in ("compound", "compound_feet")

    def type(self):
        return 3 if self.value.startswith("compound") else self.table[self.value][0]

    def mapUnits(self):
        return self.table[self.value][1]

    def horizontalCrs(self):
        return FakeCrs("EPSG:32633")

    def verticalCrs(self):
        return FakeCrs("EPSG:6360" if self.value == "compound_feet" else "EPSG:5773")

    def authid(self):
        return self.value

    def description(self):
        return self.value

    def __eq__(self, other):
        return isinstance(other, FakeCrs) and other.value == self.value


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.n = 0

    def file(self, vlrs=(), evlrs=(), raw=None):
        self.n += 1
        path = Path(self.temp.name) / ("%d.las" % self.n)
        path.write_bytes(with_records(vlrs, evlrs) if raw is None else raw)
        return path

    def test_missing_is_distinct_from_invalid(self):
        self.assertEqual(read_projection(self.file()), ("", 0, 0, ()))

    def test_projected_takes_precedence_over_geographic_base(self):
        p = self.file([record(34735, keys((2048, 4326), (3072, 32633), (3076, 9001)))])
        self.assertEqual(read_projection(p).horizontal_epsg, 32633)

    def test_coordinate_wkt_evlr_preserved(self):
        # Nested EPSG references must not be interpreted by a regular expression.
        wkt = 'COMPOUNDCRS["test",PROJCRS["test",ID["EPSG",32633]],VERTCRS["test",ID["EPSG",5773]]]'
        ev = record(2112, wkt.encode() + b"\0", True)
        p = self.file(evlrs=[ev])
        self.assertEqual(read_projection(p).wkt, wkt)
        self.assertEqual(read_projection(p).evlrs, (ev,))

    def test_wrong_user_and_math_transform_not_crs(self):
        p = self.file([record(2112, b"wrong", user=b"other"), record(2111, b"transform")])
        self.assertEqual(read_projection(p).wkt, "")

    def test_metadata_beyond_64_kb(self):
        p = self.file([record(42, b"x" * 65000, user=b"other"),
                       record(42, b"x" * 3000, user=b"other"), record(2112, b"projected")])
        self.assertEqual(read_projection(p).wkt, "projected")

    def test_conflicting_wkt(self):
        p = self.file([record(2112, b"projected")], [record(2112, b"geographic", True)])
        with self.assertRaisesRegex(ValueError, "WKT differenti"):
            read_projection(p)

    def test_malformed_vlr_length(self):
        raw = bytearray(with_records([record(2112, b"wkt")]))
        struct.pack_into("<H", raw, 227+20, 1000)
        with self.assertRaisesRegex(ValueError, "fuori dai limiti"):
            read_projection(self.file(raw=raw))

    def test_malformed_evlr_offset(self):
        raw = bytearray(with_records(evlrs=[record(2112, b"wkt", True)]))
        struct.pack_into("<Q", raw, 235, 375)
        with self.assertRaisesRegex(ValueError, "EVLR LAS non valido"):
            read_projection(self.file(raw=raw))

    def test_malformed_geokey(self):
        p = self.file([record(34735, struct.pack("<4H", 1, 1, 0, 2))])
        with self.assertRaisesRegex(ValueError, "GeoKeyDirectory"):
            read_projection(p)

    def test_geokeys_duplicate_conflict(self):
        p = self.file([record(34735, keys((3072, 32633))), record(34735, keys((3072, 32634)))])
        with self.assertRaisesRegex(ValueError, "conflitto"):
            read_projection(p)

    def test_nonmetric_or_custom_crs(self):
        for k in (keys((3072, 32767), (2048, 4326)), keys((3076, 9002)), keys((4099, 9003)), keys((1024, 2))):
            with self.subTest(k=k), self.assertRaises(ValueError):
                read_projection(self.file([record(34735, k)]))

    def test_guard_policy(self):
        with patch.object(guard, "_api", return_value=(FakeQgis, FakeCrs)):
            crs = FakeCrs("EPSG:32633")
            no_meta = self.file()
            compatible = self.file([record(34735, keys((3072, 32633)))])
            self.assertEqual(len(guard.validate_inputs([no_meta, compatible], crs, True)), 2)
            with self.assertRaisesRegex(ValueError, "Conferma"):
                guard.validate_inputs([compatible], crs, False)
            for p in (self.file([record(34735, keys((3072, 32634)))]),
                      self.file([record(2112, b"geographic")]),
                      self.file([record(2112, b"compound_feet")]),
                      self.file([record(2112, b"invalid")]),
                      self.file([record(2112, b"projected"), record(34735, keys((3072, 32634)))])):
                with self.subTest(p=p), self.assertRaises(ValueError):
                    guard.validate_inputs([p], crs, True)
            for nonmetric in ("EPSG:4326", "EPSG:2227", ""):
                with self.subTest(nonmetric=nonmetric), self.assertRaises(ValueError):
                    guard.validate_inputs([compatible], FakeCrs(nonmetric), True)

    def test_multi_las_writer_retains_projection_evlr(self):
        # The writer itself uses NumPy and struct; stub only QGIS imports.
        core = SimpleNamespace(QgsProject=None, QgsPointXY=None, QgsGeometry=None)
        spec = importlib.util.spec_from_file_location(
            "SpeleoMapGenerator._writer_test",
            Path(__file__).resolve().parents[1] / "SpeleoMapGenerator" / "smg_insieme.py")
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"qgis.core": core}):
            spec.loader.exec_module(module)
        for evlrs in ([], [record(2112, b"projected", True)]):
            src = self.file(evlrs=evlrs)
            dest = Path(self.temp.name) / ("output_%d.las" % len(evlrs))
            raw = module.las_read(src)
            self.assertEqual(module.las_write(dest, [(raw, raw["xyz"], 1)]), 2)
            self.assertEqual(read_projection(dest), read_projection(src))

    def test_vertical_mismatch_across_files_rejected(self):
        with patch.object(guard, "_api", return_value=(FakeQgis, FakeCrs)):
            a = self.file([record(2112, b"compound")])
            b = self.file([record(34735, keys((3072, 32633), (4096, 5703)))])
            self.assertEqual(guard.validate_inputs([a], FakeCrs("EPSG:32633"), True), [])
            with self.assertRaisesRegex(ValueError, "CRS verticali diversi"):
                guard.validate_inputs([a, b], FakeCrs("EPSG:32633"), True)


try:
    from qgis.core import QgsApplication, QgsCoordinateReferenceSystem
except ImportError:
    QgsApplication = None


@unittest.skipIf(QgsApplication is None, "QGIS runtime not installed")
class QgisIntegration(unittest.TestCase):
    def test_real_wkt_and_epsg(self):
        app = QgsApplication.instance() or QgsApplication([], False)
        app.initQgis()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "wkt.las"
            crs = QgsCoordinateReferenceSystem("EPSG:32633")
            p.write_bytes(with_records([record(2112, crs.toWkt().encode())]))
            self.assertEqual(guard.declared_crs(p)[0], crs)
            guard.validate_inputs([p], crs, True)
            with self.assertRaises(ValueError):
                guard.validate_inputs([p], QgsCoordinateReferenceSystem("EPSG:32634"), True)


if __name__ == "__main__":
    unittest.main()
