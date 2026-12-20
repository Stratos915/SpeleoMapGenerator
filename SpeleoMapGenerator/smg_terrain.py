# -*- coding: utf-8 -*-
"""SpeleoMap Generator - CONTESTO TERRENO: basemap, DEM (Copernicus GLO-30), ombreggiatura, curve di livello."""
from .smg_i18n import tr
from .smg_diagnostics import warn
import math
import os
import tempfile
from .smg_terrain_security import (require_online, https_url, lidar_sources, is_tiff, check_pixels, protect_input)

from osgeo import gdal, ogr, osr
from qgis.core import (QgsRasterLayer, QgsVectorLayer, QgsCoordinateReferenceSystem, QgsCoordinateTransform,
                       QgsProject, QgsRectangle, QgsLineSymbol, QgsSingleSymbolRenderer, QgsPalLayerSettings,
                       QgsTextFormat, QgsTextBufferSettings, QgsVectorLayerSimpleLabeling, QgsRuleBasedRenderer, Qgis)
from qgis.PyQt.QtGui import QColor, QFont

BASEMAPS = {
    "osm": ("OpenStreetMap", "type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0", "wms",
            "(c) OpenStreetMap contributors"),
    "esri": ("Esri World Imagery", "type=xyz&url=https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}&zmax=19&zmin=0",
             "wms", "Immagini (c) Esri, Maxar, Earthstar Geographics"),
}


def basemap_layer(kind, *, allow_online=False):
    if kind not in BASEMAPS:
        return None, ""
    require_online(allow_online)
    title, uri, prov, credit = BASEMAPS[kind]
    lyr = QgsRasterLayer(uri, title, prov)
    return (lyr if lyr.isValid() else None), credit


def _cop_tile(lat, lon):
    ns = "N" if lat >= 0 else "S"
    ew = "E" if lon >= 0 else "W"
    name = "Copernicus_DSM_COG_10_%s%02d_00_%s%03d_00_DEM" % (ns, abs(lat), ew, abs(lon))
    return "/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/%s/%s.tif" % (name, name)


def copernicus_dem(extent, crs, out_tif, res=5.0, *, allow_online=False):
    """Scarica e ritaglia il DEM Copernicus GLO-30 sull'estensione (nel CRS del rilievo), ricampionato a 'res' m."""
    require_online(allow_online)
    check_pixels(extent.width(), extent.height(), res)
    tr = QgsCoordinateTransform(crs, QgsCoordinateReferenceSystem("EPSG:4326"), QgsProject.instance())
    ll = tr.transformBoundingBox(extent)
    lat0, lat1, lon0, lon1 = map(math.floor, (ll.yMinimum(),ll.yMaximum(),ll.xMinimum(),ll.xMaximum()))
    if (lat1-lat0+1)*(lon1-lon0+1) > 16:
        raise ValueError(tr("Troppe tessere DEM: ridurre l'area."))
    tiles = [_cop_tile(la, lo) for la in range(lat0, lat1+1) for lo in range(lon0, lon1+1)]
    options = {"GDAL_DISABLE_READDIR_ON_OPEN":"EMPTY_DIR", "GDAL_HTTP_UNSAFESSL":"NO",
               "GDAL_HTTP_TIMEOUT":"60", "GDAL_HTTP_CONNECTTIMEOUT":"15"}
    old = {key:gdal.GetConfigOption(key) for key in options}
    try:
        for key,value in options.items():
            gdal.SetConfigOption(key,value)
        ds = gdal.Warp(out_tif, tiles, dstSRS=crs.authid(), outputBounds=(extent.xMinimum(), extent.yMinimum(), extent.xMaximum(), extent.yMaximum()),
                   xRes=res, yRes=res, resampleAlg="cubicspline", format="GTiff", creationOptions=["COMPRESS=DEFLATE"])
    finally:
        for key,value in old.items():
            gdal.SetConfigOption(key,value)
    if ds is None:
        raise RuntimeError(tr("Download del DEM Copernicus non riuscito (controlla la connessione)."))
    band = ds.GetRasterBand(1)
    mn, mx = band.ComputeRasterMinMax(False)
    ds = None
    return out_tif, (mn, mx)


