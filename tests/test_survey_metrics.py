"""Numerical acceptance cases with known synthetic geometry; no real survey data."""
import csv
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

from test_las_and_viewer import las_bytes
from SpeleoMapGenerator.smg_las_header import read_xyz
from SpeleoMapGenerator.smg_metric_geometry import project_on_polyline, point_and_dir_at
from SpeleoMapGenerator.smg_metrics import chainages, profile_metrics, numeric, shot_totals
from SpeleoMapGenerator.smg_profile_data import profile_samples, value_at, profile_lines, write_profile_csv
from SpeleoMapGenerator.smg_export_cave import build_shots, write_svx, write_compass_dat


class GeometryTests(unittest.TestCase):
    def test_exact_endpoint_and_zero_duplicate(self):
        for length, step, expected in ((4.3, 2, [0, 2, 4, 4.3]), (4, 2, [0, 2, 4]), (0.1, 2, [0, 0.1])):
            self.assertEqual(chainages(length, step), expected)
        for args in ((0, 1), (10, 0), (math.inf, 2), (10, -1), (10, 1e-10)):
            with self.assertRaises(ValueError):
                chainages(*args)

    def test_corner_and_duplicate_vertex(self):
        V = [(0, 0), (0, 0), (3, 0), (3, 4)]
        s, o, length = project_on_polyline(V, [1, 3.2, 3], [0, 2, 4])
        self.assertAlmostEqual(length, 7.)
        np.testing.assert_allclose(s, [1, 5, 7])
        np.testing.assert_allclose(o, [0, -.2, 0])
        np.testing.assert_allclose(point_and_dir_at(V, 7)[0], [3, 4])
        np.testing.assert_allclose(point_and_dir_at(V, 5)[0], [3, 2])
        with self.assertRaises(ValueError):
            point_and_dir_at(V, 7.1)
        with self.assertRaises(ValueError):
            project_on_polyline([(1, 1), (1, 1)], [1], [1])

    def test_beyond_endpoint_not_in_profile_band(self):
        s, o, _ = project_on_polyline([(0, 0), (4, 0)], [-3., 7., 2.], [0., 0., .1])
        np.testing.assert_allclose(s, [0, 4, 2])
        np.testing.assert_allclose(np.abs(o), [3, 3, .1])


class ProfileTests(unittest.TestCase):
    def synthetic(self, gap=False):
        length = 4.3
        points = []
        for s in chainages(length, .5):
            if gap and s == 2.:
                continue
            floor = 10. - .8 * s
            for y in (-.2, -.1, 0., .1, .2):
                for h in (0., 2.):
                    points.append((round(s*1000), round(y*1000), round((floor+h)*1000)))
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "synthetic.las"
            p.write_bytes(las_bytes(points=points, scale=(.001, .001, .001), origin=(0., 0., 0.)))
            x, y, z = read_xyz(p)
        s, o, L = project_on_polyline([(0, 0), (length, 0)], x, y)
        return profile_samples(s, o, z, L, step=.5, half_width=.3, thickness=.3), L

    def test_inclined_las_exact_known_results(self):
        samples, L = self.synthetic()
        self.assertEqual(samples[-1]["chainage"], 4.3)
        self.assertAlmostEqual(samples[-1]["z_floor"], 6.56)
        self.assertAlmostEqual(samples[-1]["height"], 2.)
        m = profile_metrics(samples, L, 10.)
        self.assertAlmostEqual(m["plan_length_m"], 4.3)
        self.assertAlmostEqual(m["floor_3d_estimate_m"], math.hypot(4.3, 3.44))
        self.assertAlmostEqual(m["depth_observed_m"], 3.44)
        self.assertAlmostEqual(m["floor_relief_m"], 3.44)
        self.assertEqual(m["rise_observed_m"], 0.)
        self.assertTrue(m["complete"])
        self.assertAlmostEqual(value_at(samples, 4.15, "z_floor"), 6.68)
        self.assertEqual(len(profile_lines(samples, "z_floor")), 1)

    def test_lacuna_does_not_invent_coordinates(self):
        samples, L = self.synthetic(gap=True)
        for s in (1.75, 2., 2.25, -0.1, 4.31):
            self.assertIsNone(value_at(samples, s, "z_floor"))
        self.assertAlmostEqual(value_at(samples, 3., "z_floor"), 7.6)
        m = profile_metrics(samples, L, 10.)
        self.assertFalse(m["complete"])
        self.assertIsNone(m["floor_3d_estimate_m"])
        self.assertAlmostEqual(m["covered_plan_m"], 3.3)
        self.assertAlmostEqual(m["floor_3d_observed_m"], math.hypot(3.3, 2.64))
        self.assertEqual(len(profile_lines(samples, "z_floor")), 2)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "profile.csv"
            write_profile_csv(p, samples)
            with p.open() as f:
                rows = list(csv.DictReader(f, delimiter=";"))
            self.assertEqual(next(r for r in rows if r["chainage"] == "2")["z_floor"], "")
            self.assertEqual(rows[-1]["chainage"], "4,3")

    def test_missing_entrance_and_missing_all(self):
        samples, L = self.synthetic()
        m = profile_metrics(samples, L, None)
        self.assertIsNone(m["depth_observed_m"])
        self.assertIsNone(m["rise_observed_m"])
        self.assertAlmostEqual(m["floor_relief_m"], 3.44)
        m = profile_metrics([{"chainage": 0., "z_floor": None}, {"chainage": 4.3, "z_floor": None}], L, 10.)
        self.assertIsNone(m["floor_3d_observed_m"])
        self.assertIsNone(m["floor_relief_m"])
        self.assertIsNone(m["depth_observed_m"])
        self.assertEqual(m["coverage_fraction"], 0.)

    def test_ascending_descending_relative_to_mid_entrance(self):
        m = profile_metrics([{"chainage": 0., "z_floor": 12.},
                             {"chainage": 4., "z_floor": 9.},
                             {"chainage": 8., "z_floor": 15.}], 8., 10.)
        self.assertEqual(m["depth_observed_m"], 1.)
        self.assertEqual(m["rise_observed_m"], 5.)
        self.assertEqual(m["floor_relief_m"], 6.)
        self.assertAlmostEqual(m["floor_3d_estimate_m"], 5 + math.hypot(4, 6))

    def test_bad_chainage_and_finite_values(self):
        for s in ([], [{"chainage": 0}], [{"chainage": 1}, {"chainage": 4.}], [{"chainage":0}, {"chainage":4}, {"chainage":4}]):
            with self.assertRaises(ValueError):
                profile_metrics(s, 4, 10)
        for v in ("-", "", None, float("nan"), float("inf")):
            self.assertIsNone(numeric(v))


