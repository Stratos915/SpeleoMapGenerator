"""Generate a small, entirely fictional LAS 1.2 corridor and a WKT axis.

Python 3 standard library only. Usage:
    python3 examples/generate_synthetic_example.py /path/to/demo
No real cave coordinates, no dependencies, no network.
"""
import argparse
import csv
from pathlib import Path
import struct


def generate(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    las = directory / "synthetic_corridor.las"
    axis = directory / "synthetic_axis.csv"
    # GeoTIFF GeoKeys: projected model, EPSG:32633, metre units.
    keys = struct.pack("<16H", 1, 1, 0, 3, 1024, 0, 1, 1,
                       3072, 0, 1, 32633, 3076, 0, 1, 9001)
    vlr = struct.pack("<H16sHH32s", 0, b"LASF_Projection", 34735,
                      len(keys), b"Synthetic projected CRS") + keys
    points = [(ix * 50, iy * 50, 10000 - ix * 10 + roof)
              for ix in range(207) for iy in range(-20, 21)
              for roof in (0, 2000)]
    h = bytearray(227)
    h[:4] = b"LASF"
    h[24:26] = bytes((1, 2))
    h[26:58] = b"SYNTHETIC TEST".ljust(32, b"\0")
    h[58:90] = b"SpeleoMapGenerator example".ljust(32, b"\0")
    struct.pack_into("<HIIBHI", h, 94, 227, 227 + len(vlr), 1, 0, 20, len(points))
    struct.pack_into("<I", h, 111, len(points))
    struct.pack_into("<6d", h, 131, .001, .001, .001, 500000., 4800000., 0.)
    struct.pack_into("<6d", h, 179, 500010.3, 500000., 4800001., 4799999., 12., 7.94)
    with las.open("wb") as stream:
        stream.write(h)
        stream.write(vlr)
        for x, y, z in points:
            stream.write(struct.pack("<iiiHBBbBH", x, y, z, 0, 9, 0, 0, 0, 0))
    with axis.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["id", "wkt"])
        writer.writerow([1, "LINESTRING (500000 4800000, 500010.3 4800000)"])
    return las, axis


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    for path in generate(parser.parse_args().directory):
        print(path)
