# Pre-publication validation — SpeleoMapGenerator 1.2.5
31 December 2026 · **candidate verified, approval and release gates still open**.

## Exact artifact

`SpeleoMapGenerator_1.2.5_candidate.zip` — 330,721 bytes, 40 regular files (34 Python modules), SHA-256 `f28275c40d7635ca148ab386b6fcc57c982f256ee89bc3506d92655cbd01ae8f`. Recovered the original archived candidate, verified CRCs, unique safe paths, file permissions, no nested ZIPs, hidden/cache files or executable/compiled plugin binaries. Rebuilt on GitHub Actions (both jobs) with an identical SHA-256. Only workflow, verification tests and documentation changed after the desktop collaudos. The candidate itself, public 1.1 package and live feed have not changed.

## Evidence on the same candidate

| Environment | Result |
| --- | --- |
| macOS 15 Apple Silicon / QGIS 3.44.16 | 51/51 |
| macOS 15 Intel / QGIS 3.44.16 | 51/51 |
| Windows Server 2022 x64 / QGIS 3.44.16 | 51/51 |
| Linux QGIS 3.40.6 PyQGIS + real Qt fixture | 55/55 |
| Chromium 143.0.7499.4 Linux headless WebGL (software rendering), Italian and English | 23/23 each |
| New dependency inventory unit tests | 4/4 |

Desktop reports: [macOS](MACOS_VALIDATION_125_2026-12-31.md), [Windows](WINDOWS_VALIDATION_125_2026-12-31.md). Synthetic outputs: 16,974 points, 10.30 m plan axis, 2.04 m observed depth, five sections, four PDF sheets, three editable DXFs and 26 valid QGIS layers; offline project has no WMS. Earlier [1.2.5 private survey comparison](SECTION_SELECTION_2026-12-22.md) remains valid for the exact artifact; manual interpretation, independent survey controls and operational tests on target systems remain separate.

[Successful final workflow 53012476566](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/53012476566) (commit `2207564a413e6e3390fed264057b031243154581`). [Browser report JSON](BROWSER_RESULT_125_2026-12-31.json): real rendered colored point cloud (96,706 colored pixels in test crop in each locale), orbit, zoom, pan, axis/station toggles, point-size slider, walk, pause, progress seeking, keyboard and speed, free view, no uncaught JavaScript errors, no HTTP(S)/WebSocket requests in an offline context. A crafted synthetic title containing HTML/script-like text remained inert. This is not manual GPU/native-browser validation on Mac or Windows, nor a large-cave or RGB-color-control test (the fixture has no RGB). Never infer physical route safety from virtual traversal. No private survey data in test artifacts. First workflow's dependency regression failed on a stale assertion (SciPy previously only lazy): the 1.2.5 section module introduces three eager imports. The test was corrected to require the three and their file, not suppressed or changed in runtime code; rerun passed.

## Security and source quality

[Formal report JSON](FORMAL_SCAN_RESULT_125_2026-12-31.json). Existing security preflight run on exact ZIP.

| Tool | Result |
| --- | --- |
| Bandit 1.8.6 | 0 findings, 0 scanner errors; exit 0 |
| detect-secrets 1.5.0 | 0 potential secrets; exit 0 |
| Custom static/archive preflight | 0 flags |
| Flake8 7.3.0 | 2,441 findings, exit 1; primarily style and unused/star imports |
| Dependency inventory | All imports classified; no syntax/unknown-import errors; GPL and MIT notices present |

Flake8 includes 1,868 E501 line length, 265 F401 unused imports, 134 F405 potentially undefined from star imports, 64 E702 and 110 other findings. No F821/F822/F823/E902/E999 reported. Do not blanket-suppress or auto-fix: revise in small tested maintenance changes. QGIS categorizes lint/quality results as informational and Bandit/detect-secrets critical findings as potentially blocking; QGIS's actual portal scan remains independent. No guarantee of absence of security issues.

Targeted source review: selected LAS headers and record ranges validated; bounded sampling and raw merge budget; local TIFF only, archive path validation and bounded selective extraction; new output folders/copies avoid overwriting originals; explicit opt-in for online terrain providers and distinct MASE confirmation, HTTPS requests; offline export contains point data and absolute geographic origin, and parameter JSON may contain local paths, so review before sharing. QGIS/GDAL/native decoder risks, untrusted/corrupt real inputs, high memory pressure, race conditions on shared file paths and live-services behavior remain outside these tests.

### Dependency review

