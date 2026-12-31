"""Regression tests for the source-level runtime dependency audit."""
from pathlib import Path
from contextlib import redirect_stdout
import io
import tempfile
import unittest

from scripts.audit_runtime_dependencies import audit, main


ROOT = Path(__file__).resolve().parents[1]


class RuntimeDependencyAuditTests(unittest.TestCase):
    def test_current_tree_is_fully_classified(self):
        report = audit(ROOT)
        self.assertEqual(report["errors"], [])
        self.assertEqual(set(report["external_python"]), {"numpy", "scipy"})
        self.assertEqual(set(report["provided_by_qgis"]), {"qgis", "osgeo"})
        self.assertEqual(report["unknown_roots"], [])
        self.assertGreater(report["external_python"]["numpy"]["eager_imports"], 0)
        # 1.2.5 section isolation imports three SciPy modules eagerly.
        scipy = report["external_python"]["scipy"]
        self.assertEqual(scipy["eager_imports"], 3)
        self.assertEqual({s["file"] for s in scipy["sites"]
                          if s["loading"] == "eager"}, {"smg_section_selection.py"})
        self.assertGreater(report["external_python"]["scipy"]["lazy_imports"], 0)

    def test_vendored_assets_have_notice(self):
        report = audit(ROOT)
        self.assertTrue(report["vendored_assets"])
        for status in report["vendored_assets"].values():
            self.assertTrue(status["present"])
            self.assertTrue(status["license_present"])

    def test_unknown_dependency_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "SpeleoMapGenerator"
            package.mkdir()
            (package / "module.py").write_text("import mystery_dependency\n")
            (package / "metadata.txt").write_text(
                "[general]\nabout=Requires NumPy and SciPy\n", encoding="utf-8")
            report = audit(root)
            self.assertEqual(report["unknown_roots"], ["mystery_dependency"])
            self.assertTrue(any("Unclassified" in error for error in report["errors"]))

    def test_report_write_is_non_destructive(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "audit.json"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--root", str(ROOT), "--output", str(output)]), 0)
            original = output.read_bytes()
            with self.assertRaises(FileExistsError):
                with redirect_stdout(io.StringIO()):
                    main(["--root", str(ROOT), "--output", str(output)])
            self.assertEqual(output.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
