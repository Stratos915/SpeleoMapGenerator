"""Run inside actual desktop QGIS with --code and a disposable --profiles-path.

Set SMG_CANDIDATE_ZIP and SMG_TEST_RESULT to absolute paths. Never run this
against a profile containing an existing SpeleoMapGenerator installation.
The script installs the exact ZIP through QGIS's native installer, opens each
menu dialog, unloads and starts the plugin again.
"""
import configparser
import hashlib
import json
import os
from pathlib import Path
import traceback
import zipfile
import sys
import importlib.util

from qgis.core import QgsApplication, QgsSettingsTree, Qgis
from qgis.PyQt.QtCore import QTimer
from qgis.PyQt.QtWidgets import QApplication, QDialog, QMainWindow, QTabWidget, QInputDialog, QMessageBox
from unittest.mock import patch
from qgis import utils as qutils

NAME = "SpeleoMapGenerator"
ZIP = Path(os.environ["SMG_CANDIDATE_ZIP"]).resolve()
with zipfile.ZipFile(ZIP) as archive:
    expected = configparser.ConfigParser(interpolation=None)
    expected.read_string(archive.read("SpeleoMapGenerator/metadata.txt").decode("utf-8"))
    EXPECTED_VERSION = expected["general"]["version"]
RESULT = Path(os.environ["SMG_TEST_RESULT"]).resolve()
PROFILE = os.environ.get("SMG_HEADLESS_PROFILE")
report = {"mode": "PyQGIS with Qt menu fixture" if PROFILE else "desktop QGIS", "zip_sha256": hashlib.sha256(ZIP.read_bytes()).hexdigest(),
          "qgis": Qgis.version(), "checks": []}


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    report["checks"].append(message)
    print("PASS " + message, flush=True)


def open_modal(action, expected_class, expected_tab=None, expected_button=None):
    observed = []

    def dismiss():
        dialogs = [w for w in QApplication.topLevelWidgets()
                   if isinstance(w, QDialog) and w.isVisible()]
        for dialog in dialogs:
            if dialog.__class__.__name__ == expected_class:
                if getattr(dialog, "c_online", None) is None or dialog.c_online.isChecked():
                    observed.append(False)
                else:
                    tabs = dialog.findChild(QTabWidget)
                    if expected_tab is not None and (tabs is None or tabs.tabText(0) != expected_tab):
                        observed.append(False)
                    elif expected_button is not None and getattr(dialog, "b_run", None).text() != expected_button:
                        observed.append(False)
                    else:
                        observed.append(dialog.windowTitle())
                dialog.reject()
                return
        if QApplication.activeModalWidget() is not None:
            QApplication.activeModalWidget().reject()

    QTimer.singleShot(250, dismiss)
    action.trigger()
    check(bool(observed) and isinstance(observed[0], str), f"{expected_class} opened with online consent off")
    return observed[0]


class MenuFixture:
    """Real Qt main window/menu; only the iface boundary is simulated."""
    def __init__(self):
        self.window = QMainWindow()
        self.menu = self.window.menuBar().addMenu("Plugins")
        self.window.show()

    def mainWindow(self):
        return self.window

    def addPluginToMenu(self, menu, action):
        self.menu.addAction(action)

    def removePluginMenu(self, menu, action):
        self.menu.removeAction(action)


