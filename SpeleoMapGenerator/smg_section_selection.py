"""Conservative transverse-slice isolation; independent of QGIS and source LAS.

The plan axis supplies a lateral anchor, not a 3D passage identifier.
Separated levels that both touch that anchor are not resolved automatically.
Only the transverse drawing changes; the full cloud and profile stay intact.
"""
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

CELL_M = 0.10
LINK_CELLS = 2.1
ANCHOR_M = 0.22
GAP_M = 0.30
MAX_CELLS = 100000


def select_section(t, z):
    """Return boolean mask and auditable status; never invent or move points."""
    t, z = np.asarray(t, dtype=float), np.asarray(z, dtype=float)
    if t.ndim != 1 or t.shape != z.shape or not len(t) or not np.isfinite(t).all() or not np.isfinite(z).all():
        raise ValueError("Invalid transverse coordinates")
    full = np.ones(len(t), dtype=bool)
    def result(mask, status, count=None):
        return mask, dict(status=status, components=count, raw_points=len(t),
                          used_points=int(mask.sum()))
    # Bound coordinate quantization and graph construction; leave unusual slices intact.
    if len(t) < 30 or max(np.ptp(t), np.ptp(z), np.max(np.abs(t))) > 10000:
        return result(full, "ambiguous")
    cells, inverse = np.unique(
        np.floor(np.column_stack((t, z-z.min())) / CELL_M).astype(np.int64),
        axis=0, return_inverse=True)
    if len(cells) > MAX_CELLS:
        return result(full, "ambiguous")
    pairs = cKDTree(cells).query_pairs(LINK_CELLS, output_type="ndarray")
    graph = coo_matrix((np.ones(len(pairs), dtype=np.int8), (pairs[:, 0], pairs[:, 1])),
                       shape=(len(cells), len(cells)))
    count, labels = connected_components(graph, directed=False)
    if count == 1:
        return result(full, "unchanged" if np.count_nonzero(np.abs(t) <= ANCHOR_M) >= 3 else "ambiguous", int(count))
    labels = labels[inverse]
    sizes = np.bincount(labels, minlength=count)
    central = np.bincount(labels, weights=(np.abs(t) <= ANCHOR_M), minlength=count)
    lo_t = np.full(count, np.inf); hi_t = np.full(count, -np.inf)
    lo_z = np.full(count, np.inf); hi_z = np.full(count, -np.inf)
    np.minimum.at(lo_t, labels, t); np.maximum.at(hi_t, labels, t)
    np.minimum.at(lo_z, labels, z); np.maximum.at(hi_z, labels, z)
    anchored = np.flatnonzero((sizes >= 30) & (central >= 3))
    if len(anchored) != 1:
        # A scan with only two flat floor/roof bands is a normal open slice.
        # No points are removed in this or any multi-anchor case.
        if (count == 2 and len(anchored) == 2 and
            np.all(hi_z - lo_z <= 0.30) and
            np.all(lo_t < -0.05) and np.all(hi_t > 0.05)):
            return result(full, "open_bands", int(count))
        return result(full, "ambiguous", int(count))
    k = anchored[0]
    # Require evidence on both sides of the axis and vertical extent. Sparse
    # or partial walls must not become a uniquely "identified" passage.
    if lo_t[k] > -0.05 or hi_t[k] < 0.05 or hi_z[k] - lo_z[k] < 0.30:
        return result(full, "ambiguous", int(count))
    # A second central fragment may be another level, a ceiling or a floor.
    # Preserve it and the entire slice instead of guessing its identity.
    if np.any((np.arange(count) != k) & (central >= 3) & (sizes >= 10)):
        return result(full, "ambiguous", int(count))
    # Retain fragments overlapping or close to the anchor bounding rectangle.
    # Only well-separated components outside it are candidates for exclusion.
    distant = ((hi_t < lo_t[k]-GAP_M) | (lo_t > hi_t[k]+GAP_M) |
               (hi_z < lo_z[k]-GAP_M) | (lo_z > hi_z[k]+GAP_M))
    distant &= central == 0
    mask = ~distant[labels]
    return result(mask, "filtered_review" if not mask.all() else "unchanged", int(count))
