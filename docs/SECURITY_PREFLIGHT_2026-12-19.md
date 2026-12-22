# Security preflight — experimental 1.2.3

**Status: tested candidate; not submitted or approved by QGIS.** Author: Stratos Diakatos Arvanitis. Date: 19 December 2026.

## Exact artifact

- File: `SpeleoMapGenerator_1.2.3_candidate.zip` (324,514 bytes; 38 regular files, 32 Python modules; 1,105,879 uncompressed bytes).
- SHA-256: `0d755a9171f80b4d12f50613ebff92b3091857e963c2791c46cb2df28d07264e`.
- Build: `python3 scripts/build_candidate.py /absolute/path/to/SpeleoMapGenerator_1.2.3_candidate.zip`. Only source, metadata, icon, GPL license and two MIT-licensed bundled JS files plus their license; no real survey data, executables, nested archives or cache files.
- Candidate source lives on the preparation branch. The current external feed and stable ZIP in main are unchanged; the candidate is not distributed automatically.

## Changes

1. Output folders already containing files get a fresh `SMG_run_*` subdirectory; refuse a file or symlink as the selected output directory. Return the actual output location in results. Existing QGZ/GPKG exports are not deleted; distinguish external assets with identical basenames and copy each source only once. This is accidental overwrite protection, not defense against concurrent hostile local path changes. The current QGIS project's plugin group/layout can still be replaced by a repeat generation.
2. Main plan reads only selected LAS coordinates (deterministic stride, at most 2 million points); preserve original point count. Viewer reads selected XYZ/RGB columns only, bounded at 4 million points (dialog remains at 2 million). Raw combined workflows reject estimated record + XYZ storage exceeding 512 MiB or an individual pre-point header above 64 MiB **before** copying raw records; actual process peak may be higher, including geometry, graph and NumPy temporaries. Large scans may need preprocessing/subdivision; sampling can omit small structures.
3. LAS writer checks finite coordinates, source IDs, 32-bit quantization and format/version compatibility; records return histograms, actual quantized extrema and projection EVLRs; opens output exclusively. Merging waveform formats 4/5/9/10 or extended record bytes is refused rather than silently discarding associated data. Non-standard vendor metadata has not been exhaustively validated. LAS only; no LAZ support.
4. Existing CRS confirmation, local-first terrain, archive limits, explicit online permission, offline viewer, grid, profile, metrics, and IT/EN interface retained. Exported QGIS projects with online layers may contact providers when opened; survey results, including the HTML viewer, can disclose coordinates if shared.

## Evidence

Exact ZIP extracted in a disposable directory; Linux, QGIS 3.40.6-Bratislava, PyQGIS/Qt offscreen. All commands completed with exit 0.

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests -q` | 74 passed (7 new regression tests incl. output isolation, same-name asset copy, sampling, resource estimate, LAS return counts and exclusive writing) |
| `tests/run_qgis_layout_smoke.py` | grid on/off, PDF layout pagination, DXF and 26 valid project layers in each case |
| `tests/run_qgis_terrain_smoke.py` | local LiDAR and automatic offline DEM cases; all six online entry points refused without consent |
| `tests/run_qgis_i18n_smoke.py` | same numeric results/exports/viewer data in IT and EN; dialog checks |
| `scripts/qgis_candidate_lifecycle.py` | 36 checks; exact ZIP, native QGIS Python loader and Qt menu fixture, initial install/enable/unload/re-enable |
| `python3 scripts/security_preflight.py CANDIDATE.zip` | 0 flags in its limited syntax/AST/archive/secret-pattern rules; not a full security or CVE scan |

**Update 20 December 2026:** [formal local validation](FORMAL_VALIDATION_2026-12-20.md) completed using the exact candidate ZIP. Bandit: 0 medium/high, 20 low warnings (B110/B112); detect-secrets: 0 candidates; Flake8: 2,413 findings. The scanners flagged issues and the combined command did not pass. No findings were suppressed. Anonymous stable download also passed. Full desktop startup remained blocked by the remote display environment. Review exception handling and lint findings, third-party dependency advisories, browser WebGL, full GUI plugin manager, complete multi-cave integration, live external services, macOS/Windows and numerical validation on real surveys.

## Official submission gate

Official [publication guidelines](https://plugins.qgis.org/docs/publish), [security tools](https://plugins.qgis.org/docs/security-scanning/tools), [approval process](https://plugins.qgis.org/docs/approval) (consulted 19 Dec 2026):

- Metadata includes English description, source/docs/issue links, author, license, declared NumPy and SciPy requirements; target QGIS 3.40–3.x, experimental; not QGIS 4.
- Source repository is public; however its legacy `dist/SpeleoMapGenerator.zip` and external feed are intentionally preserved. The [distribution migration](DISTRIBUTION_MIGRATION_2026-12-19.md) stages a source-only development tree with a verified version-specific v1.1 Release download URL. The stable Release was explicitly approved, published and downloaded byte-for-byte; the staged feed is switched to that asset. Anonymous external download passed on 20 December; before official upload, verify clean desktop installation and merge only after separate author approval; do not break existing installs. The default branch must then match the exact submitted source. Do not claim compliance with the source-only requirement yet.
- Remediate and retest formal scanner findings, complete desktop verification on the author's QGIS 3.40/macOS, browser 3D validation and cross-platform/real-measurement checks. Keep release experimental while validation remains incomplete.
- Author signs in at the portal, approves the exact release, submits the ZIP, checks automated findings and responds to reviewers; QGIS acceptance is independent.

## Draft English submission text

**SpeleoMap Generator** produces cave plans, longitudinal profiles, cross-sections and QGIS projects from georeferenced, uncompressed LAS point clouds, with PDF and editable DXF exports. It also provides user-defined traces, multi-survey overviews and optional standalone 3D HTML. Italian and English interfaces are available. QGIS 3.40 or later in the 3.x series is the target, with NumPy and SciPy in the QGIS Python environment. QGIS 4 is not supported. Online terrain access is opt-in. The experimental version has been tested with QGIS 3.40.6 on Linux in an offscreen environment. Survey outputs must be independently checked before use.

Reviewers can use the generated synthetic fixture and instructions in the test scripts and bilingual guides, without private cave coordinates. Source, documentation and issue reports: https://github.com/Stratos915/SpeleoMapGenerator.
