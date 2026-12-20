"""Regression cases for intentionally failed operations; no private data."""
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from qgis.core import QgsMapLayerType, QgsMessageLog, Qgis
from SpeleoMapGenerator import smg_diagnostics as D, smg_i18n as I
from SpeleoMapGenerator import smg_insieme as C, smg_insieme_dialog as UI
from SpeleoMapGenerator import smg_qgz as Q, smg_terrain as T


class FailureDiagnosticsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        I.set_language("en")
        self.addCleanup(I.set_language, "it")
        self.log = patch.object(QgsMessageLog, "logMessage").start()
        self.addCleanup(patch.stopall)

    def test_all_warning_messages_translated(self):
        for path in Path(D.__file__).parent.glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "warn" and node.args:
                    if isinstance(node.args[0], ast.Constant):
                        self.assertIn(node.args[0].value, I.ENGLISH, path.name)

    def test_localized_warning_and_no_private_exception_details(self):
        diagnostics = []
        source = "DEM locale ignorato: lettura o georeferenziazione non valida."
        for _ in range(2):
            D.warn(source, OSError("/private/cave.las 45.1,12.2"), diagnostics=diagnostics)
        self.assertEqual(len(diagnostics), 1)
        self.assertIn("Local DEM skipped", diagnostics[0])
        self.assertNotIn("/private", repr(self.log.call_args_list))
        self.assertEqual(self.log.call_args.args[2], Qgis.Warning)
        I.set_language("it")
        self.assertIn("DEM locale ignorato", D.warn(source))

    def test_parameters_success_and_existing_file_not_overwritten(self):
        target = self.root / "params.json"
        warnings = []
        self.assertTrue(D.write_parameters(target, {"name": "synthetic"}, warnings))
        self.assertEqual(json.loads(target.read_text()), {"name": "synthetic"})
        self.assertFalse(D.write_parameters(target, {"name": "replacement"}, warnings))
        self.assertEqual(json.loads(target.read_text()), {"name": "synthetic"})
        self.assertIn("Parameter file not saved", warnings[0])

    def test_parameters_failed_write_cleans_own_partial(self):
        target = self.root / "params.json"
        warnings = []
        original_open = Path.open

        class BrokenWriter:
            def __enter__(self):
                self.stream = original_open(target, "x", encoding="utf-8")
                return self

            def write(self, payload):
                self.stream.write(payload[:4])
                raise OSError("private path")

            def __exit__(self, *args):
                self.stream.close()

        with patch.object(Path, "open", return_value=BrokenWriter()):
            self.assertFalse(D.write_parameters(target, {"name": "synthetic"}, warnings))
        self.assertFalse(target.exists())
        self.assertIn("Parameter file not saved", warnings[0])

    def test_cleanup_success_and_missing_file(self):
        path = self.root / "temporary.las"
        path.write_bytes(b"synthetic")
        for _ in range(2):
            result = {"las": str(path)}
            warnings = []
            C._finish_temporary_las(path, result, warnings)
            self.assertNotIn("las", result)
            self.assertFalse(path.exists())
            self.assertEqual(warnings, [])

    def test_cleanup_failure_retains_file_and_warns(self):
        path = self.root / "temporary.las"
        path.write_bytes(b"synthetic")
        result = {"las": str(path)}
        warnings = []
        with patch.object(C.os, "remove", side_effect=PermissionError("private path")):
            C._finish_temporary_las(path, result, warnings)
        self.assertEqual(result["las"], str(path))
        self.assertEqual(path.read_bytes(), b"synthetic")
        self.assertIn("Temporary LAS could not be removed", warnings[0])

    def test_bad_part_warned_and_other_parts_kept(self):
        dialog = Mock()
        dialog.tp.rowCount.return_value = 1
        part = dict(title="valid", las="example.las", entrances=[])
        with patch.object(C, "find_part_groups", return_value=["broken", "valid"]), \
             patch.object(C, "part_info", side_effect=[ValueError("private"), part]):
            UI.InsiemeDialog._fill_parts(dialog)
        self.assertEqual(dialog._set_row.call_count, 1)
        self.assertEqual(dialog._set_row.call_args.args[1]["title"], "valid")
        self.assertIn("Survey parts not loaded: 1", dialog.msg.setText.call_args.args[0])

    def test_invalid_dem_warned_without_leaking_path(self):
        (self.root / "private.tif").write_bytes(b"not a tiff")
        warnings = []
        self.assertIsNone(T.local_dem(None, None, str(self.root), diagnostics=warnings))
        self.assertIn("Local DEM skipped", warnings[0])
        self.assertNotIn("private.tif", repr(self.log.call_args_list))

    def test_layer_id_failure_blocks_invalid_qgz(self):
        layer = Mock()
        layer.type.return_value = QgsMapLayerType.VectorLayer
        layer.providerType.return_value = "ogr"
        layer.source.return_value = "not-a-file"
        layer.id.return_value = "original"
        layer.clone.return_value.isValid.return_value = True
        layer.clone.return_value.setId.side_effect = RuntimeError("private")
        with self.assertRaisesRegex(RuntimeError, "cannot preserve the layer link"):
            Q._copy_layer(layer, str(self.root), "base", "unused.gpkg", set(), Mock(), {})
        layer.clone.return_value.setId.side_effect = None
        layer.clone.return_value.id.return_value = "different"
        with self.assertRaisesRegex(RuntimeError, "cannot preserve the layer link"):
            Q._copy_layer(layer, str(self.root), "base", "unused.gpkg", set(), Mock(), {})
        layer.clone.return_value.id.return_value = "original"
        self.assertIs(Q._copy_layer(layer, str(self.root), "base", "unused.gpkg", set(), Mock(), {}), layer.clone.return_value)
