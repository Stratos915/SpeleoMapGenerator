"""Synthetic tests for desktop report identity and coverage."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from scripts.check_desktop_evidence import CHECKS, PLATFORMS, evaluate


class DesktopEvidenceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.zip = self.root / "candidate.zip"
        with zipfile.ZipFile(self.zip, "w") as archive:
            archive.writestr("SpeleoMapGenerator/metadata.txt", "[general]\nversion=1.2.4\n")
        self.record = dict(mode="desktop QGIS", os="Linux", passed=True,
                           qgis="3.40.5-Bratislava",
                           zip_sha256=hashlib.sha256(self.zip.read_bytes()).hexdigest(),
                           checks=sorted(CHECKS | {"runtime version 1.2.4"}))

    def report(self, **changes):
        path = self.root / f"report-{len(list(self.root.glob('*.json')))}.json"
        path.write_text(json.dumps(dict(self.record, **changes)), encoding="utf-8")
        return path

    def test_all_platforms_at_required_series(self):
        paths = [self.report(os=os) for os in PLATFORMS]
        self.assertTrue(all(r["covered"] for r in evaluate(self.zip, paths, "3.40").values()))

    def test_newer_series_does_not_satisfy_minimum_target_test(self):
        matrix = evaluate(self.zip, [self.report(os="Windows", qgis="3.44.16-Solothurn")], "3.40")
        self.assertEqual(matrix["Windows"]["qgis"], ["3.44.16-Solothurn"])
        self.assertFalse(matrix["Windows"]["covered"])
        self.assertFalse(matrix["Darwin"]["covered"])

    def test_rejects_stale_or_incomplete_evidence(self):
        for changes in (dict(zip_sha256="0" * 64), dict(mode="headless QGIS"),
                        dict(passed=False), dict(passed=1), dict(checks=[]),
                        dict(checks=sorted(CHECKS | {"runtime version 1.2.5"}))):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                evaluate(self.zip, [self.report(**changes)], "3.40")
