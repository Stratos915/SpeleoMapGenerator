"""Run inside actual desktop QGIS with --code and a disposable --profiles-path.

Use scripts/run_desktop_validation.sh to set the required ZIP, checksum,
report path and disposable profile identity. Desktop installation is refused
if the actual settings/plugins paths differ from the requested isolated profile.
The script installs the exact ZIP through QGIS's native installer, opens each
menu dialog, unloads and starts the plugin again.
"""
import configparser
import hashlib
import json
import os
import platform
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

SCRIPT_PATH = Path(os.environ.get("SMG_LIFECYCLE_SCRIPT") or globals().get("__file__", "")).resolve()
sys.path.insert(0, str(SCRIPT_PATH.parent))
from desktop_profile_guard import validate_profile

NAME = "SpeleoMapGenerator"
ZIP = Path(os.environ["SMG_CANDIDATE_ZIP"]).resolve()
with zipfile.ZipFile(ZIP) as archive:
    expected = configparser.ConfigParser(interpolation=None)
    expected.read_string(archive.read("SpeleoMapGenerator/metadata.txt").decode("utf-8"))
    EXPECTED_VERSION = expected["general"]["version"]
RESULT = Path(os.environ["SMG_TEST_RESULT"]).resolve()
PROFILE = os.environ.get("SMG_HEADLESS_PROFILE")
report = {"mode": "PyQGIS with Qt menu fixture" if PROFILE else "desktop QGIS", "zip_sha256": hashlib.sha256(ZIP.read_bytes()).hexdigest(),
          "qgis": Qgis.version(), "os": platform.system(), "machine": platform.machine(), "checks": []}
desktop_safe = False


def verify_desktop_profile():
    """Never install into, clear or close an ordinary profile."""
    from pyplugin_installer.installer_data import HOME_PLUGIN_PATH
    expected = validate_profile(QgsApplication.qgisSettingsDirPath(), HOME_PLUGIN_PATH,
                                os.environ.get("SMG_DESKTOP_PROFILES_ROOT"),
                                os.environ.get("SMG_DESKTOP_PROFILE_NAME"))
    check(not (expected / "python" / "plugins" / NAME).exists(),
          "fresh desktop profile contains no previous candidate")
    check(report["zip_sha256"] == os.environ.get("SMG_EXPECTED_ZIP_SHA256"),
          "exact expected ZIP SHA-256 confirmed in QGIS")
    return expected


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    report["checks"].append(message)
    print("PASS " + message, flush=True)


