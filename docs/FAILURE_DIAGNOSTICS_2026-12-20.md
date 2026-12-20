# SpeleoMapGenerator 1.2.4 — failure diagnostics and revalidation

**20 December 2026 · Experimental development candidate, not an official submission.**

## Exact archive

- `SpeleoMapGenerator_1.2.4_candidate.zip`: 327,825 bytes; 39 regular files, including 33 Python modules.
- SHA-256: `85221df7d5292f0d02e248fbb3c8bbf8c696276004d5ce54c360de678864bc8e`.
- Stable v1.1 SHA-256 remains `7441cb46038d7a7b9ac3a76b182d667f9e391aa304e7a8528e5f7d6bc8b262ee`. Candidate 1.2.3 archive remains unchanged, SHA-256 `0d755a9171f80b4d12f50613ebff92b3091857e963c2791c46cb2df28d07264e`.
- Rebuild using `python3 scripts/build_candidate.py /absolute/path/to/new/SpeleoMapGenerator_1.2.4_candidate.zip`. Stable feed XML and stable archive do not change.

## Changes

All 20 original Bandit B110/B112 paths were handled without scanner suppressions. The shared diagnostic helper emits localized IT/EN QGIS warnings, adding the exception class rather than the exception message (which could contain private coordinates or local paths). It deduplicates messages collected in result warnings. Specifically:

- A survey part that cannot be read is explicitly counted in the combined dialog; unreadable existing parameter JSON stops that part rather than silently discarding metadata.
- A failed temporary combined-LAS deletion is recorded and the remaining LAS path is retained; successful deletion or an already missing file removes the output entry. A failed parameter write reports the impact on later combined surveys, does not overwrite existing parameters, and tries to remove an incomplete file created by that operation.
- Invalid local DEM candidates are reported while discovery continues. Failure of a combined terrain overview is reported in the combined result and on its sheet. Main access coordinate transformation failures are reported, with unavailable WGS84 coordinates marked on the sheet.
- QGIS project export stops if the original layer ID cannot be retained: the PDF/DXF may still be available, but a QGZ with known broken map references is not reported as successfully exported.
- Optional rendering fallbacks (legend, table, logo, north link, hillshade, contour labels, cadastral opacity, DXF symbology) remain available, with QGIS log warnings indicating what to check. Not every warning is repeated in a modal dialog; check the QGIS message log.
- Four unused duplicate terrain imports removed; corrected a local transform variable shadowing the translation helper. No intended change to cartographic geometry, scale, sampling or numerical measurement algorithms. New important warnings appear in the final single/combined-dialog summary.

## Scan results, exact archives

| Local scanner (version) | 1.2.3 | 1.2.4 |
|---|---:|---:|
| Bandit 1.8.6: high | 0 | 0 |
| Bandit: medium | 0 | 0 |
| Bandit: low | 20 | 0 |
| Bandit scanner errors | 0 | 0 |
| detect-secrets 1.5.0 | 0 | 0 |
| Flake8 7.3.0 | 2,413 | 2,407 |
| Limited custom preflight flags | 0 | 0 |

Bandit and detect-secrets exited 0; Flake8 exited 1 because findings remain. The combined command therefore exited 1. Remaining lint results include 1,840 E501, 265 F401, 134 F405 and 60 E702; no F811, F821, F822, F823, E902 or E999. No claim of lint compliance, dependency vulnerability audit or official QGIS security approval.

Reproducible command (from a disposable scanner environment with the pinned versions installed):
```bash
bash scripts/run_formal_security_checks.sh CANDIDATE.zip NEW_REPORT_DIR
```

## Validation against the final extracted 1.2.4 ZIP

Linux QGIS 3.40.6-Bratislava, PyQGIS/Qt offscreen, synthetic data only. Source was extracted from the candidate ZIP before testing. In the following runs, the QGIS Python interpreter and root of the extracted test tree were used (`PYTHONPATH` set to that root, `QT_QPA_PLATFORM=offscreen`, `QGIS_PREFIX_PATH=/usr`).

| Test | Result |
|---|---|
| `python3 -m unittest discover -s tests -q` | 94 passed: 85 prior tests + 9 failure-diagnostic tests (mocked layer ID, failed LAS cleanup, missing file, parameter write failure/non-overwrite, broken group, invalid DEM, localization and privacy of new messages). |
| `tests/run_qgis_layout_smoke.py` | Grid on/off; 4/5-page PDFs, 6/42 traverse rows, 26 valid project layers each, DXF checks; local drawing CRS and decimal grid. |
| `tests/run_qgis_terrain_smoke.py` | GDAL archive/local DTM, five-page PDF and QGZ for local/offline workflows; all six online entry points refused without permission. |
| `tests/run_qgis_i18n_smoke.py` | Equivalent IT/EN metrics, scales, DXF geometry, layer/CSV/viewer data; real Qt dialogs verified. |
| `scripts/qgis_candidate_lifecycle.py` | 36 checks pass: exact final archive, native Python ZIP extraction, plugin discovery, enable/disable/re-enable, real Qt menu fixture, both languages, offline defaults. |

## Remaining limits and next milestone

The 1.2.4 candidate remains experimental. Full desktop validation is not equivalent to the PyQGIS menu fixture. Subsequent independent Linux QGIS Desktop 3.40.11 native-installer validation passed 44 checks: [desktop validation](DESKTOP_VALIDATION_2026-12-20.md). The author subsequently reported 44/44 passing native desktop checks on macOS/QGIS 3.40.5 (see [macOS result](DESKTOP_RESULT_MACOS_2026-12-20.json)). The author also supplied a rendered screenshot and confirmed five basic manual WebGL viewer interactions on macOS (synthetic data). Windows desktop verification, broader browser testing, complete multi-cave end-to-end comparison, full independent field-measurement and dependency vulnerability audit remain outstanding. Additional lint cleanup remains. Next: follow the [isolated desktop validation procedure](DESKTOP_VALIDATION_2026-12-20.md) to test the exact 1.2.4 archive in a clean Windows QGIS desktop profile, extend the browser tests and test real data against independent controls, then seek author approval and the official portal scanner/reviewer decision. Do not merge main, switch the live stable feed, or publish the experimental archive without separate approval.
