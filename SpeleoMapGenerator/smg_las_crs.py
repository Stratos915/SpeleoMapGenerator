# -*- coding: utf-8 -*-
"""LAS projection metadata reader. No QGIS dependency; never guess an EPSG."""
from .smg_i18n import tr

import os
import struct
from typing import NamedTuple

from .smg_las_header import read_las_header


class Projection(NamedTuple):
    wkt: str
    horizontal_epsg: int
    vertical_epsg: int
    evlrs: tuple


def _records(f, offset, count, end, extended=False):
    """Read only LASF_Projection payloads, with strict record bounds."""
    header_size = 60 if extended else 54
    if count > (end - offset) // header_size:
        raise ValueError(tr("Conteggio VLR/EVLR LAS non valido."))
    projection_bytes = 0
    for _ in range(count):
        f.seek(offset)
        h = f.read(header_size)
        if len(h) != header_size or offset + header_size > end:
            raise ValueError(tr("Intestazione VLR/EVLR troncata."))
        length = struct.unpack_from("<Q" if extended else "<H", h, 20)[0]
        offset += header_size
        if length > end - offset:
            raise ValueError(tr("Payload VLR/EVLR fuori dai limiti del LAS."))
        if h[2:18].rstrip(b"\0 ") == b"LASF_Projection":
            projection_bytes += length + header_size
            if length > 1024 * 1024 or projection_bytes > 16 * 1024 * 1024:
                raise ValueError(tr("Metadato di proiezione LAS troppo grande."))
            data = f.read(length)
            if len(data) != length:
                raise ValueError(tr("Metadato di proiezione LAS troncato."))
            yield struct.unpack_from("<H", h, 18)[0], data, h if extended else None
        offset += length


def _geokeys(data):
    if len(data) < 8 or len(data) % 2:
        raise ValueError(tr("GeoKeyDirectory LAS non valido."))
    v = struct.unpack("<%dH" % (len(data) // 2), data)
    if v[0] != 1 or 4 + 4 * v[3] > len(v):
        raise ValueError(tr("GeoKeyDirectory LAS incompleto o non supportato."))
    keys = {}
    relevant = {1024, 2048, 3072, 3076, 4096, 4099}
    for i in range(4, 4 + 4 * v[3], 4):
        key, loc, count, val = v[i:i + 4]
        if key in relevant:
            if loc != 0 or count != 1 or key in keys:
                raise ValueError(tr("GeoKey CRS non standard o duplicata: %s.") % key)
            keys[key] = val
    return keys


def read_projection(path):
    """Read coordinate WKT (2112), GeoKeys and projection EVLRs (LAS 1.4).
    Invalid/ambiguous declarations raise; empty metadata is distinguishable.
    """
    header = read_las_header(path)
    wkts, keys, evlrs = set(), {}, []
    with open(path, "rb") as f:
        h = f.read(375)
        size = os.fstat(f.fileno()).st_size
        hs = struct.unpack_from("<H", h, 94)[0]
        nv = struct.unpack_from("<I", h, 100)[0]
        records = list(_records(f, hs, nv, header.point_offset))
        if header.minor == 4:
            ev_off, ev_count = struct.unpack_from("<QI", h, 235)
            end_points = header.point_offset + header.point_count * header.record_length
            if ev_count or ev_off:
                if not ev_count or not end_points <= ev_off <= size:
                    raise ValueError(tr("Offset/conteggio EVLR LAS non valido."))
                records.extend(_records(f, ev_off, ev_count, size, True))
        for rid, data, ev_header in records:
            if ev_header is not None:
                evlrs.append(ev_header + data)
            if rid == 2112:  # 2111 is a math transform, not the coordinate CRS.
                wkt = data.rstrip(b"\0").decode("utf-8").strip()
                if not wkt or "\0" in wkt:
                    raise ValueError(tr("WKT del CRS LAS vuoto o non valido."))
                wkts.add(wkt)
            elif rid == 34735:
                for key, value in _geokeys(data).items():
                    if key in keys and keys[key] != value:
                        raise ValueError(tr("GeoKey CRS LAS in conflitto: %s.") % key)
                    keys[key] = value
    if len(wkts) > 1:
        raise ValueError(tr("Il LAS contiene dichiarazioni WKT differenti."))
    wkt = next(iter(wkts), "")
    model = keys.get(1024)
    if model is not None and model not in (1, 2, 3):
        raise ValueError(tr("Modello GeoTIFF CRS non supportato."))
    # A projected key always takes priority over its geographic base CRS.
    horizontal = keys.get(3072, keys.get(2048, 0))
    if (model == 1 and not keys.get(3072)) or model == 3:
        raise ValueError(tr("CRS proiettato/geocentrico GeoTIFF non risolvibile."))
    if model == 2:
        raise ValueError(tr("Il LAS dichiara un modello GeoTIFF geografico: riproietta in metri."))
    if horizontal == 32767 or horizontal == 0 and (3072 in keys or 2048 in keys):
        raise ValueError(tr("CRS GeoTIFF personalizzato o non identificato: normalizza il LAS."))
    vertical = keys.get(4096, 0)
    if vertical == 32767 or 4096 in keys and vertical == 0:
        raise ValueError(tr("CRS verticale GeoTIFF non identificato: normalizza il LAS."))
    if any(keys[k] != 9001 for k in (3076, 4099) if k in keys):
        raise ValueError(tr("Il LAS dichiara unita' lineari diverse dal metro."))
    return Projection(wkt, horizontal, vertical, tuple(evlrs))
