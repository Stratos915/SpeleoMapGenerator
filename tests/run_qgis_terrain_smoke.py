"""Real QGIS/GDAL terrain test, network providers mocked only as tripwires."""
import math
import os
from pathlib import Path
import tempfile
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
from osgeo import gdal, osr
from qgis.core import (QgsApplication, QgsProject, QgsCoordinateReferenceSystem,
                       QgsRectangle, QgsVectorLayer, QgsFeature, QgsGeometry, QgsPointXY)
from test_las_and_viewer import las_bytes
from SpeleoMapGenerator import smg_terrain as T
from SpeleoMapGenerator.speleomap_engine import generate


def raster(path, z, width=500):
    ds = gdal.GetDriverByName("GTiff").Create(str(path), width, width, 1, gdal.GDT_Float32)
    ds.SetGeoTransform((499750, 1, 0, 4800250, 0, -1))
    crs = osr.SpatialReference()
    crs.ImportFromEPSG(32633)
    ds.SetProjection(crs.ExportToWkt())
    ds.GetRasterBand(1).Fill(z)
    ds = None


def run(root):
    crs = QgsCoordinateReferenceSystem("EPSG:32633")
    raster(root / "DTM.tif", 20)
    raster(root / "DSM.tif", 99)
    archive = root / "terrain.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        z.write(root / "DTM.tif", "nested/DTM.tif")
        z.write(root / "DSM.tif", "nested/DSM.tif")
        z.writestr("nested/ignore.vrt", "<VRTDataset/>")
    bounds = QgsRectangle(499990, 4799990, 500020, 4800010)
    _, (mn,mx), cover = T.lidar_dem(str(archive), bounds, crs, str(root / "crop.tif"))
    assert (mn,mx,cover) == (20.0,20.0,1.0), (mn,mx,cover)
    _, (mn,mx) = T.file_dem(str(root / "DTM.tif"),bounds,crs,str(root / "local.tif"))
    assert (mn,mx)==(20,20)
    print("PASS actual GDAL archive terrain and local TIFF; DTM preferred to DSM",flush=True)
    for fn,args in ((T.copernicus_dem,(None,None,None)),(T.tinitaly_dem,(None,None,None)),
                    (T.lidar_index,(None,None)),(T.catasto_it_raster,(None,None,None)),
                    (T.basemap_layer,("esri",)),(T.catasto_it_layer,())):
        try:fn(*args)
        except PermissionError:pass
        else:raise AssertionError(fn.__name__+" did not enforce explicit permission")
    print("PASS all six network entry points denied without permission",flush=True)
    length=10.3
    points=[(round(x*1000),round(y*1000),round((10-.2*x+h)*1000))
            for x in np.linspace(0,length,207) for y in np.linspace(-1,1,41) for h in (0,2)]
    las=root/"synthetic.las"
    las.write_bytes(las_bytes(points=points,scale=(.001,.001,.001),origin=(500000.,4800000.,0.)))
    axis=QgsVectorLayer("LineString?crs=EPSG:32633","known axis","memory")
    f=QgsFeature();f.setGeometry(QgsGeometry.fromPolylineXY([QgsPointXY(500000,4800000),QgsPointXY(500000+length,4800000)]))
    axis.dataProvider().addFeatures([f]);axis.updateExtents()
    original_basemap=T.basemap_layer
    with patch.object(T,"copernicus_dem",side_effect=AssertionError("network")), \
         patch.object(T,"tinitaly_dem",side_effect=AssertionError("network")) as tin, \
         patch.object(T,"lidar_index",side_effect=AssertionError("network")) as idx, \
         patch.object(T,"catasto_it_raster",side_effect=AssertionError("network")) as cat, \
         patch.object(T,"basemap_layer",wraps=original_basemap) as bm, \
         patch.object(T,"LOCAL_DEM_DIR",str(root/"no_local_dem")):
        for name,dem,lp in (("offline_lidar","lidar",str(archive)),("offline_auto","auto","")):
            out=root/name;out.mkdir()
            r=generate(dict(las_path=str(las),crs=crs,crs_confirmed=True,cave_name=name,
                            station_step=2,section_step=2,section_thickness=.3,profile_halfwidth=.4,
                            out_dir=str(out),axis_layer=axis,viewer3d=False,
                            terrain=dict(enable=True,dem=dem,lidar_path=lp,basemap="esri",
                                         catasto=True,buffer=30,profile_line=True,align=False)))
            assert r["pages"]==5,r
            assert Path(r["pdf"]).is_file() and Path(r["qgz"]).is_file()
            if dem=="lidar":
                assert (out/(name+"_dem.tif")).exists()
                ds=gdal.Open(str(out/(name+"_dem.tif")))
                assert ds is not None and ds.GetRasterBand(1).ComputeRasterMinMax(False)==(20.,20.)
                ds=None
            else:
                assert not (out/(name+"_dem.tif")).exists()
            project=QgsProject();assert project.read(r["qgz"])
            assert all(l.providerType()!="wms" for l in project.mapLayers().values())
            project.clear();QgsProject.instance().clear()
            print("PASS five-page PDF and QGZ in "+name,flush=True)
        for m in (tin,idx,cat,T.copernicus_dem):m.assert_not_called()
        assert all(c.args[0]=="" and c.kwargs.get("allow_online") is False for c in bm.call_args_list)
    print("PASS network providers never called by offline generation",flush=True)


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="smg_terrain_test_") as tmp:
        app=QgsApplication([],False,str(Path(tmp)/"profile"));app.initQgis()
        run(Path(tmp))
