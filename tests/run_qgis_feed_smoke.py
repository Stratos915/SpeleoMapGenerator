"""Load migration XML through native QGIS repository parsing via local file reply.

Run with QGIS Python, offscreen, in a disposable profile. No GitHub network
request is made: the test verifies the parser and metadata, not asset hosting.
"""
import os
from pathlib import Path
import sys
import tempfile

from qgis.core import QgsApplication, Qgis
from qgis.PyQt.QtCore import QEventLoop, QTimer, QUrl
from qgis.PyQt.QtNetwork import QNetworkAccessManager, QNetworkRequest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.verify_distribution import LEGACY_URL, PINNED_URL, RELEASE_URL, rewrite_feed

profile = tempfile.TemporaryDirectory(prefix="smg-feed-test-")
app = QgsApplication([], False, profile.name)
app.initQgis()
sys.path.insert(0, str(Path(QgsApplication.pkgDataPath()) / "python"))
from pyplugin_installer import installer_data as data

feed = (ROOT / "plugins.xml").read_bytes()
manager = QNetworkAccessManager()

def parse(label, payload):
    p = Path(profile.name) / f"{label}.xml"
    p.write_bytes(payload)
    repos = data.Repositories()
    repos.mRepositories[label] = {"url": "https://example.invalid/plugins.xml", "state": repos.STATE_LOADING}
    reply = manager.get(QNetworkRequest(QUrl.fromLocalFile(str(p))))
    reply.setProperty("reposName", label)
    reply.finished.connect(repos.xmlDownloaded)
    loop = QEventLoop()
    repos.repositoryFetched.connect(loop.quit)
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(5000)
    loop.exec()
    timer.stop()
    assert repos.mRepositories[label]["state"] == repos.STATE_LOADED, label
    entries = data.plugins.repoCache[label]
    assert len(entries) == 1
    entry = dict(entries[0])
    entry.pop("zip_repository")
    return entry

original = parse("original", rewrite_feed(feed, LEGACY_URL))
for label, url in (("pinned", PINNED_URL), ("release", RELEASE_URL)):
    p = parse(label, rewrite_feed(feed, url))
    assert p["id"] == "SpeleoMapGenerator"
    assert p["plugin_id"] == "1"
    assert p["version_available"] == "1.1"
    assert not p["experimental"] and p["version_available_experimental"] == ""
    assert p["download_url"] == p["download_url_stable"] == url
    diff = {k for k in p if p[k] != original[k]}
    assert diff == {"download_url", "download_url_stable"}, diff
    print(f"PASS {label}: identical stable plugin metadata, changed only URL", flush=True)

print("Native repository parser:", Qgis.version(), flush=True)
app.exitQgis()