def run():
    if PROFILE:
        plugins_path = Path(PROFILE) / "python" / "plugins"
        plugins_path.mkdir(parents=True, exist_ok=True)
        check(not (plugins_path / NAME).exists(), "fresh PyQGIS test profile")
        # Use the same shipped unzip helper as desktop Install from ZIP.
        helper_path = Path(QgsApplication.pkgDataPath()) / "python/pyplugin_installer/unzip.py"
        spec = importlib.util.spec_from_file_location("qgis_native_zip_helper", helper_path)
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        helper.unzip(str(ZIP), str(plugins_path))
        qutils.iface = MenuFixture()
        qutils.plugin_paths = [str(plugins_path)]
        sys.path.insert(0, str(plugins_path))
        qutils.updateAvailablePlugins()
        check(NAME in qutils.available_plugins, "native QGIS plugin discovery")
        check(qutils.pluginMetadata(NAME, "version") == EXPECTED_VERSION, "QGIS metadata parsed")
    else:
        from pyplugin_installer import instance
        from pyplugin_installer.installer_data import HOME_PLUGIN_PATH
        plugins_path = Path(HOME_PLUGIN_PATH)
        check(not (plugins_path / NAME).exists(), "fresh QGIS profile has no previous plugin")
        QgsSettingsTree.node("plugin-manager").childSetting("automatically-check-for-updates").setValue(False)
        instance().installFromZipFile(str(ZIP))
    install_dir = plugins_path / NAME
    check(install_dir.is_dir(), "QGIS ZIP extraction created plugin")
    with zipfile.ZipFile(ZIP) as z:
        check(all((plugins_path / name).read_bytes() == z.read(name)
                  for name in z.namelist()), "installed files equal exact ZIP")
    if NAME not in qutils.active_plugins:
        check(qutils.loadPlugin(NAME) and qutils.startPlugin(NAME), "load/start")
    check(NAME in qutils.active_plugins, "plugin enabled")
    if PROFILE:
        check(len(qutils.iface.menu.actions()) == 4, "four actions registered in real Qt menu")
    plugin = qutils.plugins[NAME]
    import SpeleoMapGenerator
    from SpeleoMapGenerator.smg_version import VERSION
    check(Path(SpeleoMapGenerator.__file__).resolve().is_relative_to(install_dir),
          "runtime imports installed plugin, not source checkout")
    check(VERSION == EXPECTED_VERSION, "runtime version " + EXPECTED_VERSION)
    check(plugin.action_lang is not None, "language selector action exists")
    check(all(a is not None and not a.icon().isNull() for a in
              (plugin.action, plugin.action_ins, plugin.action_tr)), "three menu actions with valid icons")
    check(EXPECTED_VERSION in open_modal(plugin.action, "SpeleoMapDialog"), "main dialog shows candidate version")
    open_modal(plugin.action_ins, "InsiemeDialog")
    plugin.action_tr.trigger()
    QApplication.processEvents()
    check(plugin.dlg_tr is not None and plugin.dlg_tr.isVisible() and not plugin.dlg_tr.c_online.isChecked(), "TracceDialog opened non-modally")
    from SpeleoMapGenerator.smg_i18n import language, SETTINGS_KEY
    from qgis.core import QgsSettings
    check(language() == "it" and plugin.action.text() == "Genera mappa della grotta", "Italian default menu")
    original_dialog = plugin.dlg_tr
    # Cancel must preserve language and the live dialog. Switch through actual QAction.
    with patch.object(QInputDialog, "getItem", return_value=("English", False)):
        plugin.action_lang.trigger()
    check(language() == "it" and plugin.dlg_tr is original_dialog, "cancel language choice preserves current dialog")
    with patch.object(QInputDialog, "getItem", return_value=("English", True)), patch.object(QMessageBox, "question", return_value=QMessageBox.No):
        plugin.action_lang.trigger()
    check(language() == "it" and plugin.dlg_tr is original_dialog, "declining dialog close preserves current dialog")
    with patch.object(QInputDialog, "getItem", return_value=("English", True)), patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
        plugin.action_lang.trigger()
    check(language() == "en" and QgsSettings().value(SETTINGS_KEY) == "en" and plugin.dlg_tr is None, "English choice persists and closes old modeless dialog")
    check(plugin.action.text() == "Generate Cave Map" and "Combined survey" in plugin.action_ins.text() and "Custom sections" in plugin.action_tr.text(), "all English workflow menus")
    check("plan, profile and sections" in open_modal(plugin.action, "SpeleoMapDialog", expected_tab="Survey"), "English main dialog and tabs")
    check("Combined survey" in open_modal(plugin.action_ins, "InsiemeDialog", expected_button="Create combined survey"), "English combined dialog")
    plugin.action_tr.trigger()
    QApplication.processEvents()
    check(plugin.dlg_tr.b_run.text() == "Create plan, sections and profiles" and not plugin.dlg_tr.c_online.isChecked(), "English trace dialog and consent default")
    plugin.dlg_tr.b_run.setEnabled(False)
    check(not plugin.apply_language("it") and language() == "en", "language cannot change during processing")
    plugin.dlg_tr.b_run.setEnabled(True)
    check(qutils.unloadPlugin(NAME) and NAME not in qutils.active_plugins,
          "plugin unloaded")
    check(plugin.dlg_tr is None and all(a is None for a in
          (plugin.action, plugin.action_ins, plugin.action_tr, plugin.action_lang)), "unload removed dialog and actions")
    if PROFILE:
        check(len(qutils.iface.menu.actions()) == 0, "real Qt menu has no stale actions")
    check(qutils.loadPlugin(NAME) and qutils.startPlugin(NAME)
          and NAME in qutils.active_plugins, "plugin re-enabled")
    restarted = qutils.plugins[NAME]
    # QGIS unloadPlugin removes package modules; get the freshly imported state.
    from SpeleoMapGenerator.smg_i18n import language, SETTINGS_KEY
    check(language() == "en" and restarted.action.text() == "Generate Cave Map", "English selection survives plugin reload")
    with patch.object(QInputDialog, "getItem", return_value=("Italiano", True)):
        restarted.action_lang.trigger()
    check(language() == "it" and QgsSettings().value(SETTINGS_KEY) == "it", "switch back to Italian")
    open_modal(restarted.action, "SpeleoMapDialog", expected_tab="Rilievo")
    check(qutils.unloadPlugin(NAME), "second unload succeeded")
    if PROFILE:
        check(len(qutils.iface.menu.actions()) == 0, "no actions after second unload")


def finish():
    try:
        run()
        report["passed"] = True
    except Exception:
        report["passed"] = False
        report["error"] = traceback.format_exc()
        print(report["error"], flush=True)
    finally:
        RESULT.write_text(json.dumps(report, indent=2), encoding="utf-8")
        QApplication.quit()


if PROFILE:
    if Path(PROFILE).exists():
        raise RuntimeError("SMG_HEADLESS_PROFILE must be a new directory")
    Path(PROFILE).mkdir(parents=True)
    app = QgsApplication([], True, PROFILE)
    app.initQgis()
    # Fail loudly instead of opening a modal error dialog during automated checks.
    def raise_qgis_exception(exc_type, value, tb, *args, **kwargs):
        raise value.with_traceback(tb)
    qutils.showException = raise_qgis_exception
    QTimer.singleShot(200, finish)
    app.exec_()
    sys.exit(0 if report.get("passed") else 1)
else:
    QTimer.singleShot(200, finish)