def open_modal(action, expected_class, expected_tab=None, expected_button=None):
    observed = []
    filter_checks = []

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
                if EXPECTED_VERSION == "1.2.5" and expected_class == "SpeleoMapDialog":
                    widget = getattr(dialog, "section_filter", None)
                    if widget is None:
                        filter_checks.append(False)
                    else:
                        enabled = widget.isChecked()
                        widget.setChecked(False)
                        disabled = not widget.isChecked()
                        widget.setChecked(True)
                        filter_checks.append(enabled and disabled and widget.isChecked())
                dialog.reject()
                return
        if QApplication.activeModalWidget() is not None:
            QApplication.activeModalWidget().reject()

    QTimer.singleShot(250, dismiss)
    action.trigger()
    check(bool(observed) and isinstance(observed[0], str), f"{expected_class} opened with online consent off")
    if EXPECTED_VERSION == "1.2.5" and expected_class == "SpeleoMapDialog":
        check(filter_checks == [True], "automatic section filter defaults on and can be disabled")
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
    # Record the actual versions supplied by this QGIS Python environment.
    # Import success alone is insufficient for cross-platform publication
    # claims, so the values are retained in the machine-readable result.
    import numpy
    import scipy
    report["runtime_dependencies"] = {
        "numpy": numpy.__version__, "scipy": scipy.__version__}
    check(bool(numpy.__version__) and bool(scipy.__version__),
          "NumPy and SciPy runtime dependencies import with recorded versions")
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
        check(desktop_safe, "desktop profile isolation verified before native installer")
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
    actual_runtime = Path(SpeleoMapGenerator.__file__).resolve()
    expected_runtime = (install_dir / "__init__.py").resolve()
    report["runtime_import"] = {"matches_installed": actual_runtime == expected_runtime}
    check(actual_runtime == expected_runtime,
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
    if os.environ.get("SMG_SYNTHETIC_OUTPUT_DIR"):
        run_synthetic()
        if EXPECTED_VERSION == "1.2.5":
            run_section_selection_checks(install_dir)
    check(qutils.unloadPlugin(NAME), "second unload succeeded")
    if PROFILE:
        check(len(qutils.iface.menu.actions()) == 0, "no actions after second unload")


def run_synthetic():
    """Validate output from the installed package, not the source checkout."""
    from qgis.core import (QgsProject, QgsCoordinateReferenceSystem, QgsVectorLayer,
                           QgsFeature, QgsGeometry, QgsPointXY, QgsPrintLayout)
    from osgeo import ogr
    from SpeleoMapGenerator.speleomap_engine import generate

    examples = SCRIPT_PATH.parent.parent / "examples"
    sys.path.insert(0, str(examples))
    from generate_synthetic_example import generate as generate_inputs

    folder = Path(os.environ["SMG_SYNTHETIC_OUTPUT_DIR"]).resolve()
    check(not folder.exists(), "fresh synthetic output directory")
    folder.mkdir()
    las, _ = generate_inputs(folder / "inputs")
    crs = QgsCoordinateReferenceSystem("EPSG:32633")
    axis = QgsVectorLayer("LineString?crs=EPSG:32633", "Synthetic axis", "memory")
    feature = QgsFeature()
    feature.setGeometry(QgsGeometry.fromPolylineXY([
        QgsPointXY(500000, 4800000), QgsPointXY(500010.3, 4800000)]))
    axis.dataProvider().addFeatures([feature])
    axis.updateExtents()
    project = QgsProject.instance()
    project.addMapLayer(axis)
    result = generate(dict(las_path=str(las), crs=crs, crs_confirmed=True,
        cave_name="Synthetic test", location="Fictional", authors="Synthetic",
        station_step=2, grid=True, section_step=2, section_thickness=.3,
        profile_halfwidth=.4, out_dir=str(folder / "outputs"), axis_layer=axis,
        terrain=dict(enable=False, allow_online=False), viewer3d=True))
    check(result["n_points"] == 16974 and abs(result["length"] - 10.3) < 1e-6,
          "synthetic input 16,974 points and 10.30 m plan axis")
    check(abs(result["depth"] - 2.04) < .04 and result["sections"] == 5,
          "synthetic depth approximately 2.04 m and five sections")
    check(result["pages"] == 4 and Path(result["pdf"]).read_bytes().startswith(b"%PDF-"),
          "four PDF layout pages and PDF signature")
    for dxf in result["dxf"]:
        ds = ogr.Open(dxf)
        check(ds is not None and ds.GetLayer().GetFeatureCount() > 0,
              "editable DXF reopens with features: " + Path(dxf).name)
        ds = None
    viewer = folder / "outputs" / "Synthetic_test_3d.html"
    check(bool(result.get("viewer3d")) and viewer.is_file(), "3D HTML export created")
    with viewer.open(encoding="utf-8") as handle:
        html = handle.read()
    check("POS_B64" in html and "COL_B64" in html,
          "standalone HTML includes embedded synthetic point data (WebGL not tested)")
    restored = QgsProject()
    check(bool(result["qgz"]) and restored.read(result["qgz"]),
          "exported QGIS project reopens")
    layers = list(restored.mapLayers().values())
    check(bool(layers) and all(layer.isValid() for layer in layers),
          "all exported QGIS project layers valid")
    check(all(layer.providerType() != "wms" for layer in layers),
          "no remote WMS provider in offline project")
    layer_count = len(layers)
    restored.clear()
    report["synthetic"] = {
        "points": result["n_points"], "plan_axis_m": result["length"],
        "observed_depth_m": result["depth"], "sections": result["sections"],
        "pages": result["pages"], "qgz_layers": layer_count,
        "warnings": result.get("warnings", [])
    }
    project.clear()
    project.setDirty(False)


def run_section_selection_checks(install_dir):
    """Exercise 1.2.5-specific tests on the installed package in real QGIS."""
    import unittest
    from qgis.core import QgsProject
    tests = SCRIPT_PATH.parent.parent / "tests"
    previous_path = sys.path[:]
    try:
        sys.path.insert(0, str(tests))
        import test_section_selection as unit
        import run_qgis_sections_smoke as smoke
    finally:
        sys.path[:] = previous_path
    engine = sys.modules[smoke.generate.__module__]
    check(Path(engine.__file__).resolve().parent == install_dir.resolve(),
          "section smoke test uses installed candidate engine")
    suite = unittest.defaultTestLoader.loadTestsFromModule(unit)
    summary = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
    check(summary.wasSuccessful() and summary.testsRun == 10,
          "ten 1.2.5 isolation regression cases")
    folder = Path(os.environ["SMG_SYNTHETIC_OUTPUT_DIR"]) / "section_selection"
    folder.mkdir()
    smoke.run(folder)
    check(True, "section isolation, opt-out, manual override, audit totals and invariant metrics")
    QgsProject.instance().clear()
    QgsProject.instance().setDirty(False)


def finish():
    global desktop_safe
    try:
        if not PROFILE:
            verify_desktop_profile()
            desktop_safe = True
        run()
        report["passed"] = True
    except Exception:
        report["passed"] = False
        report["error"] = traceback.format_exc()
        print(report["error"], flush=True)
    finally:
        RESULT.write_text(json.dumps(report, indent=2), encoding="utf-8")
        if PROFILE or desktop_safe:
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
