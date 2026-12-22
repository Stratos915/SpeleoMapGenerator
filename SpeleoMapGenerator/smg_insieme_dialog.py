# -*- coding: utf-8 -*-
"""SpeleoMap Generator - finestra RILIEVO D'INSIEME (piu' grotte + scansioni di collegamento)."""
from .smg_i18n import tr
from .smg_diagnostics import warn
import os
from .smg_util import slug
import traceback

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit, QPushButton,
                                 QTableWidget, QTableWidgetItem, QCheckBox, QComboBox, QFileDialog, QMessageBox,
                                 QHeaderView, QApplication, QDoubleSpinBox, QAbstractItemView, QScrollArea, QWidget)
from qgis.core import QgsProject, QgsSettings, QgsCoordinateReferenceSystem
from qgis.gui import QgsProjectionSelectionWidget

PREFIX = "SpeleoMap - "
SK = "SpeleoMapGenerator/"
TITLE = "SpeleoMap Generator - Rilievo d'insieme"
_KEEP = []          # i layer creati restano vivi finche' QGIS e' aperto

MODES = [("aggancia", "Aggancia sul terreno in comune (valori indicativi + affinamento)"),
         ("monconi", "Monconi: prosecuzione delle gallerie di una parte gia' sistemata"),
         ("perno", "Ruota attorno a un punto (perno E N), poi sposta"),
         ("manuale", "Manuale (valori esatti)"), ("gps", "Posizione GPS (com'e')")]


def _out_base():
    return os.path.join(os.path.expanduser("~"), "SpeleoMap")


