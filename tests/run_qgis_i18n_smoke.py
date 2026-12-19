"""Actual QGIS offscreen comparison of a synthetic survey in both UI languages.

Run from repository root with QGIS Python, or copy this test and examples into
the directory containing the extracted candidate plugin. No remote services.
"""
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem,
                       QgsFeature, QgsGeometry, QgsPointXY, QgsProject, QgsVectorLayer)
from qgis.PyQt.QtWidgets import QApplication, QMainWindow, QTabWidget, QScrollArea
from osgeo import ogr
from qgis.PyQt.QtCore import QUrl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from examples.generate_synthetic_example import generate as generate_inputs
from SpeleoMapGenerator.speleomap_engine import generate
from SpeleoMapGenerator.smg_i18n import set_language
from SpeleoMapGenerator.speleomap_dialog import SpeleoMapDialog
from SpeleoMapGenerator.smg_insieme_dialog import InsiemeDialog
from SpeleoMapGenerator.smg_tracce_dialog import TracceDialog


class Iface:
    def __init__(self):
        self.win = QMainWindow()

    def mainWindow(self):
        return self.win


def run(root, lang, las, csv_axis):
    set_language(lang)
    project = QgsProject.instance()
    project.clear()
    crs = QgsCoordinateReferenceSystem("EPSG:32633")
    axis = QgsVectorLayer(QUrl.fromLocalFile(str(csv_axis)).toString() +
                          "?type=csv&detectTypes=yes&wktField=wkt&crs=EPSG:32633",
                          "synthetic_axis", "delimitedtext")
    assert axis.isValid() and axis.featureCount() == 1
    project.addMapLayer(axis)
    out = root / lang
    out.mkdir()
    messages = []
    result = generate(dict(las_path=str(las), crs=crs, crs_confirmed=True,
        cave_name="Synthetic test", location="Fictional", authors="Synthetic", survey_date="2026-12-19",
        group="Synthetic", instruments="Synthetic", oggetto="Synthetic",
        station_step=2, grid=True, section_step=2, section_thickness=.3,
        profile_halfwidth=.4, out_dir=str(out), axis_layer=axis,
        terrain=dict(enable=False), viewer3d=True), progress=messages.append)
    assert result["n_points"] == 16974 and abs(result["length"] - 10.3) < 1e-6
    assert result["pages"] == 4 and result["sections"] == 5
    assert result["viewer3d"] and (out / "Synthetic_test_3d.html").is_file()
    assert result["metric_file"] and result["qgz"]
    html = (out / "Synthetic_test_3d.html").read_text(encoding="utf-8")
    assert '<html lang="' + lang + '">' in html
    assert ("Done." if lang == "en" else "Fatto.") in messages
    assert ("Reading LAS..." if lang == "en" else "Lettura LAS...") in messages
    # Compare data rather than PDF creation timestamps and human-readable text.
    dxfs = {}
    for path in result["dxf"]:
        ds = ogr.Open(path)
        assert ds is not None
        layer = ds.GetLayer()
        dxfs[Path(path).name] = [(f.GetField("Layer"), f.GetGeometryRef().ExportToWkb().hex())
                              for f in layer if f.GetGeometryRef()]
    qgz = QgsProject()
    assert qgz.read(result["qgz"])
    layers = sorted((l.name(), l.crs().authid(), l.isValid()) for l in qgz.mapLayers().values())
    assert layers and all(x[2] for x in layers)
    qgz.clear()
    data = {"metrics": result["metrics"], "depth": result["depth"], "scales": result["scales"],
            "dxfs": dxfs, "layers": layers,
            "csvs": {p.name: p.read_bytes() for p in out.glob("*.csv")},
            "viewer": {k: re.search(r"const " + k + r" = (.*?);", html).group(1)
                       for k in ("META", "POS_B64", "COL_B64")}}
    print(f"PASS {lang}: {result['n_points']} points, {result['length']:.2f} m, "
          f"{result['depth']:.2f} m depth, {result['pages']} PDF sheets, "
          f"{len(layers)} valid project layers", flush=True)
    project.clear()
    return data


def screenshot_dialogs(root, lang, las, csv_axis):
    set_language(lang)
    iface = Iface()
    axis = QgsVectorLayer(QUrl.fromLocalFile(str(csv_axis)).toString() +
                         "?type=csv&detectTypes=yes&wktField=wkt&crs=EPSG:32633",
                         "synthetic_axis", "delimitedtext")
    QgsProject.instance().addMapLayer(axis)
    dlg = SpeleoMapDialog(iface)
    dlg.set_las(str(las)); dlg.name.setText("Synthetic test")
    dlg.out.setText("/tmp/SpeleoMap_demo")
    dlg.axis.setCurrentIndex(dlg.axis.findData(axis.id()))
    dlg.v3d.setChecked(False)
    dlg.resize(950, 620); dlg.show(); QApplication.processEvents()
    tabs = dlg.findChild(QTabWidget)
    expected = ["Survey", "Position and access", "Title block and group", "Parameters", "Terrain"] if lang == "en" else ["Rilievo", "Posizione e accesso", "Cartiglio e gruppo", "Parametri", "Terreno"]
    assert [tabs.tabText(i) for i in range(tabs.count())] == expected
    for i in range(tabs.count()):
        tabs.setCurrentIndex(i); QApplication.processEvents()
        if os.environ.get("SMG_SCREENSHOTS"):
            dlg.grab().save(str(Path(os.environ["SMG_SCREENSHOTS"]) / f"{lang}_survey_{i}.png"))
    assert not dlg.c_online.isChecked()
    dlg.close()
    for cls in (InsiemeDialog, TracceDialog):
        d = cls(iface); d.show(); QApplication.processEvents()
        assert not d.c_online.isChecked()
        if cls is InsiemeDialog:
            scroll = d.findChild(QScrollArea)
            assert scroll is not None and scroll.verticalScrollBar().maximum() > 0
            assert d.width() <= 1100
        if os.environ.get("SMG_SCREENSHOTS"):
            d.grab().save(str(Path(os.environ["SMG_SCREENSHOTS"]) / f"{lang}_{cls.__name__}.png"))
        d.close()
    QgsProject.instance().clear()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="smg_lang_") as tmp:
        root = Path(tmp)
        os.environ["QGIS_CUSTOM_CONFIG_PATH"] = str(root / "profile")
        app = QgsApplication([], False, str(root / "profile")); app.initQgis()
        las, csv_axis = generate_inputs(root / "inputs")
        it = run(root, "it", las, csv_axis)
        en = run(root, "en", las, csv_axis)
        for key in it:
            assert it[key] == en[key], f"Language changed {key}"
            print("PASS identical " + key, flush=True)
        for lang in ("it", "en"):
            screenshot_dialogs(root, lang, las, csv_axis)
        print("PASS tabs, consent defaults and dialog creation in both languages; QGIS", Qgis.version(), flush=True)
        QgsProject.instance().clear()
        # Avoid known PyQGIS offscreen shutdown issues with Qt objects.
        os._exit(0)
