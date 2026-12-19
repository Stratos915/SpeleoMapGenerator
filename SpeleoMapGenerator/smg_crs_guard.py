# -*- coding: utf-8 -*-
"""Shared preflight for metric, georeferenced map production.

Selecting a CRS is not a coordinate transformation. An unknown CRS can be
used only after an explicit independent verification by the surveyor.
"""

import os

from .smg_las_crs import read_projection


def _api():
    from qgis.core import Qgis, QgsCoordinateReferenceSystem
    return Qgis, QgsCoordinateReferenceSystem


def _metric_projected(crs):
    qgis, _ = _api()
    return (crs is not None and crs.isValid() and crs.type() == qgis.CrsType.Projected
            and crs.mapUnits() == qgis.DistanceUnit.Meters)


def _vertical(crs):
    qgis, _ = _api()
    if not crs.isValid() or crs.type() != qgis.CrsType.Vertical or crs.mapUnits() != qgis.DistanceUnit.Meters:
        raise ValueError("CRS verticale non valido o non metrico.")
    return crs


def declared_crs(path):
    """Resolve complete WKT with QGIS (not regex); compare any GeoTIFF declaration."""
    qgis, cls = _api()
    meta = read_projection(path)
    h, v = None, None
    if meta.wkt:
        full = cls.fromWkt(meta.wkt)
        if not full.isValid():
            raise ValueError("WKT del CRS LAS non interpretabile da QGIS.")
        if full.type() == qgis.CrsType.Compound:
            h, v = full.horizontalCrs(), _vertical(full.verticalCrs())
        else:
            h = full
    if meta.horizontal_epsg:
        geo = cls("EPSG:%d" % meta.horizontal_epsg)
        if not geo.isValid():
            raise ValueError("EPSG del LAS non riconosciuto.")
        if h is not None and h != geo:
            raise ValueError("WKT e GeoTIFF dichiarano CRS orizzontali diversi.")
        h = geo
    if meta.vertical_epsg:
        geo = _vertical(cls("EPSG:%d" % meta.vertical_epsg))
        if v is not None and v != geo:
            raise ValueError("WKT e GeoTIFF dichiarano CRS verticali diversi.")
        v = geo
    if h is not None and not _metric_projected(h):
        raise ValueError("Il CRS orizzontale del LAS non e' proiettato in metri. Riproietta il file prima di usarlo.")
    return h, v


def validate_inputs(paths, chosen, confirmed=False):
    """Return list of files with undeclared horizontal/vertical reference.
    Known inconsistencies cannot be overridden, including between inputs.
    """
    if not _metric_projected(chosen) or not chosen.authid().startswith("EPSG:"):
        raise ValueError("Scegli un CRS EPSG orizzontale proiettato in metri (non gradi, piedi o CRS locale).")
    unknown = []
    vertical = None
    for path in dict.fromkeys(paths):
        try:
            if not path or not os.path.isfile(path):
                raise ValueError("File LAS mancante.")
            h, v = declared_crs(path)
            if h is not None and h != chosen:
                raise ValueError("CRS dichiarato %s diverso da %s. Non basta cambiare etichetta: riproietta il LAS."
                                 % (h.authid() or h.description(), chosen.authid()))
            if v is not None:
                if vertical is not None and v != vertical:
                    raise ValueError("CRS verticali diversi tra le scansioni: uniforma il riferimento delle quote.")
                vertical = v
            if h is None or v is None:
                unknown.append("%s (%s)" % (os.path.basename(path),
                    ", ".join(label for label, obj in (("XY non dichiarato", h), ("Z non dichiarato", v)) if obj is None)))
        except (OSError, RuntimeError, ValueError) as exc:
            raise ValueError("%s: %s" % (os.path.basename(path or "") or "LAS", exc)) from exc
    if not confirmed:
        raise ValueError("Conferma la verifica indipendente di posizione, orientamento, unita' XYZ e riferimento delle quote.")
    return unknown


def confirm_inputs(parent, paths, chosen):
    """GUI-only attestation; reject conflicting or invalid declarations first."""
    from qgis.PyQt.QtWidgets import QMessageBox
    try:
        # True here only to collect metadata issues; not a user attestation.
        unknown = validate_inputs(paths, chosen, confirmed=True)
    except ValueError as exc:
        QMessageBox.warning(parent, "Sistema di riferimento - controllo LAS", str(exc))
        return False
    msg = ("CRS selezionato: %s. La selezione non riproietta i punti.\n\n"
           "Confermi di aver verificato con riferimenti indipendenti che le coordinate XY siano gia' "
           "espresse in questo CRS, che XYZ siano in metri, e che orientamento, posizione e riferimento "
           "delle quote siano compatibili con le altre scansioni e con il terreno/quote utilizzati?\n\n"
           "Se la nuvola e' in coordinate locali, annulla e georeferenziala prima." % chosen.authid())
    if unknown:
        msg += "\n\nMetadati mancanti (non equivalgono a georeferenziazione):\n" + "\n".join(unknown)
    return QMessageBox.question(parent, "Verifica georeferenziazione LAS", msg,
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes


def select_declared(path, widget, reset=True):
    """Auto-select only validated declared CRS, never a project/default CRS."""
    _, cls = _api()
    if reset:
        widget.setCrs(cls())
    if not path:
        return "Seleziona un LAS."
    try:
        h, _ = declared_crs(path)
    except (OSError, RuntimeError, ValueError) as exc:
        return "Controllo LAS: %s" % exc
    if h is None:
        return "CRS XY non dichiarato: selezionalo solo se verificato indipendentemente."
    if not widget.crs().isValid():
        widget.setCrs(h)
    if widget.crs() != h:
        return "CRS LAS %s in conflitto con la selezione; elaborazione bloccata." % (h.authid() or h.description())
    return "CRS dichiarato dal LAS: %s (verifica la posizione e le quote)." % (h.authid() or h.description())
