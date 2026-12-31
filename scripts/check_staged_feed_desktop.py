"""Native install of the exact legacy stable package through the staged GitHub feed.
Run only in a clean disposable QGIS desktop profile. No data uploads or survey processing.
"""
import json
import hashlib
import os
from pathlib import Path
import re
import sys
import traceback
import zipfile

from qgis.core import QgsApplication, QgsSettings, Qgis
from qgis.PyQt.QtCore import QEventLoop, QTimer
from qgis.PyQt.QtWidgets import QApplication
from qgis import utils as qutils

sys.path.insert(0, "/src/scripts")
from desktop_profile_guard import validate_profile
from verify_distribution import verify_stable, STABLE_SHA256, RELEASE_URL

NAME = "SpeleoMapGenerator"
LABEL = "SMG staged validation"
report = {"mode": "native desktop repository install", "qgis": Qgis.version(),
          "checks": [], "passed": False}
safe = False

def check(ok, label):
    if not ok:
        raise AssertionError(label)
    print("PASS", label, flush=True)
    report["checks"].append(label)

def run():
    global safe
    from pyplugin_installer import installer_data as data, instance
    root = validate_profile(QgsApplication.qgisSettingsDirPath(), data.HOME_PLUGIN_PATH,
                            os.environ["SMG_DESKTOP_PROFILES_ROOT"],
                            os.environ["SMG_DESKTOP_PROFILE_NAME"])
    safe = True
    install = root / "python" / "plugins" / NAME
    check(not install.exists() and NAME not in qutils.active_plugins, "fresh isolated profile")
    stable = Path(os.environ["SMG_STABLE_ZIP"])
    check(verify_stable(stable), "exact stable archive verified")
    report["zip_sha256"] = hashlib.sha256(stable.read_bytes()).hexdigest()
    feed = os.environ["SMG_FEED_URL"]
    check(bool(re.fullmatch(r"https://raw\.githubusercontent\.com/Stratos915/SpeleoMapGenerator/[a-f0-9]{40}/plugins\.xml", feed)), "immutable staged feed URL")
    settings = QgsSettings()
    settings.beginGroup(data.reposGroup)
    for existing in settings.childGroups():
        settings.setValue(existing + "/enabled", False)
    settings.setValue(data.officialRepo[0] + "/url", data.officialRepo[1])
    settings.setValue(data.officialRepo[0] + "/enabled", False)
    settings.setValue(LABEL + "/url", feed)
    settings.setValue(LABEL + "/enabled", True)
    settings.endGroup()
    settings.setValue("/app/checkPluginUpdates", False)
    installer = instance()
    data.repositories.load()
    data.plugins.clearRepoCache()
    check(list(data.repositories.allEnabled()) == [LABEL], "only staged repo enabled")
    loop = QEventLoop()
    data.repositories.repositoryFetched.connect(loop.quit)
    QTimer.singleShot(45000, loop.quit)
    data.repositories.requestFetching(LABEL)
    if data.repositories.all()[LABEL]["state"] == data.repositories.STATE_LOADING:
        loop.exec_()
    repo = data.repositories.all()[LABEL]
    check(repo["state"] == data.repositories.STATE_LOADED, "QGIS fetched and parsed staged HTTPS feed: " + str(repo.get("error", "")))
    entries = data.plugins.repoCache[LABEL]
    check(len(entries) == 1, "one available plugin")
    entry = entries[0]
    check(entry["id"] == NAME and entry["plugin_id"] == "1" and entry["version_available"] == "1.1"
          and not entry["experimental"] and entry["download_url_stable"] == RELEASE_URL,
          "QGIS offers only stable 1.1 from the verified Release")
    data.plugins.getAllInstalled()
    data.plugins.rebuild()
    check(data.plugins.all()[NAME]["version_available"] == "1.1", "native plugin manager sees 1.1")
    installer.installPlugin(NAME, quiet=True, stable=True)
    check(install.is_dir(), "native repository installer extracted the plugin")
    with zipfile.ZipFile(stable) as z:
        expected = {p[len(NAME)+1:]: z.read(p) for p in z.namelist() if not p.endswith("/")}
    actual = {p.relative_to(install).as_posix():p.read_bytes() for p in install.rglob("*")
              if p.is_file() and "__pycache__" not in p.parts}
    check(actual == expected, "installed files are byte-identical to stable 1.1 ZIP")
    check(NAME in qutils.active_plugins and settings.value("/PythonPlugins/" + NAME, False, type=bool),
          "native plugin manager enabled stable package")
    check(qutils.pluginMetadata(NAME, "version") == "1.1", "installed QGIS metadata version 1.1")
    check(Path(sys.modules[NAME].__file__).resolve().parent == install.resolve(), "import from isolated installed package")
    check(qutils.unloadPlugin(NAME) and NAME not in qutils.active_plugins, "stable plugin unloaded")
    report["feed_url"] = feed
    report["passed"] = True

def finish():
    try:
        run()
    except Exception:
        report["error"] = traceback.format_exc()
        print(report["error"], flush=True)
    finally:
        Path(os.environ["SMG_RESULT"]).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if safe:
            QApplication.quit()

QTimer.singleShot(200, finish)
