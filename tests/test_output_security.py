"""Non-destructive outputs and bounded LAS processing, synthetic fixtures."""
import os
from pathlib import Path
import tempfile
import struct
import unittest

import numpy as np
from SpeleoMapGenerator.smg_output_security import prepare_run_directory, copy_local_asset
from SpeleoMapGenerator.smg_las_header import (read_las_header, read_raw_las, sample_plan_xyz,
    read_xyz, check_raw_budget, MAX_PLAN_POINTS, MAX_RAW_HEADER_BYTES, MAX_VIEWER_POINTS)
from SpeleoMapGenerator.smg_export_3d import read_las_sample
from SpeleoMapGenerator.smg_insieme import las_write
from test_las_and_viewer import las_bytes


class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_existing_outputs_preserved(self):
        out = self.root / "output"
        self.assertEqual(Path(prepare_run_directory(out)), out)
        old = out / "map.pdf"
        old.write_bytes(b"old")
        a = Path(prepare_run_directory(out))
        b = Path(prepare_run_directory(out))
        self.assertEqual(a.parent, out)
        self.assertNotEqual(a, b)
        self.assertEqual(old.read_bytes(), b"old")

    def test_symlink_or_file_rejected(self):
        p = self.root / "file"
        p.write_text("keep")
        l = self.root / "link"
        l.symlink_to(self.root / "absent")
        for path in (p, l):
            with self.assertRaises(ValueError):
                prepare_run_directory(path)

    def test_copy_same_name_preserves_both(self):
        a, b = self.root / "a", self.root / "b"
        a.mkdir(); b.mkdir()
        (a / "dem.tif").write_bytes(b"a")
        (b / "dem.tif").write_bytes(b"b")
        copied = {}
        x = copy_local_asset(a / "dem.tif", self.root, copied)
        y = copy_local_asset(b / "dem.tif", self.root, copied)
        self.assertEqual(x, copy_local_asset(a / "dem.tif", self.root, copied))
        self.assertNotEqual(x, y)
        self.assertEqual(Path(x).read_bytes(), b"a")
        self.assertEqual(Path(y).read_bytes(), b"b")

    def test_sample_before_decode(self):
        p = self.root / "input.las"
        p.write_bytes(las_bytes(points=tuple((i, 2*i, 3*i) for i in range(10))))
        xyz, n = sample_plan_xyz(p, 3)
        self.assertEqual(n, 10)
        np.testing.assert_array_equal(np.column_stack(xyz), np.column_stack(read_xyz(p))[::4])
        for bad in (0, MAX_PLAN_POINTS+1):
            with self.assertRaises(ValueError):
                sample_plan_xyz(p, bad)
        with self.assertRaises(ValueError):
            read_las_sample(p, MAX_VIEWER_POINTS+1)

    def test_budget_and_file_type(self):
        p = self.root / "input.las"
        p.write_bytes(las_bytes())
        h = read_las_header(p)
        with self.assertRaises(ValueError):
            check_raw_budget([h._replace(point_count=100000000)])
        with self.assertRaises(ValueError):
            check_raw_budget([h._replace(point_offset=MAX_RAW_HEADER_BYTES+1)])
        h = h._replace(point_count=8_000_000)
        with self.assertRaises(ValueError):
            check_raw_budget([h,h])
        with self.assertRaises(ValueError):
            read_las_header(self.root)

    def test_output_las_return_counts_and_exclusive_write(self):
        for minor, fmt, rl in ((2,0,20),(4,7,36)):
            p = self.root / f"source{fmt}.las"
            b = bytearray(las_bytes(minor,fmt,rl))
            off = struct.unpack_from("<I",b,96)[0]
            b[off+14] = 9 if fmt < 6 else 17
            b[off+rl+14] = 18 if fmt < 6 else 34
            p.write_bytes(b)
            raw = read_raw_las(p)
            dst = self.root / f"out{fmt}.las"
            self.assertEqual(las_write(dst, [(raw,raw["xyz"],1)]), 2)
            result=dst.read_bytes()
            np.testing.assert_allclose(read_raw_las(dst)["xyz"],raw["xyz"],atol=0.00005)
            if minor == 4:
                self.assertEqual(struct.unpack_from("<2Q",result,255),(1,1))
                self.assertEqual(struct.unpack_from("<I",result,107)[0],0)
            else:
                self.assertEqual(struct.unpack_from("<2I",result,111),(1,1))
            with self.assertRaises(FileExistsError):
                las_write(dst, [(raw,raw["xyz"],1)])
            self.assertEqual(dst.read_bytes(),result)

    def test_writer_refuses_incompatible_data(self):
        p = self.root / "input.las"
        p.write_bytes(las_bytes())
        raw = read_raw_las(p)
        dst = self.root / "output.las"
        for xyz,sid in ((np.array([[0,0,0],[1e6,0,0]]),0),(raw["xyz"],65536),
                        (np.full((2,3),float("nan")),0)):
            with self.assertRaises(ValueError):
                las_write(dst, [(raw,xyz,sid)])
        for fmt,rl,minor in ((4,57,3),(0,21,2)):
            p.write_bytes(las_bytes(minor,fmt,rl))
            raw = read_raw_las(p)
            with self.assertRaises(ValueError):
                las_write(dst, [(raw,raw["xyz"],1)])
        self.assertFalse(dst.exists())
