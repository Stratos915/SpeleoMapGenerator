# Experimental package candidate 1.2.0 — 2026-12-19

Historical report. Candidate 1.2.1 supersedes this private testing package; see [terrain security validation](TERRAIN_SECURITY_2026-12-19.md) for updated evidence.

**Not submitted or approved by QGIS.** Candidate only; the stable `main`
branch, its ZIP and its external repository feed are intentionally unchanged.
The version is set to **1.2.0** and marked experimental in metadata. The
plugin's main window and printed single/combined title blocks take the
version from that metadata. Final release status and numbering require the
author's approval.

## Artifact and reconstruction

Candidate filename: `SpeleoMapGenerator_1.2.0_candidate.zip`.

- Size: **299,371 bytes** (approximately 292 KiB).
- SHA-256: `9f9db271c0997bf84a500ae348c141a0988447d110f2d619938a2d452c28ffc1`.
- 35 files, 1,032,959 uncompressed bytes. Exactly one root
  `SpeleoMapGenerator/`; includes metadata, entry point, icon, GPL license,
  Python source, two JavaScript libraries and their MIT license.
- Rebuilt twice with byte-identical hashes in the same environment.
- Every archive entry was compared byte for byte with the source; archive
  CRC integrity, file inventory, no symlinks, no caches, no nested ZIP and
  size below 25 MB checked. No real survey dataset included.
- Candidate ZIP is delivered privately for testing, not added to the public
  source repo. The reproducible build code and this checksum are tracked
  separately. The existing external feed still depends on the historical
  ZIP in `dist/`; migration away from that file must be planned before
  submission (QGIS requests a public, unzipped source repository).

From repository root:

```sh
python3 scripts/build_candidate.py /tmp/SpeleoMapGenerator_1.2.0_candidate.zip
sha256sum /tmp/SpeleoMapGenerator_1.2.0_candidate.zip
```

The deterministic ZIP uses sorted entries and a fixed timestamp and file
mode. Compression bytes may differ across Python/zlib versions; the listed
hash identifies the specific validated candidate.

## Installation and plugin test

Linux, QGIS 3.40.6-Bratislava, Python 3.13, NumPy 2.2.4, SciPy 1.15.3.
QGIS desktop could not initialize with the available display infrastructure
(no DISPLAY; forced offscreen startup aborted before executing the test
script; a private Xorg dummy display could not create listening sockets).
This is an environmental limitation, not evidence that the plugin caused a
desktop crash. **Full desktop Plugin Manager installation remains untested.**

The fallback used a fresh disposable QGIS profile, actual QGIS unzip
implementation from the installed QGIS Plugin Installer, plugin discovery,
metadata parsing, `loadPlugin`, `startPlugin` and `unloadPlugin` APIs.
A small Qt menu/main-window fixture implements only the QGIS iface boundary;
the plugin's QActions, dialogs, code, Qt and QGIS libraries are real.

**21 lifecycle checks passed;** archive files matched the extracted files
byte for byte. Actual QGIS plugin loader imported the installed 1.2.0
package, not the source checkout. All three QAction entry points opened
their dialogs (main, combined survey, custom traces), the non-modal traces
window closed on unload, and actions were removed from the Qt menu.
Re-enabling and a second unload passed.

```sh
QT_QPA_PLATFORM=offscreen QGIS_PREFIX_PATH=/usr \
SMG_HEADLESS_PROFILE=/tmp/smg-new-profile \
SMG_CANDIDATE_ZIP=/tmp/SpeleoMapGenerator_1.2.0_candidate.zip \
SMG_TEST_RESULT=/tmp/smg-lifecycle.json \
  /usr/bin/python3 scripts/qgis_candidate_lifecycle.py
```

The script also has a desktop mode for a real QGIS process with isolated
`--profiles-path` and `--profile`, launched via `--code` with
`SMG_CANDIDATE_ZIP` and `SMG_TEST_RESULT` set and without
`SMG_HEADLESS_PROFILE`. This branch of the script is not validated yet.

## Regression on installed ZIP

Copied the test scripts into the isolated plugins directory next to the
extracted package and ran them from that directory (no source checkout on
the import path). All **49** unit and regression tests passed including
live WKT/CRS integration; both complete synthetic layout runs passed:

- Grid on: 4 A3 pages, 6 traverses; 3 DXFs, 26 valid QGZ layers.
- Grid off: 5 A3 pages, 42 traverses; 3 DXFs, 26 valid QGZ layers.
- Decimal grid spacing and CAD-coordinate labels passed.

See [layout validation](LAYOUT_VALIDATION_2026-12-19.md) for the analytical
fixture, numeric comparison and remaining geometry validation.

## Preliminary security and compatibility review

- Package contents, Python compilation, metadata and shipped license files
  checked. Files have nonexecutable mode (0644). PNG is the expected icon;
  there are no platform executable binaries.
- Manual text search for obvious credential assignments, password/token/
  private-key strings in Python source returned no matches. This is not a
  secret-detection scan. Bandit, detect-secrets, Flake8 and Ruff were not
  installed; **formal local and official security scans remain pending**.
- Existing optional terrain data processing still uses archive
  `extractall()` and a legacy HTTP LiDAR-index endpoint. Bounded and
  filtered ZIP handling and secure networking/data-disclosure review are
  release blockers; do not use untrusted terrain ZIPs with this candidate.
- No network terrain service or real survey, external CAD program, full
  desktop GUI, browser 3D rendering, macOS, Windows or QGIS 4 test was
  completed in this phase. The Italian UI remains, with English metadata.
- See official rules: https://plugins.qgis.org/docs/publish,
  https://plugins.qgis.org/docs/approval,
  https://plugins.qgis.org/docs/security-scanning.

The candidate is suitable for additional controlled testing, not immediate
submission or replacement of an existing production installation.
