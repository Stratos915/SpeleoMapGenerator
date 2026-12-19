# -*- coding: utf-8 -*-
"""Shared, QGIS-independent validation of uncompressed LAS point records."""
from .smg_i18n import tr

import math
import os
import struct
import stat
from typing import NamedTuple

import numpy as np


class LasHeader(NamedTuple):
    minor: int
    point_format: int
    record_length: int
    point_offset: int
    point_count: int
    scale: tuple
    origin: tuple


# ASPRS LAS 1.0–1.4: public header lower bounds and standard record sizes.
_MIN_HEADER = (227, 227, 227, 235, 375)
_MIN_RECORD = (20, 28, 26, 34, 57, 63, 30, 36, 38, 59, 67)
# The raw multi-survey workflow retains records and several copies of XYZ.
# Conservative budget; the bounded main and viewer sampling paths are separate.
MAX_RAW_WORKING_BYTES = 512 * 1024**2
MAX_RAW_HEADER_BYTES = 64 * 1024**2
MAX_PLAN_POINTS = 2_000_000
MAX_VIEWER_POINTS = 4_000_000


def read_las_header(path):
    """Validate metadata and payload bounds before any NumPy allocation."""
    if not stat.S_ISREG(os.stat(path).st_mode):
        raise ValueError(tr("Il LAS deve essere un file regolare."))
    with open(path, "rb") as fh:
        data = fh.read(375)
        size = os.fstat(fh.fileno()).st_size

    if data[:4] != b"LASF":
        raise RuntimeError(tr("Il file selezionato non e' un LAS valido."))
    if len(data) < 227:
        raise RuntimeError(tr("Intestazione LAS incompleta o troncata."))
    major, minor = data[24], data[25]
    if major != 1 or minor >= len(_MIN_HEADER):
        raise RuntimeError(tr("Versione LAS %d.%d non supportata (1.0-1.4).") % (major, minor))
    if len(data) < _MIN_HEADER[minor]:
        raise RuntimeError(tr("Intestazione LAS incompleta per la versione dichiarata."))

    header_size, point_offset = struct.unpack_from("<HI", data, 94)
    if not (_MIN_HEADER[minor] <= header_size <= point_offset <= size):
        raise RuntimeError(tr("Dimensione intestazione o offset dei punti LAS non valido."))
    encoded_format = data[104]
    if encoded_format & 0xC0 or os.fspath(path).lower().endswith(".laz"):
        raise RuntimeError(tr("Il file e' un LAZ compresso: esportalo come LAS non compresso."))
    point_format = encoded_format
    if point_format >= len(_MIN_RECORD):
        raise RuntimeError(tr("Formato dei punti LAS %d non supportato.") % point_format)
    if minor < (4 if point_format >= 6 else 3 if point_format >= 4 else 2 if point_format >= 2 else 1 if point_format == 1 else 0):
        raise RuntimeError(tr("Formato dei punti non compatibile con la versione LAS."))
    record_length = struct.unpack_from("<H", data, 105)[0]
    if record_length < _MIN_RECORD[point_format]:
        raise RuntimeError(tr("Lunghezza record LAS insufficiente per il formato dichiarato."))

    point_count = struct.unpack_from("<I", data, 107)[0]
    if minor == 4:
        point_count = struct.unpack_from("<Q", data, 247)[0] or point_count
    if point_count == 0:
        raise RuntimeError(tr("Il file LAS non contiene punti."))
    if point_count * record_length > size - point_offset:
        raise RuntimeError(tr("Dati LAS troncati: il conteggio dichiarato supera i record disponibili."))

    scale = struct.unpack_from("<3d", data, 131)
    origin = struct.unpack_from("<3d", data, 155)
    if any(not math.isfinite(s) or s <= 0 for s in scale):
        raise RuntimeError(tr("Fattori di scala LAS non validi: servono valori positivi e finiti."))
    if any(not math.isfinite(o) or not math.isfinite(abs(o) + 2147483648 * s)
           for s, o in zip(scale, origin)):
        raise RuntimeError(tr("Offset o intervallo delle coordinate LAS non valido."))
    return LasHeader(minor, point_format, record_length, point_offset, point_count, scale, origin)


def point_records(path, header):
    """Read-only memory map of validated point records."""
    return np.memmap(path, dtype=np.uint8, mode="r", offset=header.point_offset,
                     shape=(header.point_count, header.record_length))


def record_xyz(records, header):
    """Decode LAS little-endian signed X/Y/Z integers with scale and offset."""
    raw = np.ascontiguousarray(records[:, :12]).view("<i4").reshape(-1, 3)
    return raw * np.array(header.scale) + np.array(header.origin)


def sample_plan_xyz(path, max_points=MAX_PLAN_POINTS):
    """Read the same deterministic stride previously taken after a full read."""
    if not isinstance(max_points, (int, np.integer)) or not 1 <= max_points <= MAX_PLAN_POINTS:
        raise ValueError(tr("Limite campioni planimetrici non valido."))
    header = read_las_header(path)
    stride = (header.point_count + max_points - 1) // max_points
    return _decode_xyz(point_records(path, header)[::stride], header), header.point_count


def read_xyz(path):
    """Full decoder for tests and explicitly bounded callers."""
    header = read_las_header(path)
    check_raw_budget([header])
    return _decode_xyz(point_records(path, header), header)


def _decode_xyz(records, header):
    # Do not keep a strided view of the complete record memory map.
    raw = np.ascontiguousarray(records[:, :12]).view("<i4").reshape(-1, 3)
    x = raw[:, 0] * header.scale[0] + header.origin[0]
    y = raw[:, 1] * header.scale[1] + header.origin[1]
    z = raw[:, 2] * header.scale[2] + header.origin[2]
    return x, y, z


def check_raw_budget(headers):
    """Refuse raw record retention beyond a conservative estimated budget."""
    estimated = 0
    for h in headers:
        if h.point_offset > MAX_RAW_HEADER_BYTES:
            raise ValueError(tr("Intestazione LAS troppo grande per l'unione."))
        estimated += h.point_offset + h.point_count * (h.record_length + 24)
        if estimated > MAX_RAW_WORKING_BYTES:
            raise ValueError(tr("Rilievo d'insieme troppo grande per il limite di memoria: suddividi le scansioni."))
    return estimated


def read_raw_las(path):
    """Return records and header bytes for the existing multi-cave writer."""
    h = read_las_header(path)
    check_raw_budget([h])
    with open(path, "rb") as fh:
        header_bytes = fh.read(h.point_offset)
    rec = point_records(path, h).copy()
    return dict(path=path, header=header_bytes, fmt=h.point_format, rl=h.record_length,
                minor=h.minor, rec=rec, xyz=record_xyz(rec, h))