def hillshade(dem_tif, out_tif):
    ds = gdal.DEMProcessing(out_tif, dem_tif, "hillshade", azimuth=315, altitude=45, zFactor=1.0, computeEdges=True,
                            creationOptions=["COMPRESS=DEFLATE"])
    ds = None
    return out_tif


def contour_interval(relief):
    for iv in (1, 2, 5, 10, 20, 25, 50, 100):
        if relief / iv <= 20:
            return iv
    return 100


def contours(dem_tif, out_gpkg, interval):
    src = gdal.Open(dem_tif)
    drv = ogr.GetDriverByName("GPKG")
    if os.path.exists(out_gpkg):
        drv.DeleteDataSource(out_gpkg)
    dst = drv.CreateDataSource(out_gpkg)
    srs = osr.SpatialReference()
    srs.ImportFromWkt(src.GetProjection())
    lyr = dst.CreateLayer("curve_livello", srs, ogr.wkbLineString)
    lyr.CreateField(ogr.FieldDefn("id", ogr.OFTInteger))
    lyr.CreateField(ogr.FieldDefn("quota", ogr.OFTReal))
    gdal.ContourGenerate(src.GetRasterBand(1), float(interval), 0.0, [], 0, 0.0, lyr, 0, 1)
    dst = None
    src = None
    return out_gpkg


def style_contours(vl, interval, on_image=False):
    from qgis.core import QgsSymbolLayer, QgsProperty
    major = interval * 5
    sym = QgsLineSymbol.createSimple({"line_color": "255,205,120" if on_image else "140,95,50", "line_width": "0.15"})
    sym.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertyStrokeWidth,
                                              QgsProperty.fromExpression("if(\"quota\" %% %s = 0, 0.35, 0.15)" % major))
    vl.setRenderer(QgsSingleSymbolRenderer(sym))
    pal = QgsPalLayerSettings()
    pal.enabled = True
    pal.fieldName = "format_number(\"quota\", 0)"
    pal.isExpression = True
    try:
        pal.placement = Qgis.LabelPlacement.Line
    except Exception:
        pal.placement = QgsPalLayerSettings.Line
    fmt = QgsTextFormat()
    fmt.setFont(QFont("Arial"))
    fmt.setSize(6)
    fmt.setColor(QColor(120, 80, 40))
    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(0.6)
    buf.setColor(QColor("white"))
    fmt.setBuffer(buf)
    pal.setFormat(fmt)
    try:
        from qgis.core import QgsPropertyCollection, QgsPalLayerSettings as P
        pal.dataDefinedProperties().setProperty(P.Show, __import__("qgis.core", fromlist=["QgsProperty"]).QgsProperty.fromExpression("\"quota\" %% %s = 0" % major))
    except Exception as error:
        warn('Curve di livello: filtro delle etichette non applicato.', error)
    vl.setLabeling(QgsVectorLayerSimpleLabeling(pal))
    vl.setLabelsEnabled(True)



# ---------------------------------------------------------------- Italia
ITALY_LL = (35.3, 47.2, 6.5, 18.7)   # lat min, lat max, lon min, lon max (indicativo)


def in_italy(lat, lon):
    return ITALY_LL[0] <= lat <= ITALY_LL[1] and ITALY_LL[2] <= lon <= ITALY_LL[3]


