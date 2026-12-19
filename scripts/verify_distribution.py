"""Validate the unchanged legacy feed/ZIP and stage its Release link.

No repository writes, uploads, credentials or automatic publication. The release
URL is only proposed after authenticated HTTPS download and a byte-for-byte match.
Run from a disposable checkout, with a copy of the exact 1.1 ZIP.
"""
import argparse
import configparser
import hashlib
from pathlib import Path
import stat
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, build_opener, Request
import xml.etree.ElementTree as ET
import zipfile

STABLE_SHA256 = "7441cb46038d7a7b9ac3a76b182d667f9e391aa304e7a8528e5f7d6bc8b262ee"
STABLE_SIZE = 281520
STABLE_SOURCE = "4450abbb295e62e8357e41a71f645ca1c7428fb7"
LEGACY_URL = "https://raw.githubusercontent.com/Stratos915/SpeleoMapGenerator/main/dist/SpeleoMapGenerator.zip"
PINNED_URL = LEGACY_URL.replace("/main/", "/" + STABLE_SOURCE + "/")
RELEASE_URL = "https://github.com/Stratos915/SpeleoMapGenerator/releases/download/v1.1/SpeleoMapGenerator.zip"
ALLOWED_URLS = (LEGACY_URL, PINNED_URL, RELEASE_URL)

# The feed originally advertised 1.1; only its download URL may change.
EXPECTED_FIELDS = {
    "version": "1.1",
    "file_name": "SpeleoMapGenerator.zip",
    "qgis_minimum_version": "3.40.0",
    "qgis_maximum_version": "3.99.0",
    "experimental": "False",
    "deprecated": "False",
    "create_date": "2026-11-03",
    "update_date": "2026-11-03",
}


def verify_feed(data):
    if len(data) > 65536 or b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise ValueError("Unexpected XML size or declaration")
    root = ET.fromstring(data)
    if root.tag != "plugins" or len(root) != 1 or root[0].tag != "pyqgis_plugin":
        raise ValueError("Expected exactly one plugin entry")
    p = root[0]
    if p.attrib != {"name": "SpeleoMap Generator", "version": "1.1", "plugin_id": "1"}:
        raise ValueError("The stable identity/version has changed")
    for tag, expected in EXPECTED_FIELDS.items():
        fields = p.findall(tag)
        if len(fields) != 1 or fields[0].text != expected:
            raise ValueError(f"Unexpected {tag}")
    fields = p.findall("download_url")
    if len(fields) != 1 or fields[0].text not in ALLOWED_URLS:
        raise ValueError("Unknown or duplicate stable download URL")
    return fields[0].text


def verify_stable(path):
    if path.stat().st_size != STABLE_SIZE or hashlib.sha256(path.read_bytes()).hexdigest() != STABLE_SHA256:
        raise ValueError("ZIP differs from the original distributed stable archive")
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or len([n for n in names if not n.endswith("/")]) != 27:
            raise ValueError("Unexpected stable ZIP membership")
        for entry in z.infolist():
            parts = entry.filename.split("/")
            if parts[0] != "SpeleoMapGenerator" or ".." in parts or "\\" in entry.filename:
                raise ValueError("Unexpected ZIP path")
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError("Unexpected symlink")
        if z.testzip() is not None:
            raise ValueError("CRC error")
        cfg = configparser.ConfigParser(interpolation=None)
        cfg.read_string(z.read("SpeleoMapGenerator/metadata.txt").decode("utf-8"))
        actual = cfg["general"]
        if actual["name"] != "SpeleoMap Generator" or actual["version"] != "1.1" or actual.getboolean("experimental"):
            raise ValueError("Unexpected stable plugin metadata")
    return True


def rewrite_feed(data, url):
    old = verify_feed(data)
    if url not in ALLOWED_URLS:
        raise ValueError("Unknown target URL")
    marker = f"<download_url>{old}</download_url>".encode()
    if data.count(marker) != 1:
        raise ValueError("Unexpected XML formatting or duplicate URL")
    result = data.replace(marker, f"<download_url>{url}</download_url>".encode(), 1)
    if verify_feed(result) != url:
        raise ValueError("Invalid generated feed")
    return result


class HttpsOnlyRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlparse(newurl)
        if parsed.scheme != "https" or parsed.username or parsed.password:
            raise ValueError("Unsafe release redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verify_public_release():
    """Download only the fixed GitHub Release asset; reject missing/changed bytes."""
    req = Request(RELEASE_URL, headers={"User-Agent": "SpeleoMapGenerator-distribution-check"})
    with build_opener(HttpsOnlyRedirect()).open(req, timeout=30) as resp:
        if resp.status != 200 or urlparse(resp.geturl()).scheme != "https":
            raise ValueError("Release asset not reachable over HTTPS")
        data = resp.read(STABLE_SIZE + 1)
    if len(data) != STABLE_SIZE or hashlib.sha256(data).hexdigest() != STABLE_SHA256:
        raise ValueError("Public release asset differs from the exact stable ZIP")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", type=Path, required=True)
    parser.add_argument("--stable-zip", type=Path, required=True)
    parser.add_argument("--prepare", choices=["pinned", "release"])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if bool(args.prepare) != bool(args.output):
        parser.error("--prepare and --output must be supplied together")
    verify_stable(args.stable_zip)
    data = args.feed.read_bytes()
    print("Verified stable archive:", STABLE_SHA256, STABLE_SIZE, "bytes")
    print("Verified feed:", verify_feed(data), "version 1.1, stable")
    if args.prepare:
        url = PINNED_URL if args.prepare == "pinned" else RELEASE_URL
        if args.prepare == "release":
            verify_public_release()
        result = rewrite_feed(data, url)
        with args.output.open("xb") as file:
            file.write(result)
        print("Prepared, not published:", args.output, url)


if __name__ == "__main__":
    main()