[OSV exact-version result JSON](OSV_RESULT_125_2026-12-31.json). Seven queries returned no advisories at query time: NumPy 2.2.4/2.5.2/2.5.4, SciPy 1.15.3/1.18.0/1.18.1, and npm three 0.147.0. This is **not** a blanket CVE clearance and does not check all transitive/QGIS/GDAL/Qt/platform dependencies. QGIS runtime supplies its own NumPy/SciPy; metadata explicitly states both and the plugin does not install software itself.

Independent review found [CVE-2026-160787](https://nvd.nist.gov/vuln/detail/CVE-2026-160787), recently disclosed for pre-0.188.0 three.js model-file loaders. It was not returned by the OSV query. Exact vendored three r147 and OrbitControls contain none of the named USDLoader, SVGLoader, ColladaLoader, FBXLoader or LWOLoader classes, and the HTML viewer constructs buffers from embedded LAS-derived points, not externally supplied models. No direct affected loader path identified in this use. Treat r147 as dated, plan a separate dependency modernization and full WebGL regression before enabling any new model-file import. Do not claim the library itself is vulnerability-free. MIT notice retained; GPL v2 or later stated in repository. Vendored JS SHA-256: three.min.js `f34446bf875b5fb0dcd93819ffe1d9e182d46634ee855f5d904c6c4ac7cdbc95`, OrbitControls.js `b4c6e53f98538535b11fd6655627d47fb5877b3ad972568bff0a7026c4b6d5c4`.

## Official QGIS checklist and positioning

See current [QGIS publishing requirements](https://plugins.qgis.org/docs/publish), [approval process](https://plugins.qgis.org/docs/approval), [release and structure rules](https://docs.qgis.org/3.44/en/docs/pyqgis_developer_cookbook/plugins/releasing.html) and [security tools](https://plugins.qgis.org/docs/security-scanning/tools).

- English description/about, author contact, version and changelog, icon, GPL license and MIT notice, publicly visible source repo (GitHub API visibility=public), homepage README and Issues tracker, declared QGIS 3.40–3.99 and dependencies, reproducible example/IT-EN guides; all present. QGIS 4/Qt6 not yet supported; do not extend version metadata without testing.
- Similar tools: [Cave LRUD 2D/3D Mapper](https://plugins.qgis.org/plugins/cave_lrud_mapper/) converts tabular LRUD measurements/sketches into cave geometry; [Toporobot Importer](https://plugins.qgis.org/plugins/ToporobotImporter/) imports Toporobot/Limelight cave galleries (older QGIS 2 series). SpeleoMap Generator starts from georeferenced uncompressed LAS clouds and produces plan/profile/slices, audited section-point filtering and editable maps; complementary inputs/workflows, not a claim that no other tools overlap. Credit and explore useful interoperability rather than duplicate functionality. The candidate's submenu is under Plugins; QGIS recommends the appropriate thematic menu/optionally Processing integration, a future UX improvement.
- **Source alignment is a remaining requirement:** default branch main still hosts historic `dist/SpeleoMapGenerator.zip` and stable 1.1 source, although development tree no longer tracks the ZIP and its staged feed points to the byte-identical v1.1 Release asset. QGIS expects source code corresponding to the uploaded ZIP and a source repository without bundled ZIP archives. Obtain author approval for the staged source-only migration, verify stable v1.1 feed/Release install and rollback, preserve feed URL and package 1.1. No automatic candidate update for existing users. See [migration detail](DISTRIBUTION_MIGRATION_2026-12-19.md).
- Current package is explicitly experimental; official version uniqueness/portal checks can only be confirmed on submission. Native hosted Windows/macOS results and fixture Linux are technically useful, not a guarantee of every desktop/driver/QGIS combination. Native Linux desktop for exact 1.2.5, Windows minimum 3.40, Safari/Firefox, Windows/Mac hardware and real survey checks still remain desirable.

## Decision
Technical automated preflight complete with no critical findings in the local-style scans; a reproducible experimental submission candidate, **not an approved release**. Before official upload: author approves source alignment and submits or allows submission as experimental; verify stable-feed continuity, retain exact artifact, follow the QGIS portal security scan and reviewer feedback. If actual package changes, assign a new version and repeat checks. Do not merge or publish without explicit author approval.


## Subsequent 31 December source alignment validation

The author approved source-only alignment (not automatic distribution or official submission). Staged HTTPS native repository install of the existing 1.1 succeeded (14/14), native Linux QGIS Desktop 3.40.11 exact candidate 1.2.5 succeeded (51/51). The candidate ZIP and stable ZIP were rebuilt/downloaded and compared to their expected digests. See [source alignment and continuity](SOURCE_ALIGNMENT_125_2026-12-31.md). Earlier status statements above describe the initial pre-publication audit, not the subsequent migration.
