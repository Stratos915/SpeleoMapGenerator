from qgis.PyQt.QtWidgets import QAction, QInputDialog, QMessageBox
from qgis.core import QgsSettings
from .smg_i18n import tr, set_language, language, LANGUAGES, SETTINGS_KEY
from qgis.PyQt.QtGui import QIcon
import os

from .speleomap_dialog import SpeleoMapDialog

MENU = "SpeleoMap Generator"


class SpeleoMapPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.action_ins = None
        self.action_tr = None
        self.dlg_tr = None
        self.action_lang = None

    def initGui(self):
        saved = QgsSettings().value(SETTINGS_KEY, "it")
        set_language(saved if saved in LANGUAGES else "it")
        icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
        self.action = QAction(QIcon(icon_path), tr("Genera mappa della grotta"), self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addPluginToMenu(MENU, self.action)
        self.action_ins = QAction(QIcon(icon_path), tr("Rilievo d'insieme (piu' grotte e collegamenti)"), self.iface.mainWindow())
        self.action_ins.triggered.connect(self.run_insieme)
        self.iface.addPluginToMenu(MENU, self.action_ins)
        self.action_tr = QAction(QIcon(icon_path), tr("Sezioni e profili a scelta (tracce disegnate)"), self.iface.mainWindow())
        self.action_tr.triggered.connect(self.run_tracce)
        self.iface.addPluginToMenu(MENU, self.action_tr)

        self.action_lang = QAction(tr("Lingua interfaccia / Interface language…"), self.iface.mainWindow())
        self.action_lang.triggered.connect(self.choose_language)
        self.iface.addPluginToMenu(MENU, self.action_lang)

    def choose_language(self):
        # The modeless trace dialog may process events during generation.
        if self.dlg_tr is not None and not self.dlg_tr.b_run.isEnabled():
            return
        names = ["Italiano", "English"]
        chosen, ok = QInputDialog.getItem(self.iface.mainWindow(), tr("Lingua interfaccia"),
                                         tr("Scegli la lingua delle finestre del plugin."),
                                         names, LANGUAGES.index(language()), False)
        if not ok or chosen not in names:
            return
        target = LANGUAGES[names.index(chosen)]
        if target == language():
            return
        if self.dlg_tr is not None and self.dlg_tr.isVisible():
            if QMessageBox.question(self.iface.mainWindow(), tr("Lingua interfaccia"),
                                    tr("Il cambio lingua chiude le finestre del plugin. Continuare?"),
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
        self.apply_language(target)

    def apply_language(self, target):
        if self.dlg_tr is not None and not self.dlg_tr.b_run.isEnabled():
            return False
        set_language(target)
        QgsSettings().setValue(SETTINGS_KEY, target)
        if self.dlg_tr is not None:
            self.dlg_tr.close()
            self.dlg_tr.deleteLater()
            self.dlg_tr = None
        self.action.setText(tr("Genera mappa della grotta"))
        self.action_ins.setText(tr("Rilievo d'insieme (piu' grotte e collegamenti)"))
        self.action_tr.setText(tr("Sezioni e profili a scelta (tracce disegnate)"))
        self.action_lang.setText(tr("Lingua interfaccia / Interface language…"))
        return True

    def unload(self):
        if self.dlg_tr is not None:
            self.dlg_tr.close()
            self.dlg_tr.deleteLater()
            self.dlg_tr = None
        for a in (self.action, self.action_ins, self.action_tr, self.action_lang):
            if a:
                self.iface.removePluginMenu(MENU, a)
        self.action = self.action_ins = self.action_tr = self.action_lang = None

    def run(self):
        dlg = SpeleoMapDialog(self.iface)
        dlg.exec_()

    def run_insieme(self):
        from .smg_insieme_dialog import InsiemeDialog
        dlg = InsiemeDialog(self.iface)
        dlg.exec_()

    def run_tracce(self):
        # finestra non modale: resta aperta mentre si disegnano le tracce in QGIS
        from .smg_tracce_dialog import TracceDialog
        if self.dlg_tr is None:
            self.dlg_tr = TracceDialog(self.iface)
        self.dlg_tr._pick_defaults()
        self.dlg_tr.show()
        self.dlg_tr.raise_()
        self.dlg_tr.activateWindow()
