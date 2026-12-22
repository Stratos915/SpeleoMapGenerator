# -*- coding: utf-8 -*-
"""Deterministic rules for the printed sheets and matching DXF output."""
import math

TABLE_ROWS_PER_PAGE = 32


def table_batches(rows):
    """Split table data rows into fixed A3 frames; repeat headers, not totals."""
    return [rows[i:i + TABLE_ROWS_PER_PAGE] for i in range(0, len(rows), TABLE_ROWS_PER_PAGE)] or [[]]


def table_page_count(row_count):
    return max(1, math.ceil(row_count / TABLE_ROWS_PER_PAGE))


def grid_precision(interval):
    """Number of fractional digits needed to distinguish decimal grid ticks."""
    if not math.isfinite(interval) or interval <= 0:
        raise ValueError("Intervallo griglia non valido.")
    for places in range(7):
        if abs(interval - round(interval, places)) <= 1e-10:
            return places
    return 7


def grade_or_unknown(grade):
    return str(grade or "").strip() or "n.d."
