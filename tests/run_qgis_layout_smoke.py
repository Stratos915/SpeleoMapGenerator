"""Live QGIS, Poppler and GDAL synthetic end-to-end layout regression.

Run from repository root with the QGIS Python interpreter, e.g.
QT_QPA_PLATFORM=offscreen QGIS_PREFIX_PATH=/usr /usr/bin/python3 tests/run_qgis_layout_smoke.py
No real surveys, terrain network services or user QGIS profile are required.
"""
import csv
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import numpy as np
from qgis.core import (
    Qgis, QgsApplication, QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry,
    QgsPointXY, QgsCoordinateReferenceSystem, QgsPrintLayout, QgsLayoutItemMap,
    QgsLayoutItemScaleBar, QgsRectangle,
)
from osgeo import ogr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_las_and_viewer import las_bytes
from SpeleoMapGenerator.speleomap_engine import generate
from SpeleoMapGenerator.smg_layout import add_page, dxf_frame, drawing_crs
from SpeleoMapGenerator.smg_export_dxf import DxfR12


def dxfs_and_pdf(result, enabled, expected_pages, expected_shots, out):
    assert result["pages"] == expected_pages
    pdf = result["pdf"]
    info = subprocess.check_output(["pdfinfo", pdf], text=True)
    assert re.search(r"Pages:\s+" + str(expected_pages) + r"\b", info)
    assert "A3" in info or "1190" in info
    pages = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True).split("\f")
    for i in range(expected_pages):
        assert re.search(r"TAV\.\s*%d di %d" % (i + 1, expected_pages), pages[i])
        assert "Grado UIS dichiarato: n.d." in pages[i]
    table = "\n".join(pages[3:])
    assert len(re.findall(r"\bS\d+ - S\d+\b", table)) == expected_shots
    assert "S%d - S%d" % (expected_shots - 1, expected_shots) in table
    assert len(re.findall(r"\bTotale\b", table)) == 1
    with next(out.glob("*_poligonale.csv")).open() as f:
        assert len(list(csv.reader(f, delimiter=";"))) == expected_shots + 1
    project = QgsProject()
    assert project.read(result["qgz"])
    assert len(project.mapLayers()) == 26 and all(l.isValid() for l in project.mapLayers().values())
    for name in ("asse", "profilo_dati"):
        assert project.mapLayersByName(name)[0].crs().authid() == "EPSG:32633"
    for name in ("profilo_pavimento", "profilo_sezione", "sezioni_profilo", "sezioni_punti"):
        assert project.mapLayersByName(name)[0].crs() == drawing_crs()
    layout = project.layoutManager().layouts()[0]
    maps = sorted((i for i in layout.items() if isinstance(i, QgsLayoutItemMap)),
                  key=lambda m: m.page())
    assert len(maps) == 3
    for i, (mp, path) in enumerate(zip(maps, result["dxf"])):
        frame = dxf_frame(mp, "")
        assert frame["grid"] == (enabled and i < 2)
        assert abs(mp.extent().width() / mp.sizeWithUnits().width() * 1000 - 50) < 0.01
        ds = ogr.Open(path)
        assert ds is not None
        layer = ds.GetLayer()
        names = {feat.GetField("Layer") for feat in layer}
        prefix = ("SP_PLAN", "SP_LONG", "SP_SEC")[i]
        assert (prefix + "_GRID" in names) == (enabled and i < 2)
        assert prefix + "_FRAME" in names
        layer.SetAttributeFilter("Layer = '%s_FRAME'" % prefix)
        extent = layer.GetExtent()
        bounds = mp.extent()
        assert all(abs(a-b) < .00015 for a,b in zip(extent,
            (bounds.xMinimum(),bounds.xMaximum(),bounds.yMinimum(),bounds.yMaximum())))
        if i == 0:
            layer.SetAttributeFilter("Layer = 'SP_PLAN_AXIS'")
            feature = layer.GetNextFeature()
            assert feature and abs(feature.GetGeometryRef().Length() - 10.3) < 1e-4
        ds = None
    bars = [i for i in layout.items() if isinstance(i, QgsLayoutItemScaleBar)]
    assert len(bars) == 3 and all(b.numberOfSegments() == 4 for b in bars)
    project.clear()


def run(root, enabled, station_step, expected_pages, expected_shots):
    out = root / ("grid_on" if enabled else "grid_off")
    out.mkdir()
    las = root / "synthetic.las"
    length = 10.3
    points = [(round(x*1000), round(y*1000), round((10-.2*x+h)*1000))
              for x in np.linspace(0,length,207) for y in np.linspace(-1,1,41) for h in (0,2)]
    las.write_bytes(las_bytes(points=points, scale=(.001,.001,.001),
                              origin=(500000.,4800000.,0.)))
    crs = QgsCoordinateReferenceSystem("EPSG:32633")
    axis = QgsVectorLayer("LineString?crs=EPSG:32633", "known axis", "memory")
    f = QgsFeature()
    f.setGeometry(QgsGeometry.fromPolylineXY([QgsPointXY(500000,4800000),
                                             QgsPointXY(500000+length,4800000)]))
    axis.dataProvider().addFeatures([f])
    axis.updateExtents()
    result = generate(dict(las_path=str(las), crs=crs, crs_confirmed=True,
        cave_name="Galleria sintetica", location="Test sintetico", authors="Verifica tecnica",
        survey_date="2026-12-19", station_step=station_step, grid=enabled,
        section_step=2, section_thickness=.3, profile_halfwidth=.4,
        out_dir=str(out), axis_layer=axis, terrain=dict(enable=False), viewer3d=False))
    assert result["n_points"] == 16974
    assert abs(result["length"] - length) < 1e-6
    assert abs(result["metrics"]["floor_3d_estimate_m"] - math.hypot(length,2.06)) < .01
    assert abs(result["depth"] - 2.06) < .03
    dxfs_and_pdf(result, enabled, expected_pages, expected_shots, out)
    print("PASS grid=%s, pages=%d, shots=%d, 26 valid layers" %
          (enabled, expected_pages, expected_shots), flush=True)
    QgsProject.instance().clear()


def decimal_grid():
    project = QgsProject.instance()
    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    mp, scale = add_page(layout, 0, drawing_crs(), [], QgsRectangle(0,0,2,2),
                         20, "Test", "Test", "", "", grid_iv=.5)
    frame = dxf_frame(mp, "TEST")
    assert frame["decimals"] == 1 and frame["iv"] == .5
    w = DxfR12()
    w.grid_frame(frame["prefix"], frame["ext"], frame["iv"], scale, decimals=frame["decimals"])
    values = [e[e.index("1")+1] for e in w.ent if e[:2] == ["0","TEXT"]]
    assert "0.5" in values and "1.5" in values
    print("PASS decimal grid and DXF coordinate labels", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="smg_layout_smoke_") as tmp:
        # Keep test profile/settings separate from the user's default profile.
        os.environ["QGIS_CUSTOM_CONFIG_PATH"] = str(Path(tmp) / "profile")
        app = QgsApplication([], False, os.environ["QGIS_CUSTOM_CONFIG_PATH"])
        app.initQgis()
        run(Path(tmp), True, 2.0, 4, 6)
        run(Path(tmp), False, .25, 5, 42)
        decimal_grid()
        print("PASS all live layout smoke checks; QGIS", Qgis.version(), flush=True)
