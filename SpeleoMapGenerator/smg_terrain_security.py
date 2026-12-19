"""Conservative terrain input and network boundaries, independent of QGIS."""
from .smg_i18n import tr
from pathlib import Path
import math
import os
import shutil
import stat
import tempfile
import unicodedata
import zipfile
from contextlib import contextmanager
from urllib.parse import urlsplit

MAX_MEMBERS = 4096
MAX_TIFFS = 512
MAX_MEMBER_BYTES = 2 * 1024**3
MAX_TOTAL_BYTES = 8 * 1024**3
MAX_DEM_PIXELS = 25_000_000
TIFF_SUFFIXES = {".tif", ".tiff"}
TIFF_MAGIC = {b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+"}


def require_online(allow_online):
    if allow_online is not True:
        raise PermissionError(tr("Servizi online non autorizzati per questo rilievo."))


def https_url(url, allow_online):
    require_online(allow_online)
    u = urlsplit(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password:
        raise ValueError(tr("Sono consentiti soltanto indirizzi HTTPS senza credenziali."))
    return url


def terrain_policy(options):
    """No saved preference or truthy string can authorize network disclosure."""
    t = dict(options or {})
    t["allow_online"] = t.get("allow_online") is True
    if not t["allow_online"]:
        t["basemap"] = ""
        t["catasto"] = False
        if t.get("dem") in ("tinitaly", "copernicus"):
            t["dem"] = "auto"  # local search only; no external fallback
    return t


def check_pixels(width, height, resolution):
    if not all(math.isfinite(x) and x > 0 for x in (width, height, resolution)):
        raise ValueError(tr("Dimensioni o risoluzione DEM non valide."))
    cols, rows = math.ceil(width / resolution), math.ceil(height / resolution)
    if cols * rows > MAX_DEM_PIXELS:
        raise ValueError(tr("DEM troppo esteso: ridurre il margine o la risoluzione."))
    return cols, rows


def protect_input(path, output):
    """Never use a selected original as an output (including hardlinks)."""
    src, dst = Path(path), Path(output)
    if src.resolve() == dst.resolve() or (dst.exists() and src.exists() and os.path.samefile(src, dst)):
        raise ValueError(tr("Il DEM originale non puo' essere sovrascritto."))


def _member_name(info):
    name = info.orig_filename
    if not name or "\\" in name or ":" in name or name.startswith("/") or any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError(tr("Nome non sicuro nello ZIP LiDAR."))
    pieces = name.rstrip("/").split("/")
    if any(p in ("", ".", "..") or p.endswith((" ", ".")) for p in pieces):
        raise ValueError(tr("Percorso non sicuro nello ZIP LiDAR."))
    mode = stat.S_IFMT(info.external_attr >> 16) if info.create_system == 3 else 0
    if mode not in (0, stat.S_IFREG, stat.S_IFDIR) or (mode == stat.S_IFDIR and not info.is_dir()):
        raise ValueError(tr("Link simbolici o file speciali non ammessi nello ZIP LiDAR."))
    return pieces


def is_tiff(path):
    p = Path(path)
    if p.suffix.lower() not in TIFF_SUFFIXES or p.is_symlink() or not p.is_file():
        return False
    with p.open("rb") as f:
        return f.read(4) in TIFF_MAGIC


def _preferred(items, name):
    dtm = [i for i in items if "dtm" in name(i).lower()]
    return dtm or [i for i in items if "dsm" not in name(i).lower()] or items


def _extract_tiffs(path, destination):
    """Inspect all members before extracting selected regular TIFFs. Never reuse
    a prior extraction or write an archive-controlled pathname."""
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_MEMBERS:
            raise ValueError(tr("Troppi elementi nello ZIP LiDAR."))
        seen, rasters = set(), []
        for info in infos:
            pieces = _member_name(info)
            key = unicodedata.normalize("NFC", "/".join(pieces)).casefold()
            if key in seen:
                raise ValueError(tr("Percorsi duplicati nello ZIP LiDAR."))
            seen.add(key)
            if info.is_dir() or Path(pieces[-1]).suffix.lower() not in TIFF_SUFFIXES:
                continue
            if info.flag_bits & 1 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise ValueError(tr("TIFF cifrato o compressione ZIP non supportata."))
            if not 4 <= info.file_size <= MAX_MEMBER_BYTES:
                raise ValueError(tr("Dimensione TIFF fuori dai limiti dello ZIP LiDAR."))
            rasters.append(info)
        if not rasters or len(rasters) > MAX_TIFFS:
            raise ValueError(tr("Nessun GeoTIFF valido o troppe tavole nello ZIP LiDAR."))
        selected = _preferred(rasters, lambda i: i.filename.rsplit("/", 1)[-1])
        total = sum(i.file_size for i in selected)
        if total > MAX_TOTAL_BYTES or total > shutil.disk_usage(destination).free:
            raise ValueError(tr("Spazio insufficiente o ZIP LiDAR oltre il limite di estrazione."))
        files = []
        for index, info in enumerate(selected):
            target = Path(destination) / ("%04d.tif" % index)
            written = 0
            with archive.open(info) as src, target.open("xb") as dst:
                magic = src.read(4)
                if magic not in TIFF_MAGIC:
                    raise ValueError(tr("Un file .tif nello ZIP non ha un'intestazione TIFF."))
                dst.write(magic)
                written = len(magic)
                while True:
                    block = src.read(1024 * 1024)
                    if not block:
                        break
                    written += len(block)
                    if written > info.file_size or written > MAX_MEMBER_BYTES:
                        raise ValueError(tr("Dimensione estratta superiore a quella ammessa."))
                    dst.write(block)
                if written != info.file_size:
                    raise ValueError(tr("TIFF troncato nello ZIP LiDAR."))
            files.append(str(target))
        return files


@contextmanager
def lidar_sources(source):
    """Only GeoTIFFs, no VRT/XML/sidecars; private extraction cleaned on failure."""
    if not source or not os.fspath(source).strip():
        raise ValueError(tr("Selezionare un archivio o una cartella LiDAR."))
    source = Path(source)
    if source.is_symlink() or not source.exists():
        raise ValueError(tr("Selezionare un file o una cartella LiDAR locale, non un link."))
    if source.is_file() and source.suffix.lower() == ".zip":
        with tempfile.TemporaryDirectory(prefix="smg_lidar_") as temporary:
            yield _extract_tiffs(source, temporary)
        return
    if source.is_dir():
        items = []
        for root, dirs, names in os.walk(source, followlinks=False):
            dirs[:] = [d for d in dirs if not (Path(root) / d).is_symlink()]
            for n in names:
                p = Path(root) / n
                if is_tiff(p):
                    items.append(str(p))
                    if len(items) > MAX_TIFFS:
                        raise ValueError(tr("Troppe tavole TIFF: selezionare una cartella piu' piccola."))
        items = _preferred(sorted(items), lambda p: Path(p).name)
    else:
        items = [str(source)] if is_tiff(source) else []
    if not items:
        raise ValueError(tr("Nessun TIFF locale valido nel LiDAR indicato."))
    yield items
