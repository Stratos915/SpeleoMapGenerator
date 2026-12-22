# -*- coding: utf-8 -*-
"""SpeleoMap Generator - PROFILO LONGITUDINALE: dati campionati lungo l'asse."""
import csv
import numpy as np
from .smg_metrics import chainages, numeric


def profile_samples(s_all, o_all, z, length, step=0.5, half_width=0.75, thickness=0.30,
                    min_height=0.3, min_count=5):
    """Campiona la cavita' lungo l'asse ogni 'step' metri.
    Per ogni progressiva: punti entro +/- thickness/2 lungo l'asse.
    - z_floor / z_roof: quote basse/alte (2 e 98 percentile) dei punti entro +/- half_width dall'asse
    - width: larghezza della galleria (2-98 percentile della distanza laterale di tutti i punti della fetta)
    - z_roof vuoto dove la volta non e' stata ripresa (altezza < min_height)."""
    order = np.argsort(s_all)
    ss, oo, zz = s_all[order], o_all[order], z[order]
    out = []
    for s0 in chainages(length, step):
        a = np.searchsorted(ss, s0 - thickness / 2.0)
        b = np.searchsorted(ss, s0 + thickness / 2.0, side="right")
        row = dict(chainage=s0, z_floor=None, z_roof=None, z_center=None, width=None, height=None, n_points=int(b - a),
                   left=None, right=None)
        if b - a >= min_count:
            o_sl, z_sl = oo[a:b], zz[a:b]
            row["width"] = round(float(np.percentile(o_sl, 98) - np.percentile(o_sl, 2)), 2)
            # distanza laterale positiva = a sinistra guardando verso la progressiva crescente
            row["left"] = round(max(0.0, float(np.percentile(o_sl, 98))), 2)
            row["right"] = round(max(0.0, -float(np.percentile(o_sl, 2))), 2)
            m = np.abs(o_sl) <= half_width
            if m.sum() >= min_count:
                zf = float(np.percentile(z_sl[m], 2))
                zr = float(np.percentile(z_sl[m], 98))
                row["z_floor"] = round(zf, 2)
                if zr - zf >= min_height:
                    row["z_roof"] = round(zr, 2)
                    row["z_center"] = round((zf + zr) / 2.0, 2)
                    row["height"] = round(zr - zf, 2)
        out.append(row)
    return out


def value_at(samples, s, key):
    """Interpolate only between adjacent valid samples; never bridge/extrapolate."""
    s = numeric(s)
    if s is None or not samples:
        return None
    lo, hi = 0, len(samples)
    while lo < hi:
        mid = (lo + hi) // 2
        if samples[mid]["chainage"] < s:
            lo = mid + 1
        else:
            hi = mid
    # Compare both neighbors for floating point equality, without rounding chainage.
    for i in (lo, lo - 1):
        if 0 <= i < len(samples) and abs(samples[i]["chainage"] - s) <= 1e-9:
            return numeric(samples[i].get(key))
    if lo == 0 or lo == len(samples):
        return None
    a, b = samples[lo - 1], samples[lo]
    va, vb = numeric(a.get(key)), numeric(b.get(key))
    if va is None or vb is None:
        return None
    return va + (vb - va) * (s - a["chainage"]) / (b["chainage"] - a["chainage"])



def profile_lines(samples, key):
    """Contiguous segments from the same estimates used by metric summaries."""
    out, current = [], []
    for r in samples:
        v = numeric(r.get(key))
        if v is None:
            if len(current) > 1:
                out.append(current)
            current = []
        else:
            current.append((r["chainage"], v))
    if len(current) > 1:
        out.append(current)
    return out


def write_profile_csv(path, samples):
    keys = ["chainage", "z_floor", "z_roof", "z_center", "width", "height", "n_points"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(keys)
        for r in samples:
            w.writerow(["" if r[k] is None else (("%.6f" % r[k]).rstrip("0").rstrip(".") if k == "chainage" else str(r[k])).replace(".", ",") for k in keys])