def _get_https(url, allow_online, max_bytes):
    """Use QGIS network settings and forbid HTTPS-to-HTTP redirects."""
    from qgis.core import QgsBlockingNetworkRequest
    from qgis.PyQt.QtNetwork import QNetworkRequest
    from qgis.PyQt.QtCore import QUrl
    req = QNetworkRequest(QUrl(https_url(url, allow_online)))
    req.setAttribute(QNetworkRequest.RedirectPolicyAttribute, QNetworkRequest.NoLessSafeRedirectPolicy)
    r = QgsBlockingNetworkRequest()
    if r.get(req) != 0:
        raise RuntimeError(tr("Servizio cartografico HTTPS non raggiungibile."))
    data = r.reply().content()
    # QGIS buffers the reply internally; this is a post-receipt parsing limit.
    if len(data) > max_bytes:
        raise ValueError(tr("Risposta cartografica oltre il limite previsto."))
    return bytes(data)


def _download(url, fn, *, allow_online=False):
    from .smg_terrain_security import TIFF_MAGIC
    data = _get_https(url, allow_online, 128 * 1024**2)
    if data[:4] not in TIFF_MAGIC:
        raise RuntimeError(tr("Il server non ha restituito un TIFF valido."))
    with open(fn, "wb") as fh:
        fh.write(data)
    return fn


def _open_tiff(path):
    if not is_tiff(path):
        raise ValueError(tr("Il DEM deve essere un GeoTIFF locale regolare, non VRT o link."))
    ds = gdal.OpenEx(str(path), gdal.OF_RASTER | gdal.OF_READONLY,
                     allowed_drivers=["GTiff"], open_options=["GEOREF_SOURCES=INTERNAL"])
    if ds is None or ds.RasterCount != 1 or not ds.GetProjection() or ds.GetGeoTransform(can_return_null=True) is None:
        raise ValueError(tr("Serve un GeoTIFF DEM a banda singola con georeferenziazione interna."))
    return ds


