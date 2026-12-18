# -*- coding: utf-8 -*-
"""SpeleoMap Generator - INPUT: lettura file LAS."""
import os
import math
import struct
import datetime
import unicodedata

import numpy as np

from qgis.core import (
    Qgis, QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, QgsPointXY, QgsRectangle, QgsField,
    QgsCoordinateReferenceSystem, QgsCoordinateTransformContext, QgsVectorFileWriter,
    QgsMarkerSymbol, QgsLineSymbol, QgsFillSymbol, QgsSingleSymbolRenderer,
    QgsPalLayerSettings, QgsTextFormat, QgsTextBufferSettings, QgsVectorLayerSimpleLabeling,
    QgsPrintLayout, QgsLayoutItemPage, QgsLayoutItemMap, QgsLayoutItemMapGrid, QgsLayoutItemLabel,
    QgsLayoutItemShape, QgsLayoutItemScaleBar, QgsLayoutItemPicture, QgsLayoutPoint, QgsLayoutSize,
    QgsUnitTypes, QgsLayoutExporter, QgsMapSettings, QgsDxfExport, QgsMessageLog, QgsLayerTreeLayer
)
from qgis.PyQt.QtCore import QVariant, QFile, QIODevice
from qgis.PyQt.QtGui import QColor, QFont


def read_las(path):
    """Read uncompressed LAS coordinates after shared header validation."""
    from .smg_las_header import read_xyz
    return read_xyz(path)


def read_las_epsg(path):
    """Codice EPSG scritto nel LAS (GeoKeyDirectory 34735 o WKT 2112). None se assente."""
    import re
    try:
        with open(path, "rb") as fh:
            h = fh.read(375)
            if h[:4] != b"LASF":
                return None
            hs = struct.unpack("<H", h[94:96])[0]
            nv = struct.unpack("<I", h[100:104])[0]
            fh.seek(hs)
            for _ in range(nv):
                r = fh.read(54)
                rid = struct.unpack("<H", r[18:20])[0]
                ln = struct.unpack("<H", r[20:22])[0]
                data = fh.read(ln)
                if rid == 34735 and ln >= 8:
                    vals = struct.unpack("<%dH" % (ln // 2), data[: (ln // 2) * 2])
                    nkeys = vals[3]
                    keys = {}
                    for k in range(nkeys):
                        kid, loc, cnt, val = vals[4 + 4 * k: 8 + 4 * k]
                        if loc == 0:
                            keys[kid] = val
                    for kid in (3072, 2048):
                        if kid in keys and 1024 < keys[kid] < 32767:
                            return int(keys[kid])
                if rid == 2112:
                    ids = re.findall(r'AUTHORITY\["EPSG","(\d+)"\]', data.decode("latin-1", "ignore"))
                    if ids:
                        return int(ids[-1])
    except Exception:
        return None
    return None
