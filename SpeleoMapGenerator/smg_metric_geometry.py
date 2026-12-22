# -*- coding: utf-8 -*-
"""Plan-axis projection and interpolation, shared by drawing and metric tests."""
from .smg_i18n import tr
import numpy as np


def _axis(vertices):
    v = np.asarray(vertices, dtype=float)
    if v.ndim != 2 or v.shape[1] != 2 or len(v) < 2 or not np.isfinite(v).all():
        raise ValueError(tr("Asse planimetrico non valido."))
    v = v[np.r_[True, np.any(np.diff(v, axis=0) != 0, axis=1)]]
    if len(v) < 2:
        raise ValueError(tr("Asse planimetrico di lunghezza nulla."))
    return v


def project_on_polyline(V, x, y):
    """Per ogni punto: progressiva s lungo la polilinea e distanza con segno dal punto piu' vicino sull'asse finito."""
    V = _axis(V)
    seg = V[1:] - V[:-1]
    L = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(L)])
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if x.shape != y.shape or x.ndim != 1 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError(tr("Coordinate XY non valide."))
    best_d = np.full(len(x), np.inf)
    best_s = np.zeros(len(x))
    best_o = np.zeros(len(x))
    for k in range(len(seg)):
        if L[k] <= 0:
            continue
        ax, ay = V[k]
        dx, dy = seg[k] / L[k]
        rx, ry = x - ax, y - ay
        t = np.clip(rx * dx + ry * dy, 0.0, L[k])
        px, py = ax + dx * t, ay + dy * t
        d = (x - px) ** 2 + (y - py) ** 2
        m = d < best_d
        best_d[m] = d[m]
        best_s[m] = cum[k] + t[m]
        # Distance to the clamped nearest point, not just to its infinite line.
        side = np.where(dx * ry - dy * rx < 0, -1.0, 1.0)
        best_o[m] = (side * np.sqrt(d))[m]
    return best_s, best_o, cum[-1]


def point_and_dir_at(V, s):
    V = _axis(V)
    seg = V[1:] - V[:-1]
    L = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(L)])
    if not np.isfinite(s) or s < -1e-9 or s > cum[-1] + 1e-9:
        raise ValueError(tr("Progressiva fuori dall'asse."))
    s = np.clip(s, 0., cum[-1])
    k = int(np.clip(np.searchsorted(cum, s) - 1, 0, len(seg) - 1))
    t = (s - cum[k]) / L[k] if L[k] > 0 else 0.0
    p = V[k] + seg[k] * t
    # direzione media locale (piu' stabile)
    k0, k1 = max(0, k - 1), min(len(seg) - 1, k + 1)
    d = (V[k1 + 1] - V[k0])
    if np.linalg.norm(d) == 0:
        d = seg[k]
    d = d / np.linalg.norm(d)
    return p, d