def tinitaly_dem(extent, crs, out_tif, res=5.0, *, allow_online=False):
    """DEM TINITALY 1.1 (INGV, 10 m, CC BY 4.0) via WCS, riproiettato e ricampionato sul rilievo."""
    require_online(allow_online)
    check_pixels(extent.width(), extent.height(), res)
    tr = QgsCoordinateTransform(crs, QgsCoordinateReferenceSystem("EPSG:32632"), QgsProject.instance())
    bb = tr.transformBoundingBox(extent)
    bb.grow(30)
    x0, y0, x1, y1 = [int(math.floor(bb.xMinimum())), int(math.floor(bb.yMinimum())), int(math.ceil(bb.xMaximum())), int(math.ceil(bb.yMaximum()))]
    url = ("https://tinitaly.pi.ingv.it/TINItaly_1_1/wcs?service=WCS&version=1.0.0&request=GetCoverage"
           "&coverage=TINItaly_1_1:tinitaly_dem&crs=EPSG:32632&bbox=%d,%d,%d,%d&width=%d&height=%d&format=GeoTIFF"
           % (x0, y0, x1, y1, max(1, (x1 - x0) // 10), max(1, (y1 - y0) // 10)))
    tmp = out_tif.replace(".tif", "_tinitaly_orig.tif")
    check_pixels(bb.width(), bb.height(), 10.0)
    _download(url, tmp, allow_online=allow_online)
    src = _open_tiff(tmp)
    mn, mx = src.GetRasterBand(1).ComputeRasterMinMax(False)
    if mx <= 0:
        raise RuntimeError(tr("TINITALY non copre quest'area (fuori dall'Italia)"))
    ds = gdal.Warp(out_tif, src, dstSRS=crs.authid(), outputBounds=(extent.xMinimum(), extent.yMinimum(), extent.xMaximum(), extent.yMaximum()),
                   xRes=res, yRes=res, resampleAlg="cubicspline", format="GTiff", creationOptions=["COMPRESS=DEFLATE"])
    if ds is None:
        raise RuntimeError(tr("Ritaglio del DEM TINITALY non riuscito."))
    b = ds.GetRasterBand(1)
    mn, mx = b.ComputeRasterMinMax(False)
    ds = None
    return out_tif, (mn, mx)


def file_dem(path, extent, crs, out_tif, res=None):
    """DEM da un file GeoTIFF dell'utente (es. LiDAR regionale 1-2 m), ritagliato e riproiettato."""
    protect_input(path, out_tif)
    src = _open_tiff(path)
    if res is None:
        gt = src.GetGeoTransform()
        _srs = osr.SpatialReference(wkt=src.GetProjection()) if src.GetProjection() else None
        if _srs is not None and _srs.IsGeographic():
            res = 5.0                                  # DEM in gradi (es. 1"): ricampionato a 5 m
        else:
            res = max(1.0, abs(gt[1])) if abs(gt[1]) > 0.5 else 1.0
    check_pixels(extent.width(), extent.height(), res)
    ds = gdal.Warp(out_tif, src, dstSRS=crs.authid(), outputBounds=(extent.xMinimum(), extent.yMinimum(), extent.xMaximum(), extent.yMaximum()),
                   xRes=res, yRes=res, resampleAlg="bilinear", format="GTiff", creationOptions=["COMPRESS=DEFLATE"])
    if ds is None:
        raise RuntimeError(tr("ritaglio del DEM non riuscito"))
    b = ds.GetRasterBand(1)
    mn, mx = b.ComputeRasterMinMax(False)
    ds = None
    return out_tif, (mn, mx)


LOCAL_DEM_DIR = os.path.join(os.path.expanduser("~"), "SpeleoMap", "DEM")


def local_dem(extent, crs, folder=None, *, diagnostics=None):
    """Cerca nella cartella dei DEM locali (~/SpeleoMap/DEM, anche nelle sottocartelle) un raster che copra tutta
    l'estensione; se ce ne sono piu' d'uno sceglie quello a risoluzione piu' fine. Restituisce il percorso o None."""
    folder = folder or LOCAL_DEM_DIR
    if not os.path.isdir(folder) or os.path.islink(folder):
        return None
    best = None
    for dp, _, files in os.walk(folder):
        for fn in files:
            if os.path.splitext(fn)[1].lower() not in (".tif", ".tiff"):
                continue
            p = os.path.join(dp, fn)
            try:
                ds = _open_tiff(p)
                if ds is None or not ds.GetProjection():
                    continue
                gt = ds.GetGeoTransform()
                x0, y1 = gt[0], gt[3]
                x1, y0 = x0 + gt[1] * ds.RasterXSize, y1 + gt[5] * ds.RasterYSize
                rcrs = QgsCoordinateReferenceSystem()
                rcrs.createFromWkt(ds.GetProjection())
                bb = QgsCoordinateTransform(crs, rcrs, QgsProject.instance()).transformBoundingBox(extent)
                if bb.xMinimum() >= min(x0, x1) and bb.xMaximum() <= max(x0, x1) and \
                        bb.yMinimum() >= min(y0, y1) and bb.yMaximum() <= max(y0, y1):
                    res = abs(gt[1]) * (111000.0 if rcrs.isGeographic() else 1.0)
                    if best is None or res < best[0]:
                        best = (res, p)
                ds = None
            except Exception as error:
                warn(
                    'DEM locale ignorato: lettura o georeferenziazione non '
                    'valida.',
                    error, diagnostics=diagnostics)
                continue
    return best[1] if best else None


DEM_CREDITS = {
    "locale": "DEM locale (cartella SpeleoMap/DEM)",
    "copernicus": "DEM Copernicus GLO-30 (DSM 30 m) (c) DLR/Airbus/ESA",
    "tinitaly": "DEM TINITALY 1.1 (10 m) INGV, CC BY 4.0 - Tarquini et al. 2023",
    "file": "DEM da file fornito dal rilevatore",
    "lidar": "DTM LiDAR 1 m MASE - Piano Straordinario di Telerilevamento, CC BY 4.0 (TINITALY dove manca)",
}

# ------------------------------------------------------------------ LiDAR nazionale (MASE, Piano Straordinario di Telerilevamento)
LIDAR_PORTAL = "https://sim.mase.gov.it/portalediaccesso/mappe/#/viewer/new"
_LIDAR_WFS = "https://wms.pcn.minambiente.it/ogc?map=/ms_ogc/wfs/QU_Lidar.map&SERVICE=WFS&VERSION=1.0.0&REQUEST=GetFeature"


def lidar_index(extent, crs, *, allow_online=False):
    """Tavole LiDAR (1 m e 2 m) che coprono l'estensione, dal quadro d'unione pubblico del MASE.
    Restituisce [dict(tavola, res, regione, data, rilievo, bbox=(lon0, lat0, lon1, lat1))]."""
    import re
    require_online(allow_online)
    ll = QgsCoordinateTransform(crs, QgsCoordinateReferenceSystem("EPSG:4326"), QgsProject.instance()).transformBoundingBox(extent)
    out = []
    for lay in ("EL.QUADRO.UNIONE.LIDAR.0101", "EL.QUADRO.UNIONE.LIDAR.0202"):
        u = _LIDAR_WFS + "&TYPENAME=%s&BBOX=%.6f,%.6f,%.6f,%.6f&MAXFEATURES=200" % (lay, ll.xMinimum(), ll.yMinimum(), ll.xMaximum(), ll.yMaximum())
        txt = _get_https(u, allow_online, 8 * 1024**2).decode("latin-1", "ignore")
        for m in re.finditer(r"<gml:featureMember>(.*?)</gml:featureMember>", txt, re.S):
            f = m.group(1)

            def val(tag):
                v = re.search(r"<ms:%s>([^<]*)</ms:%s>" % (tag, tag), f)
                return v.group(1).strip() if v else ""
            box = re.search(r"<gml:coordinates>([\d.\-]+),([\d.\-]+) ([\d.\-]+),([\d.\-]+)</gml:coordinates>", f)
            d = val("data")
            out.append(dict(tavola=val("tavola"), res=float(val("risoluzion") or 0) or (1.0 if lay.endswith("0101") else 2.0),
                            regione=val("regione"), rilievo=val("rilievo"),
                            data=("20%s-%s-%s" % (d[0:2], d[2:4], d[4:6])) if len(d) == 6 else d,
                            bbox=tuple(float(v) for v in box.groups()) if box else None))
        if out:
            break          # se c'e' il passo da 1 m non servono le tavole da 2 m
    return out


def lidar_report(tiles, path, name=""):
    """File di testo con le tavole LiDAR da scaricare e le istruzioni."""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("DTM LiDAR del Ministero dell'Ambiente (MASE) per %s\n\n" % (name or "il rilievo"))
        if not tiles:
            fh.write("Nessuna tavola LiDAR copre quest'area: si usa TINITALY 10 m.\n")
            return path
        fh.write("Tavole che coprono l'area (passo %.0f m):\n" % tiles[0]["res"])
        for t in tiles:
            fh.write("  %s  - %s, rilievo del %s\n" % (t["tavola"], t["regione"], t["data"]))
        fh.write("\nCome scaricarle (gratis, licenza CC BY 4.0):\n"
                 "  1. apri %s\n"
                 "  2. 'Seleziona area' > 'Aggiungi livello' > catalogo LIDAR > griglia 1x1\n"
                 "  3. disegna un poligono attorno alla grotta (doppio clic per chiudere)\n"
                 "  4. 'Aggiungi dati al carrello' > nel carrello scegli DTM > 'Scarica tutto'\n"
                 "  5. nel plugin, scheda Terreno: DEM = LiDAR 1 m e indica lo ZIP (o la cartella) scaricato.\n" % LIDAR_PORTAL)
    return path


def lidar_dem(src, extent, crs, out_tif, res=1.0, fill=None):
    """Warp local single-band GeoTIFFs; ZIP extraction and scratch files are
    private and always removed. No VRT from user archives is opened."""
    import numpy as np
    check_pixels(extent.width(), extent.height(), res)
    b = (extent.xMinimum(), extent.yMinimum(), extent.xMaximum(), extent.yMaximum())
    protect_input(src, out_tif)
    if fill:
        protect_input(fill, out_tif)
    with lidar_sources(src) as paths, tempfile.TemporaryDirectory(prefix="smg_dem_") as work:
        for path in paths:
            protect_input(path, out_tif)
        sources = [_open_tiff(p) for p in paths]
        tmp = os.path.join(work, "lidar.tif")
        ds = gdal.Warp(tmp, sources, dstSRS=crs.authid(), outputBounds=b, xRes=res, yRes=res,
                       resampleAlg="bilinear", dstNodata=-9999, format="GTiff",
                       creationOptions=["COMPRESS=DEFLATE"])
        if ds is None:
            raise RuntimeError(tr("Ritaglio del LiDAR non riuscito."))
        arr = ds.GetRasterBand(1).ReadAsArray()
        ds = None
        sources.clear()
        cover = float((np.isfinite(arr) & (arr > -9000)).mean()) if arr.size else 0.0
        if cover < 0.02:
            raise RuntimeError(tr("Le tavole LiDAR non coprono l'area del rilievo."))
        if fill and cover < 0.999:
            fill_ds, lidar_ds = _open_tiff(fill), _open_tiff(tmp)
            ds = gdal.Warp(out_tif, [fill_ds, lidar_ds], dstSRS=crs.authid(), outputBounds=b,
                           xRes=res, yRes=res, srcNodata=-9999, dstNodata=-9999,
                           format="GTiff", creationOptions=["COMPRESS=DEFLATE"])
            fill_ds = lidar_ds = None
        else:
            ds = gdal.Translate(out_tif, tmp, format="GTiff", creationOptions=["COMPRESS=DEFLATE"])
        if ds is None:
            raise RuntimeError(tr("Esportazione DTM LiDAR non riuscita."))
        band = ds.GetRasterBand(1)
        band.SetNoDataValue(-9999)
        mn, mx = band.ComputeRasterMinMax(False)
        band = None
        ds = None
        return out_tif, (mn, mx), cover


def catasto_it_layer(*, allow_online=False):
    """Particelle catastali (Agenzia delle Entrate, WMS INSPIRE) - visibili a scala grande."""
    require_online(allow_online)
    uri = ("contextualWMSLegend=0&crs=EPSG:4258&dpiMode=7&format=image/png&layers=CP.CadastralParcel&styles="
           "&url=https://wms.cartografia.agenziaentrate.gov.it/inspire/wms/ows01.php")
    lyr = QgsRasterLayer(uri, "particelle catastali (AdE)", "wms")
    if not lyr.isValid():
        return None
    try:
        lyr.renderer().setOpacity(0.45)
    except Exception as error:
        warn('Catasto: opacità non applicata.', error)
    return lyr


def catasto_it_raster(extent, crs, out_tif, max_px=4500, *, allow_online=False):
    """Particelle catastali (Agenzia delle Entrate) scaricate a pezzi (max 2048 px, limite del server) e unite
    in un GeoTIFF RGBA: fondo trasparente e bordi delle particelle in giallo, leggibili sull'ortofoto.
    Cosi' l'esportazione del PDF non dipende piu' dai tempi del server."""
    import numpy as np
    require_online(allow_online)
    c = QgsCoordinateTransform(crs, QgsCoordinateReferenceSystem("EPSG:4326"), QgsProject.instance()).transform(extent.center())
    zone = min(34, max(32, int((c.x() + 180) // 6) + 1))
    wcrs = QgsCoordinateReferenceSystem("EPSG:258%d" % zone)
    bb = QgsCoordinateTransform(crs, wcrs, QgsProject.instance()).transformBoundingBox(extent)
    w, h = bb.width(), bb.height()
    res = max(0.20, max(w, h) / float(max_px))
    W, H = check_pixels(w, h, res)
    img = np.zeros((4, H, W), dtype=np.uint8)
    T = 2000
    url0 = ("https://wms.cartografia.agenziaentrate.gov.it/inspire/wms/ows01.php?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap"
            "&LAYERS=CP.CadastralParcel&STYLES=&CRS=EPSG:258%d&FORMAT=image/png&TRANSPARENT=TRUE" % zone)
    for r0 in range(0, H, T):
        for c0 in range(0, W, T):
            tw, th = min(T, W - c0), min(T, H - r0)
            x0 = bb.xMinimum() + c0 * res
            y1 = bb.yMaximum() - r0 * res
            u = url0 + "&BBOX=%.3f,%.3f,%.3f,%.3f&WIDTH=%d&HEIGHT=%d" % (x0, y1 - th * res, x0 + tw * res, y1, tw, th)
            data = _get_https(u, allow_online, 32 * 1024**2)
            if data[:8] != b"\x89PNG\r\n\x1a\n":
                raise RuntimeError(tr("Il server del catasto non ha restituito PNG."))
            vm = "/vsimem/smg_cat_%d_%d.png" % (r0, c0)
            gdal.FileFromMemBuffer(vm, data)
            try:
                ds = gdal.OpenEx(vm, gdal.OF_RASTER, allowed_drivers=["PNG"])
                if ds is None or ds.RasterXSize != tw or ds.RasterYSize != th or ds.RasterCount not in (1, 3, 4):
                    raise ValueError(tr("Dimensioni o bande PNG inattese dal catasto."))
                a = ds.ReadAsArray()
            finally:
                ds = None
                gdal.Unlink(vm)
            if a.ndim == 2:
                a = np.stack([a, a, a, np.full_like(a, 255)])
            elif a.shape[0] == 3:
                a = np.concatenate([a, np.full((1,) + a.shape[1:], 255, dtype=a.dtype)])
            img[:, r0:r0 + th, c0:c0 + tw] = a[:4, :th, :tw]
    rr, gg, bl, al = [img[i].astype(np.int32) for i in range(4)]
    line = (al > 0) & (rr + gg + bl < 300)
    red = (al > 0) & (rr > 170) & (gg < 120) & (bl < 120)
    # bordi ingrossati di 1 pixel per la stampa
    thick = line.copy()
    thick[1:, :] |= line[:-1, :]
    thick[:, 1:] |= line[:, :-1]
    out = np.zeros_like(img)
    out[0][thick], out[1][thick], out[2][thick], out[3][thick] = 255, 215, 0, 255
    out[0][red], out[3][red] = 230, 255
    drv = gdal.GetDriverByName("GTiff")
    ds = drv.Create(out_tif, W, H, 4, gdal.GDT_Byte, ["COMPRESS=DEFLATE", "PHOTOMETRIC=RGB", "ALPHA=YES"])
    ds.SetGeoTransform((bb.xMinimum(), res, 0, bb.yMaximum(), 0, -res))
    sr = osr.SpatialReference()
    sr.ImportFromEPSG(25800 + zone)
    ds.SetProjection(sr.ExportToWkt())
    for i in range(4):
        ds.GetRasterBand(i + 1).WriteArray(out[i])
    ds.GetRasterBand(4).SetColorInterpretation(gdal.GCI_AlphaBand)
    ds = None
    lyr = QgsRasterLayer(out_tif, "particelle catastali (AdE)")
    return lyr if lyr.isValid() else None


def catasto_legend_layer(crs):
    """Layer vuoto usato solo per la voce di legenda delle particelle (linea gialla)."""
    vl = QgsVectorLayer("LineString", "particelle catastali (legenda)", "memory")
    vl.setCrs(crs)
    vl.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"line_color": "255,215,0", "line_width": "0.35"})))
    return vl