class InsiemeDialog(QDialog):
    def __init__(self, iface):
        super().__init__(iface.mainWindow())
        self.iface = iface
        self.setWindowTitle(tr(TITLE))
        self.resize(980, 720)
        # Long translated instructions and wide tables need scrolling on laptops.
        outer = QVBoxLayout(self)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        body = QWidget()
        body.setMinimumHeight(940)
        v = QVBoxLayout(body)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)
        intro = QLabel(tr("Unisce grotte gia' elaborate con il plugin (le <b>parti</b>, nella loro posizione definitiva) e le "
                       "<b>scansioni di collegamento</b> (strade, sentieri, tetti, pezze) in un unico rilievo: "
                       "LAS d'insieme ordinato, tavole PDF d'insieme e vista 3D percorribile."))
        intro.setWordWrap(True)
        v.addWidget(intro)
        f = QFormLayout()
        self.name = QLineEdit(QgsSettings().value(SK + "ins_name", tr("Rilievo d'insieme")))
        f.addRow(tr("Nome del rilievo"), self.name)
        h = QHBoxLayout()
        self.out = QLineEdit(QgsSettings().value(SK + "ins_out", ""))
        b = QPushButton(tr("Sfoglia..."))
        b.clicked.connect(self._pick_out)
        h.addWidget(self.out)
        h.addWidget(b)
        f.addRow(tr("Cartella dei risultati"), h)
        self.crs = QgsProjectionSelectionWidget()
        self.crs.setCrs(QgsCoordinateReferenceSystem())
        f.addRow(tr("Sistema di riferimento"), self.crs)
        f.addRow("", QLabel(tr("<i>Si imposta dal primo LAS con CRS dichiarato; tutti i file devono essere compatibili.</i>")))
        v.addLayout(f)

        parts_hint = QLabel(tr("<b>Parti</b> (le grotte) - quelle gia' elaborate nel progetto compaiono da sole; con "
                           "<i>Aggiungi LAS come parte</i> se ne aggiungono di nuove, elaborate prima dell'unione (per le nuove si "
                           "puo' scegliere la posizione: GPS, aggancio alle parti precedenti o valori manuali). "
                           "Solo le righe spuntate vengono usate; l'ordine della tabella e' l'ordine del giro 3D."))
        parts_hint.setWordWrap(True)
        v.addWidget(parts_hint)
        self.tp = QTableWidget(0, 13)
        self.tp.setHorizontalHeaderLabels([tr("Usa"), tr("Lettera"), tr("Nome nelle tavole"), tr("File LAS della parte"), tr("Tipo"),
                                           tr("Gruppo nel progetto"), tr("Posizione"), tr("Rotazione"), "E", "N", "Z",
                                           tr("Ingresso (stazione)"), tr("Perno (E N)")])
        self._size_columns(self.tp, 3)
        self.tp.setSelectionBehavior(QAbstractItemView.SelectRows)
        v.addWidget(self.tp)
        h = QHBoxLayout()
        for txt, fn in ((tr("Su"), lambda: self._move(-1)), (tr("Giu'"), lambda: self._move(1)),
                        (tr("Aggiungi LAS come parte..."), self._add_part_las), (tr("Rimuovi"), self._del_part),
                        (tr("Cambia LAS..."), self._pick_part_las), (tr("Aggiorna elenco"), self._fill_parts)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            h.addWidget(b)
        h.addStretch(1)
        v.addLayout(h)

        lab = QLabel(tr("<b>Scansioni di collegamento</b> - rotazione in gradi (antioraria, attorno al centro della "
                     "scansione) e spostamento in metri. Posizioni (valgono anche per le parti nuove): "
                     "<i>Aggancia</i> = bastano valori indicativi (entro ~20 gradi e ~20 m), il programma affina sul "
                     "terreno in comune; <i>Monconi</i> = le gallerie proseguono quelle di una parte gia' sistemata "
                     "(estremi su monconi; con valori indicativi si sceglie tra piu' soluzioni); <i>Ruota attorno a un "
                     "punto</i> = rotazione attorno al perno E N (es. un ingresso), poi spostamento. "
                     "<i>Anteprima</i> calcola le posizioni nell'ordine della tabella, le mostra sulla mappa e scrive i "
                     "valori esatti."))
        lab.setWordWrap(True)
        v.addWidget(lab)
        self.tc = QTableWidget(0, 8)
        self.tc.setHorizontalHeaderLabels([tr("File LAS"), tr("Descrizione (legenda)"), tr("Posizione"), tr("Rotazione"), "E", "N", "Z",
                                           tr("Perno (E N)")])
        self._size_columns(self.tc, 0)
        self.tc.setSelectionBehavior(QAbstractItemView.SelectRows)
        v.addWidget(self.tc)
        h = QHBoxLayout()
        for txt, fn in ((tr("Aggiungi LAS..."), self._add_conn), (tr("Rimuovi"), self._del_conn),
                        (tr("Sposta tra le parti"), self._conn_to_part), (tr("Anteprima posizioni"), self._preview)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            h.addWidget(b)
        h.addStretch(1)
        v.addLayout(h)

        h = QHBoxLayout()
        h.addWidget(QLabel(tr("Ingressi allo stesso piano - parti:")))
        self.lv_parts = QLineEdit()
        self.lv_parts.setPlaceholderText(tr("es. B, C, D (vuoto = nessun allineamento)"))
        h.addWidget(self.lv_parts)
        h.addWidget(QLabel(tr("quota comune (m s.l.m.):")))
        self.lv_z = QLineEdit()
        self.lv_z.setPlaceholderText(tr("vuota = mediana degli ingressi indicati"))
        h.addWidget(self.lv_z)
        v.addLayout(h)
        hint = QLabel(tr("<i>Per le parti indicate il programma alza o abbassa ogni rilievo finche' il pavimento del suo ingresso "
                      "e' alla quota comune (utile quando il GPS del telefono sbaglia la quota), poi lo rielabora. "
                      "L'ingresso si indica nella colonna 'Ingresso': stazione (S0, S40, 'fine') oppure coordinate E N "
                      "nel sistema del rilievo (es. 609527 4033729): vale la stazione piu' vicina.</i>"))
        hint.setWordWrap(True)
        v.addWidget(hint)
        h = QHBoxLayout()
        self.c_pdf = QCheckBox(tr("Tavole PDF d'insieme"))
        self.c_las = QCheckBox(tr("LAS d'insieme"))
        self.c_grid = QCheckBox(tr("Griglia nelle tavole d'insieme"))
        self.c_grid.setChecked(QgsSettings().value(SK + "grid", "true") == "true")
        self.c_3d = QCheckBox(tr("Vista 3D percorribile"))
        for c in (self.c_pdf, self.c_las, self.c_3d):
            c.setChecked(True)
            h.addWidget(c)
        h.addWidget(self.c_grid)
        h.addStretch(1)
        v.addLayout(h)
        self.c_online = QCheckBox(tr("Consenti servizi cartografici online per questa elaborazione"))
        self.c_online.setChecked(False)
        self.c_online.setToolTip(tr("I servizi esterni ricevono l'area geografica richiesta (coordinate/estensione e indirizzo IP). Senza consenso si usano solo DEM locali. Le basemap online possono restare nel QGZ."))
        v.addWidget(self.c_online)
        self.msg = QLabel("")
        self.msg.setWordWrap(True)
        v.addWidget(self.msg)
        h = QHBoxLayout()
        h.addStretch(1)
        self.b_run = QPushButton(tr("Crea il rilievo d'insieme"))
        self.b_run.clicked.connect(self._run)
        b = QPushButton(tr("Chiudi"))
        b.clicked.connect(self.reject)
        h.addWidget(self.b_run)
        h.addWidget(b)
        outer.addLayout(h)
        self._fill_parts()

    @staticmethod
    def _size_columns(table, stretch_column):
        # Size headers by the actual localized text; preserve the horizontal scrollbar.
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        for column in range(table.columnCount()):
            label = table.horizontalHeaderItem(column).text()
            table.setColumnWidth(column, max(82, header.fontMetrics().horizontalAdvance(label) + 32))
        table.setColumnWidth(stretch_column, max(180, table.columnWidth(stretch_column)))


    # ------------------------------------------------------------------ parti
    def _fill_parts(self):
        from .smg_insieme import find_part_groups, part_info
        self.tp.setRowCount(0)
        skipped = 0
        for k, g in enumerate(find_part_groups(PREFIX)):
            try:
                info = part_info(g, PREFIX)
            except Exception as error:
                skipped += 1
                warn(
                    'Parte ignorata: metadati o geometria non leggibili.',
                    error)
                continue
            self._set_row(self.tp.rowCount(), dict(use=False, label=chr(ord("A") + k) if k < 26 else str(k + 1),
                                                   title=info["title"], las=info["las"], group=g,
                                                   entrance=", ".join(e["station"] for e in info["entrances"])))
        if skipped:
            self.msg.setText(tr('Parti non caricate: %d. Controlla il registro messaggi QGIS e rigenera le parti mancanti.') % skipped)
        elif self.tp.rowCount() == 0:
            self.msg.setText(tr("Nel progetto non ci sono grotte elaborate: aggiungile con 'Aggiungi LAS come parte'."))
        else:
            self.msg.clear()

    # una riga della tabella delle parti <-> dizionario (spostare righe con menu e numeri resta sicuro)
    def _row(self, r):
        def it(c):
            return self.tp.item(r, c).text() if self.tp.item(r, c) else ""
        new = self.tp.cellWidget(r, 4) is not None
        d = dict(use=self.tp.item(r, 0).checkState() == Qt.Checked, label=it(1), title=it(2), las=it(3),
                 group="" if new else it(5), entrance=it(11), perno=it(12))
        if new:
            d.update(kind=self.tp.cellWidget(r, 4).currentData(), mode=self.tp.cellWidget(r, 6).currentData(),
                     rot=self.tp.cellWidget(r, 7).value(), de=self.tp.cellWidget(r, 8).value(),
                     dn=self.tp.cellWidget(r, 9).value(), dz=self.tp.cellWidget(r, 10).value())
        return d

    def _ro(self, t):
        x = QTableWidgetItem(t)
        x.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        return x

    def _set_row(self, r, d):
        if r >= self.tp.rowCount():
            self.tp.insertRow(r)
        it = QTableWidgetItem()
        it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
        it.setCheckState(Qt.Checked if d.get("use") else Qt.Unchecked)
        self.tp.setItem(r, 0, it)
        self.tp.setItem(r, 1, QTableWidgetItem(d.get("label", "")))
        self.tp.setItem(r, 2, QTableWidgetItem(d.get("title", "")))
        self.tp.setItem(r, 3, QTableWidgetItem(d.get("las", "")))
        for c in range(4, 11):
            self.tp.removeCellWidget(r, c)
            self.tp.setItem(r, c, self._ro(""))
        self.tp.setItem(r, 11, QTableWidgetItem(d.get("entrance", "")))
        self.tp.setItem(r, 12, QTableWidgetItem(d.get("perno", "")))
        if d.get("group"):
            self.tp.setItem(r, 4, self._ro(tr("gia' elaborata")))
            self.tp.setItem(r, 5, self._ro(d["group"]))
            return
        self.tp.setItem(r, 5, self._ro(tr("(nuova: da elaborare)")))
        cb = QComboBox()
        for k, t in (("grotta", tr("Grotta (tutto il rilievo)")), ("esterno", tr("Grotta con parti all'aperto")),
                     ("ipogeo", tr("Ipogeo / galleria (automatico)"))):
            cb.addItem(tr(t), k)
        cb.setCurrentIndex(max(0, cb.findData(d.get("kind", "grotta"))))
        self.tp.setCellWidget(r, 4, cb)
        mb = QComboBox()
        for k, t in MODES:
            mb.addItem(tr(t), k)
        mb.setCurrentIndex(max(0, mb.findData(d.get("mode", "gps"))))
        self.tp.setCellWidget(r, 6, mb)
        for c, key, rng in ((7, "rot", 180.0), (8, "de", 500.0), (9, "dn", 500.0), (10, "dz", 100.0)):
            sp = QDoubleSpinBox()
            sp.setRange(-rng, rng)
            sp.setDecimals(2)
            sp.setValue(float(d.get(key) or 0.0))
            self.tp.setCellWidget(r, c, sp)

    def _move(self, dd):
        r = self.tp.currentRow()
        t = r + dd
        if r < 0 or t < 0 or t >= self.tp.rowCount():
            return
        a, b = self._row(r), self._row(t)
        self._set_row(r, b)
        self._set_row(t, a)
        self.tp.setCurrentCell(t, 1)

    def _check_crs(self, fn):
        from .smg_crs_guard import select_declared
        self.msg.setText(select_declared(fn, self.crs, reset=False))

    def _confirm_crs(self, parts, connections):
        from .smg_insieme import input_paths
        from .smg_crs_guard import confirm_inputs
        try:
            paths = input_paths(parts, connections, PREFIX, self.crs.crs())
        except (RuntimeError, ValueError) as exc:
            QMessageBox.warning(self, tr(TITLE), str(exc))
            return False
        return confirm_inputs(self, paths, self.crs.crs())

    def _new_part_row(self, fn, kind="grotta"):
        r = self.tp.rowCount()
        used = {self._row(i)["label"] for i in range(r) if self._row(i)["use"]}
        lab = next((chr(c) for c in range(ord("A"), ord("Z") + 1) if chr(c) not in used), str(r + 1))
        self._set_row(r, dict(use=True, label=lab, title=os.path.splitext(os.path.basename(fn))[0], las=fn,
                              kind=kind, mode="gps"))
        self._check_crs(fn)

    def _add_part_las(self):
        fns, _ = QFileDialog.getOpenFileNames(self, tr("LAS delle nuove parti (grotte)"), os.path.expanduser("~"), "LAS (*.las)")
        for fn in fns:
            self._new_part_row(fn)

    def _del_part(self):
        rows = sorted({i.row() for i in self.tp.selectedIndexes()}, reverse=True) or \
            ([self.tp.currentRow()] if self.tp.currentRow() >= 0 else [])
        for r in rows:
            self.tp.removeRow(r)

    def _conn_to_part(self):
        rows = sorted({i.row() for i in self.tc.selectedIndexes()}, reverse=True) or \
            ([self.tc.currentRow()] if self.tc.currentRow() >= 0 else [])
        for r in sorted(rows):
            self._new_part_row(self.tc.item(r, 0).text())
        for r in rows:
            self.tc.removeRow(r)

    def _pick_part_las(self):
        r = self.tp.currentRow()
        if r < 0:
            return
        fn, _ = QFileDialog.getOpenFileName(self, tr("LAS della parte"), self.tp.item(r, 3).text() or os.path.expanduser("~"), "LAS (*.las)")
        if fn:
            self.tp.setItem(r, 3, QTableWidgetItem(fn))

    def _pick_out(self):
        d = QFileDialog.getExistingDirectory(self, tr("Cartella dei risultati"), self.out.text() or _out_base())
        if d:
            self.out.setText(d)

    # ------------------------------------------------------------------ collegamenti
    def _add_conn(self):
        fns, _ = QFileDialog.getOpenFileNames(self, tr("Scansioni di collegamento"), os.path.expanduser("~"), "LAS (*.las)")
        for fn in fns:
            r = self.tc.rowCount()
            self.tc.insertRow(r)
            self.tc.setItem(r, 0, QTableWidgetItem(fn))
            self._check_crs(fn)
            self.tc.setItem(r, 1, QTableWidgetItem(os.path.splitext(os.path.basename(fn))[0]))
            cb = QComboBox()
            for k, t in MODES:
                cb.addItem(tr(t), k)
            self.tc.setCellWidget(r, 2, cb)
            for c, rng in ((3, 180.0), (4, 500.0), (5, 500.0), (6, 100.0)):
                sp = QDoubleSpinBox()
                sp.setRange(-rng, rng)
                sp.setDecimals(2)
                self.tc.setCellWidget(r, c, sp)
            self.tc.setItem(r, 7, QTableWidgetItem(""))

    def _del_conn(self):
        rows = sorted({i.row() for i in self.tc.selectedIndexes()}, reverse=True) or \
            ([self.tc.currentRow()] if self.tc.currentRow() >= 0 else [])
        for r in rows:
            self.tc.removeRow(r)

    def _conns(self):
        out = []
        for r in range(self.tc.rowCount()):
            out.append(dict(las=self.tc.item(r, 0).text(), label=self.tc.item(r, 1).text(),
                            mode=self.tc.cellWidget(r, 2).currentData(),
                            rot=self.tc.cellWidget(r, 3).value(), de=self.tc.cellWidget(r, 4).value(),
                            dn=self.tc.cellWidget(r, 5).value(), dz=self.tc.cellWidget(r, 6).value(),
                            perno=self.tc.item(r, 7).text() if self.tc.item(r, 7) else ""))
        return out

    def _parts(self):
        out = []
        for r in range(self.tp.rowCount()):
            d = self._row(r)
            if d.pop("use"):
                d["label"] = d["label"].strip() or "?"
                d["title"] = d["title"].strip()
                d["las"] = d["las"].strip()
                out.append(d)
        return out

    def _progress(self, m):
        self.msg.setText(m)
        QApplication.processEvents()

    def _preview(self):
        """Calcola la posizione delle parti nuove (aggancio, monconi, perno, manuale) e dei collegamenti, nell'ordine
        della tabella; scrive in tabella i valori esatti (posizione 'Manuale') e mostra i contorni sulla mappa."""
        from .smg_insieme import part_info, las_read, place_connection, outline_layer
        import numpy as np
        parts = self._parts()
        movable = [d for d in parts if not d.get("group") and d.get("mode") not in (None, "gps")]
        if not parts or (self.tc.rowCount() == 0 and not movable):
            QMessageBox.information(self, tr(TITLE), tr("Spunta almeno una parte; l'anteprima serve per le parti nuove con una "
                                    "posizione da calcolare o per le scansioni di collegamento."))
            return
        if not self._confirm_crs(parts, self._conns()):
            return
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            root = QgsProject.instance().layerTreeRoot()
            old = root.findGroup("Anteprima rilievo d'insieme")
            if old is not None:
                for n in old.findLayers():
                    QgsProject.instance().removeMapLayer(n.layerId())
                root.removeChildNode(old)
            grp = root.insertGroup(0, "Anteprima rilievo d'insieme")
            lines, tg = [], []

            def show(x, name):
                lyr = outline_layer(x, "%s (anteprima)" % name, self.crs.crs(), "255,140,0,80", "200,90,0")
                if lyr is not None:
                    QgsProject.instance().addMapLayer(lyr, False)
                    grp.addLayer(lyr)
                    _KEEP.append(lyr)

            rows = [r for r in range(self.tp.rowCount()) if self._row(r)["use"]]
            for r in rows:
                d = self._row(r)
                las = d["las"] or (part_info(d["group"], PREFIX)["las"] if d["group"] else "")
                if not las or not os.path.exists(las):
                    raise RuntimeError(tr("Manca il file LAS della parte %s.") % d["label"])
                self._progress(tr("Lettura %s...") % os.path.basename(las))
                L = las_read(las)
                if not d["group"] and d.get("mode") not in (None, "gps"):
                    mode = d["mode"]
                    if mode in ("aggancia", "monconi") and not tg:
                        mode = "manuale"
                    targets = np.vstack(tg) if tg else None
                    self._progress(tr("Posizione della parte %s...") % d["label"])
                    x, how, vals = place_connection(L, dict(d, mode=mode), targets, progress=self._progress)
                    lines.append(tr("Parte %s: %s") % (d["label"], how))
                    self.tp.cellWidget(r, 6).setCurrentIndex(self.tp.cellWidget(r, 6).findData("manuale"))
                    for col, val in zip((7, 8, 9, 10), vals):
                        self.tp.cellWidget(r, col).setValue(val)
                    show(x, d["title"] or d["label"])
                else:
                    x = L["xyz"]
                tg.append(x[:: max(1, len(x) // 800000)])
            for r, c in enumerate(self._conns()):
                self._progress(tr("Posizione di %s...") % os.path.basename(c["las"]))
                L = las_read(c["las"])
                x, how, vals = place_connection(L, c, np.vstack(tg) if tg else None, progress=self._progress)
                tg.append(x[:: max(1, len(x) // 400000)])
                lines.append("%s: %s" % (c["label"], how))
                if c["mode"] != "gps":                      # da qui in poi i valori sono esatti
                    self.tc.cellWidget(r, 2).setCurrentIndex(self.tc.cellWidget(r, 2).findData("manuale"))
                    for col, val in zip((3, 4, 5, 6), vals):
                        self.tc.cellWidget(r, col).setValue(val)
                show(x, c["label"])
            self.msg.setText(tr("Anteprima pronta (gruppo 'Anteprima rilievo d'insieme' sulla mappa). I valori in tabella "
                             "sono ora quelli esatti (posizione 'Manuale').\n") + "\n".join(lines) +
                             tr("\nSe la posizione va bene premi 'Crea'; altrimenti correggi i valori e ripeti."))
        except Exception as e:
            self.msg.setText(tr("Anteprima non riuscita: %s") % e)
        finally:
            QApplication.restoreOverrideCursor()

    # ------------------------------------------------------------------ esecuzione
    def _run(self):
        from .smg_insieme import build_all
        parts = self._parts()
        if len(parts) < 1:
            QMessageBox.information(self, tr(TITLE), tr("Spunta almeno una parte."))
            return
        name = self.name.text().strip() or tr("Rilievo d'insieme")
        out = self.out.text().strip() or os.path.join(_out_base(), slug(name))
        st = QgsSettings()
        st.setValue(SK + "ins_name", name)
        st.setValue(SK + "ins_out", self.out.text().strip())
        meta = dict(group=st.value(SK + "group", tr("Gruppo speleologico")), logo=st.value(SK + "logo", ""),
                    oggetto=tr("Pianta d'insieme - Profili - Sezioni"))
        info = []
        if st.value(SK + "authors", ""):
            info.append(tr("Rilevatori: %s - Elaborazione grafica: %s") % (st.value(SK + "authors", ""), st.value(SK + "drafter", "")))
        part_defaults = dict(authors=st.value(SK + "authors", ""), group=meta["group"], logo=meta["logo"],
                             drafter=st.value(SK + "drafter", ""), instruments=st.value(SK + "instruments", tr("Scansione LiDAR")),
                             grade=st.value(SK + "grade", ""), basemap=st.value(SK + "terrain_base", "esri"))
        cfg = dict(name=name, out_dir=out, allow_online=self.c_online.isChecked(), crs=self.crs.crs(), prefix=PREFIX, parts=parts, connections=self._conns(),
                   part_defaults=part_defaults, level_parts=self.lv_parts.text().strip(),
                   level_z=(self.lv_z.text().strip().replace(",", ".") or None),
                   pdf=self.c_pdf.isChecked(), grid=self.c_grid.isChecked(), las=self.c_las.isChecked(), viewer3d=self.c_3d.isChecked(),
                   meta=meta, info_extra=info)
        if not self._confirm_crs(parts, cfg["connections"]):
            return
        cfg["crs_confirmed"] = True
        self.c_online.setChecked(False)
        self.b_run.setEnabled(False)
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            res = build_all(cfg, progress=self._progress)
            _KEEP.extend(res.get("keep", []))
            lines = [tr("Rilievo d'insieme creato in %s") % res["out_dir"]]
            for k, t in (("pdf", tr("Tavole PDF")), ("las", tr("LAS d'insieme")), ("viewer3d", tr("Vista 3D"))):
                if res.get(k):
                    lines.append("%s: %s" % (t, os.path.basename(res[k])))
            for c in res.get("connections", []):
                lines.append("%s: %s" % (os.path.basename(c["las"]), c["how"]))
            if res.get("tour_length"):
                lines.append(tr("Giro 3D: %.0f m") % res["tour_length"])
            if res.get("warnings"):
                lines += [tr('Avvisi da verificare:')] + res["warnings"]
            self.msg.setText("\n".join(lines))
            QMessageBox.information(self, tr(TITLE), "\n".join(lines))
        except Exception as e:
            self.msg.setText(tr("Errore: %s") % e)
            QMessageBox.warning(self, tr(TITLE), "%s\n\n%s" % (e, traceback.format_exc()[-1500:]))
        finally:
            QApplication.restoreOverrideCursor()
            self.b_run.setEnabled(True)
