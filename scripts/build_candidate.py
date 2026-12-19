"""Build and validate a reproducible plugin ZIP, not the live external feed."""
import argparse
import configparser
import hashlib
from pathlib import Path
import stat
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "SpeleoMapGenerator"
REQUIRED = {"metadata.txt", "__init__.py", "LICENSE", "icon.png",
            "vendor/LICENSE-threejs", "vendor/OrbitControls.js", "vendor/three.min.js"}


def source_files(root):
    package = root / PACKAGE
    known = REQUIRED | {p.name for p in package.glob("*.py")}
    for name in sorted(known):
        p = package / name
        if not p.is_file() or p.is_symlink() or any(parent.is_symlink() for parent in p.parents if parent != root):
            raise ValueError(f"Missing file or symlink: {p}")
    for p in package.rglob("*"):
        rel = p.relative_to(package)
        if p.is_symlink():
            raise ValueError(f"Unexpected symlink: {rel}")
        if p.is_dir() or "__pycache__" in rel.parts:
            continue
        if rel.as_posix() not in known:
            raise ValueError(f"Unexpected package file: {rel}")
    return sorted(known)


def build(root, destination):
    files = source_files(root)
    package = root / PACKAGE
    config = configparser.ConfigParser(interpolation=None)
    config.read(package / "metadata.txt", encoding="utf-8")
    fields = config["general"]
    for key in ("name", "description", "about", "version", "qgisMinimumVersion",
                "qgisMaximumVersion", "author", "email", "homepage", "repository",
                "tracker", "changelog", "icon", "experimental"):
        if not fields.get(key, "").strip():
            raise ValueError(f"Missing metadata: {key}")
    if fields["icon"] != "icon.png" or not (package / "icon.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Missing or invalid PNG icon")
    for name in files:
        if name.endswith(".py"):
            compile((package / name).read_bytes(), name, "exec")
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as z:
        for name in files:
            entry = zipfile.ZipInfo(PACKAGE + "/" + name, date_time=(2020, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(entry, (package / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED,
                       compresslevel=9)
    with zipfile.ZipFile(destination) as z:
        if z.testzip() is not None or z.namelist() != [PACKAGE + "/" + x for x in files]:
            raise ValueError("Corrupt or unexpected ZIP structure")
        for name in files:
            if z.read(PACKAGE + "/" + name) != (package / name).read_bytes():
                raise ValueError(f"ZIP/source mismatch: {name}")
    if destination.stat().st_size > 25_000_000:
        raise ValueError("ZIP exceeds 25 MB")
    print(f"{fields['version']}: {len(files)} files, {destination.stat().st_size} bytes")
    print(f"SHA256 {hashlib.sha256(destination.read_bytes()).hexdigest()}")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build(ROOT, args.destination.resolve())