class ShotTests(unittest.TestCase):
    def stations(self):
        return [dict(id="S0", e=100., n=200., z=10.), dict(id="S1", e=103., n=204., z=5.)]

    def test_grid_chord_and_inclination(self):
        s = build_shots(self.stations())[0]
        self.assertEqual(s["dh"], 5.)
        self.assertAlmostEqual(s["tape"], math.sqrt(50))
        self.assertEqual(s["dz"], -5.)
        self.assertEqual(s["clino"], -45.)
        self.assertAlmostEqual(s["az"], math.degrees(math.atan2(3, 4)))
        self.assertEqual(shot_totals([s])["chord_3d_m"], s["tape"])

    def test_unknown_shot_and_exports_refuse_without_overwrite(self):
        stations = self.stations()
        stations[1]["z"] = None
        s = build_shots(stations)[0]
        self.assertIsNone(s["tape"])
        self.assertIsNone(s["clino"])
        self.assertIsNone(shot_totals([s])["chord_3d_m"])
        self.assertEqual(shot_totals([s])["plan_chord_m"], 5.)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "previous.svx"
            p.write_text("previous")
            with self.assertRaises(ValueError):
                write_svx(p, "Synthetic", stations, "S0", {})
            self.assertEqual(p.read_text(), "previous")
            q = Path(tmp) / "previous.dat"
            with self.assertRaises(ValueError):
                write_compass_dat(q, "Synthetic", stations, {})
            self.assertFalse(q.exists())

    def test_valid_exports_match_grid_chord(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.svx"
            q = Path(tmp) / "test.dat"
            write_svx(p, "Synthetic", self.stations(), "S0", {})
            write_compass_dat(q, "Synthetic", self.stations(), {})
            line = next(r for r in p.read_text().splitlines() if r.startswith("S0"))
            self.assertEqual(line.split()[:2], ["S0", "S1"])
            self.assertAlmostEqual(float(line.split()[2]), math.sqrt(50), places=3)
            line = next(r for r in q.read_text().splitlines() if r.startswith("S0 "))
            self.assertAlmostEqual(float(line.split()[2]) * .3048, math.sqrt(50), delta=.002)
            self.assertEqual(float(line.split()[4]), -45.)

    def test_vertical_chord_no_azimuth(self):
        stations = self.stations()
        stations[1]["e"], stations[1]["n"] = stations[0]["e"], stations[0]["n"]
        s = build_shots(stations)[0]
        self.assertIsNone(s["az"])
        self.assertEqual(s["tape"], 5.)
        self.assertEqual(s["clino"], -90.)


if __name__ == "__main__":
    unittest.main()
