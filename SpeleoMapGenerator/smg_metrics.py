# -*- coding: utf-8 -*-
"""QGIS-independent metric helpers. Distances are grid metres, not ground-corrected."""
from .smg_i18n import tr
import math


def numeric(value):
    """Finite number or None (including QGIS nulls and CSV missing markers)."""
    try:
        v = float(value)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def chainages(length, step):
    """Regular chainages including the exact start and end, without duplicates."""
    length, step = float(length), float(step)
    if not math.isfinite(length) or length <= 0 or not math.isfinite(step) or step <= 0:
        raise ValueError(tr("Asse e passo devono essere positivi e finiti."))
    count = length / step
    if not math.isfinite(count) or count > 1000000:
        raise ValueError(tr("Troppi campioni lungo l'asse: aumenta il passo."))
    out = [i * step for i in range(math.floor(count) + 1)]
    if len(out) > 1 and math.isclose(out[-1], length, abs_tol=1e-9, rel_tol=0.0):
        out[-1] = length
    else:
        out.append(length)
    return out


def profile_metrics(samples, length, entrance_z):
    """Estimate 3D length from adjacent sampled floor heights and plan chainage.

    Missing heights never become zero and no interval across a missing sample
    is counted. Observed relief is an estimate on sampled floor, not cave-wide
    extrema. The complete estimate requires every interval to be supported.
    """
    length = float(length)
    if length <= 0 or not math.isfinite(length):
        raise ValueError(tr("Lunghezza asse non valida."))
    if len(samples) < 2:
        raise ValueError(tr("Servono inizio e fine dell'asse."))
    ss = [float(r["chainage"]) for r in samples]
    if (any(not math.isfinite(s) for s in ss) or
            not math.isclose(ss[0], 0., abs_tol=1e-9, rel_tol=0.) or
            not math.isclose(ss[-1], length, abs_tol=1e-9, rel_tol=0.) or
            any(b <= a for a, b in zip(ss, ss[1:]))):
        raise ValueError(tr("Progressive del profilo incomplete o non ordinate."))
    zs = [numeric(r.get("z_floor")) for r in samples]
    known = [z for z in zs if z is not None]
    covered, length3d = 0.0, 0.0
    intervals = 0
    for s0, s1, z0, z1 in zip(ss, ss[1:], zs, zs[1:]):
        if z0 is not None and z1 is not None:
            ds = s1 - s0
            covered += ds
            length3d += math.hypot(ds, z1 - z0)
            intervals += 1
    complete = intervals == len(samples) - 1
    ref = numeric(entrance_z)
    return {
        "plan_length_m": length,
        "floor_3d_estimate_m": length3d if complete else None,
        "floor_3d_observed_m": length3d if intervals else None,
        "covered_plan_m": covered,
        "coverage_fraction": min(1., covered / length),
        "complete": complete,
        "valid_floor_samples": len(known),
        "total_samples": len(samples),
        "entrance_z_m": ref,
        "floor_min_m": min(known) if known else None,
        "floor_max_m": max(known) if known else None,
        "floor_relief_m": max(known) - min(known) if known else None,
        "depth_observed_m": max(0., ref - min(known)) if known and ref is not None else None,
        "rise_observed_m": max(0., max(known) - ref) if known and ref is not None else None,
    }


def shot_metrics(a, b):
    """Straight station-to-station chord, in the same grid as the drawing."""
    de, dn = float(b["e"]) - float(a["e"]), float(b["n"]) - float(a["n"])
    dh = math.hypot(de, dn)
    az = math.degrees(math.atan2(de, dn)) % 360. if dh > 0 else None
    za, zb = numeric(a.get("z")), numeric(b.get("z"))
    dz = zb - za if za is not None and zb is not None else None
    return dict(frm=a["id"], to=b["id"], dh=dh, az=az, dz=dz,
                tape=math.hypot(dh, dz) if dz is not None else None,
                clino=math.degrees(math.atan2(dz, dh)) if dz is not None and (dh or dz) else None)


def shot_totals(shots):
    known = [s["tape"] for s in shots if s["tape"] is not None]
    total = sum(known) if len(known) == len(shots) and shots else None
    return dict(plan_chord_m=sum(s["dh"] for s in shots),
                chord_3d_m=total,
                chord_3d_observed_m=sum(known) if known else None,
                shots_known=len(known), shots_total=len(shots))
