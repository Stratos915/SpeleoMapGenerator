# Exact candidate desktop evidence — 2026-12-28

Preparation changelog: added a source-only tool and regression tests to bind desktop evidence to the ZIP checksum and its embedded version. Plugin files and version metadata are unchanged. The 1.2.5 section-isolation work remains separate (PR #2); do not transfer 1.2.4 results to it.

From the checkout root:

```sh
python3 scripts/build_candidate.py /tmp/SpeleoMapGenerator_1.2.4.zip
python3 scripts/check_desktop_evidence.py /tmp/SpeleoMapGenerator_1.2.4.zip docs/DESKTOP_RESULT*.json
```

The default target is QGIS 3.40 for Linux, Darwin and Windows. Exit 0: all three covered; 1: valid reports but a target gap; 2: invalid or mismatched evidence. Expect exit 1 with the currently committed reports: Windows passed on 3.44.16, not 3.40. This checks consistency of trusted reports, not provenance, survey accuracy, visual conformity or official approval.

28 December verification: 106 unit/regression tests passed with QGIS Python. The Linux QGIS 3.40.6 offscreen layout smoke test passed for grid ON and OFF, including PDF/DXF and QGZ checks. The rebuilt 39-file, 327825-byte ZIP was byte-identical by SHA-256; the evidence tool returned the expected exit 1. No new native desktop, visual inspection, Windows or Qt6 test was performed in this run.

For a repeat native macOS test, use the known desktop executable for the local install and a disposable output directory (no changes to the normal profile):

```sh
bash scripts/run_desktop_validation.sh /Applications/QGIS-LTR.app/Contents/MacOS/QGIS /tmp/SpeleoMapGenerator_1.2.4.zip 85221df7d5292f0d02e248fbb3c8bbf8c696276004d5ce54c360de678864bc8e /tmp/smg-desktop-124
```

Verify the actual app and executable path before launch. The next required desktop evidence is the isolated Windows run on QGIS 3.40 with the exact ZIP. Keep only sanitized reports in public history.
