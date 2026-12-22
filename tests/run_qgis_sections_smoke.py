"""End-to-end section isolation, opt-out and manual override on synthetic LAS."""
import csv
import os
from pathlib import Path
import sys
import tempfile
import numpy as np
from qgis.core import (QgsApplication, QgsProject, QgsVectorLayer, QgsFeature,
                       QgsGeometry, QgsPointXY, QgsCoordinateReferenceSystem)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_las_and_viewer import las_bytes
from SpeleoMapGenerator.speleomap_engine import generate

def run(root):
    crs=QgsCoordinateReferenceSystem("EPSG:32633")
    axis=QgsVectorLayer("LineString?crs=EPSG:32633","known axis","memory")
    f=QgsFeature()
    f.setGeometry(QgsGeometry.fromPolylineXY([QgsPointXY(500000,4800000),QgsPointXY(500006,4800000)]))
    axis.dataProvider().addFeatures([f]);axis.updateExtents()
    p=[]
    for x in np.linspace(0,6,61):
        for c in (0,4):
            for a in np.linspace(0,2*np.pi,100,endpoint=False):
                p.append((round(x*1000),round((c+np.cos(a))*1000),round((10+np.sin(a))*1000)))
    las=root/"test.las"
    las.write_bytes(las_bytes(points=p, scale=(.001,.001,.001),origin=(500000.,4800000.,0.)))
    base=dict(las_path=str(las),crs=crs,crs_confirmed=True,cave_name="Synthetic sections",
              station_step=2,section_step=2,section_thickness=.18,profile_halfwidth=.4,
              axis_layer=axis,terrain=dict(enable=False,allow_online=False),viewer3d=False)
    def generate_test(name, **options):
        dest=root/name
        result=generate(dict(base,out_dir=str(dest),**options))
        with open(result["section_file"],newline="",encoding="utf-8") as fh:
            audit=list(csv.DictReader(fh,delimiter=";"))
        assert len(audit)==result["sections"]
        for r in audit:
            assert int(r["raw_points"])==int(r["used_points"])+int(r["excluded_points"])
        QgsProject.instance().clear()
        return result,audit
    filtered,a=generate_test("filtered")
    full,b=generate_test("full",filter_sections=False)
    manual,c=generate_test("manual",section_lines=[dict(lab="M",pts=[(500002,4799998),(500002,4800006)])])
    assert len(a)==2 and all(r["status"]=="filtered_review" for r in a)
    assert all(int(r["excluded_points"])>0 for r in a)
    assert all(r["status"]=="all_points" and r["excluded_points"]=="0" for r in b)
    assert [r["raw_points"] for r in a]==[r["used_points"] for r in b]
    assert len(c)==1 and c[0]["status"]=="manual" and c[0]["excluded_points"]=="0"
    assert filtered["metrics"]==full["metrics"]==manual["metrics"]
    assert bool(filtered["warnings"]) and not full["warnings"] and not manual["warnings"]
    print("PASS automatic isolation, opt-out, manual full slice, audit totals and invariant metrics",flush=True)

if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="smg_sections_") as tmp:
        os.environ["QGIS_CUSTOM_CONFIG_PATH"]=str(Path(tmp)/"profile")
        app=QgsApplication([],False,os.environ["QGIS_CUSTOM_CONFIG_PATH"]);app.initQgis()
        run(Path(tmp))
