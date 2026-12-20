# Desktop validation kit — 1.2.4

**20 December 2026. Preparation/testing only. Production profile, stable 1.1 and main unchanged.**

Exact candidate ZIP SHA-256 `85221df7d5292f0d02e248fbb3c8bbf8c696276004d5ce54c360de678864bc8e`, 327,825 bytes. This turn changes only external validation scripts/documents, not the plugin archive.

## Test procedure

1. Close any running QGIS after saving work. The test must not use a normal QGIS profile.
2. Launch `bash scripts/run_desktop_validation.sh /path/to/qgis /path/to/SpeleoMapGenerator_1.2.4_candidate.zip 85221df7d5292f0d02e248fbb3c8bbf8c696276004d5ce54c360de678864bc8e /path/to/output-parent` with QGIS 3.40.x installed. The output parent must exist; each run makes a new `SMG_test_1.2.4_*` folder and fresh separate profiles root. On macOS, the kit's `scripts/collaudo_mac.sh` selects the app bundle, and the CFBundleExecutable in its Info.plist; an explicit app path may be provided when multiple installations exist.
3. Before calling the actual desktop QGIS native Python ZIP installer, the script tests both the effective QGIS settings profile and the effective native installer destination against the requested disposable root and checks the exact ZIP hash again. If mismatched, it generates a failed report without installing anything or closing a normal profile.
4. The actual UI dialogs and language transitions are exercised, with the plugin unloaded and re-enabled; the synthetic LAS is generated in the same disposable folder. The installed package produces PDF, three DXF files, generated CSVs, QGZ and standalone 3D HTML. The program checks layout page count/PDF signature, QGZ reopen/valid layers, DXF geometries, expected synthetic dimensions and embedded viewer data. It does not exercise WebGL interactions or real survey accuracy. On completion QGIS closes the disposable session.
5. The launcher prints the report location (`desktop_result.json`) and log. Review failure reports/logs for personal paths before sharing. A missing report means the desktop test did not complete; a successful process exit by itself is insufficient.

The official QGIS 3.40 manual describes isolated profiles and their command-line flags: https://docs.qgis.org/3.40/en/docs/user_manual/introduction/qgis_configuration.html

## Executed locally

- Five pure-Python safety guard tests passed (expected profile, wrong profile, wrong plugin folder, invalid/missing identity, symlinked destination).
- Exact ZIP test run through the native Python extraction helper and a real Qt menu fixture in Linux/QGIS 3.40.6 offscreen: **48 checks passed**, including the synthetic export. 16,974 points, 10.30 m plan axis, 2.04 m observed depth, 5 sections, 4 PDF sheets, 26 valid QGZ layers; no result warnings. Browser WebGL not tested.
- Built the archive also with system Python 3.13/zlib 1.3.1; byte-for-byte identical to the existing archive.
- Shell syntax and paths validated locally; native macOS launcher, desktop QGIS UI and Windows not yet verified. Previous remote desktop startup was blocked by the display environment, not proven to be a plugin failure. This kit is a reproducible procedure, not a passed macOS test.

## Manual follow-up

Open the synthetic PDF, check title block/grid/north/profile/table. Open each DXF in QGIS or CAD; reopen QGZ, check that all map layers are visible and layouts refer to the correct layers. Open the HTML with browser internet access disabled if feasible: rotate, zoom, pan, change point size, play/pause the tour and adjust speed. Use the synthetic file, not private real surveys. Report the exact OS/QGIS version and observed results. Only after independent desktop/browser validation and author approval consider the official QGIS submission; a local Bandit-clean result is not QGIS acceptance.

## Independent desktop CI — first attempt

[GitHub Actions run 50638305524](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/50638305524) rebuilt the exact ZIP and passed 5 guard tests. The official QGIS 3.40.11 desktop started under Xvfb, but QGIS executes `--code` using `exec(f.read())`, so it did not provide Python's `__file__` variable. The validation script failed **before installing the plugin**; the workflow timeout stopped the process. This was a defect in the test harness, not evidence that the candidate failed. The runner now explicitly passes the script's absolute path and streams its log. Retrying desktop validation without any candidate code change.

## Independent desktop CI — passed

[GitHub Actions run 50639044996](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/50639044996), job 156254814357, completed successfully on 20 December 2026. Official pinned QGIS Docker image `qgis/qgis@sha256:a21c733ec2d8c2b97257baebc95b441481bc595747d7015e15de7623b0e0ed45`, Linux x86_64 QGIS Desktop **3.40.11-Bratislava** on authenticated Xvfb, network-disabled container. Source was mounted read-only and the independently rebuilt ZIP matched the archived SHA-256 exactly.

The [machine-readable desktop result](DESKTOP_RESULT_2026-12-20.json) is extracted from the successful CI log. **44 desktop checks passed**: confirmed effective profile isolation, exact native ZIP installer and exact installed bytes, correct runtime version, real dialogs and language switching, unload/re-enable, synthetic survey generation, four-page PDF and three editable DXFs, standalone HTML data, QGZ reopening with all 26 layers valid and no remote WMS provider. The synthetic result reported no warnings. The runner exited successfully. The earlier failed test-harness attempt remains documented for transparency.

This completes independent Linux desktop installation and lifecycle validation of the 1.2.4 candidate. It does not establish macOS/Windows support, browser WebGL interaction, independent real-survey accuracy or official QGIS repository approval. The author can reproduce the desktop test using the corrected Mac kit (revision 2) without touching the habitual profile. Stable 1.1 and main remain unchanged.
