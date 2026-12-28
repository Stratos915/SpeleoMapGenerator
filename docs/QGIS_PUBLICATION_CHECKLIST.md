# Official QGIS plugin repository — publication readiness

Status: **preparation only; not submitted**. This branch is separate from main. Do not merge, build a public release or submit without the author's explicit approval.

References (official QGIS documentation):
- https://plugins.qgis.org/docs/publish
- https://plugins.qgis.org/docs/approval
- https://plugins.qgis.org/docs/security-scanning
- https://plugins.qgis.org/docs/migrate-qgis4
- https://plugins.qgis.org/docs/faq

## Stage 1 — metadata and documentation

- [x] Public source repository and issue tracker linked from metadata.
- [x] GPL v2 license found in source root and plugin directory; README states v2 or later.
- [x] English description and about field on the preparation branch.
- [x] English quick-start documentation, while retaining Italian installation instructions.
- [x] QGIS 3.x target explicitly declared; QGIS 4 not claimed.
- [ ] Verify actual runtime dependencies on all target platforms; document how to obtain any missing dependency in QGIS Python.
  - Source imports and packaged assets are now inventoried reproducibly; future desktop reports record exact NumPy/SciPy versions. Linux/macOS/Windows load evidence exists, with Windows NumPy/SciPy versions recorded; version-specific advisory review remains. See [dependency audit](DEPENDENCY_AUDIT_2026-12-21.md).
- [x] Italian/English language selection, plugin-owned workflow UI, diagnostics and generated offline viewer controls in experimental 1.2.2. [Localization validation](LOCALIZATION_VALIDATION_2026-12-19.md). QGIS-native widgets follow QGIS locale; cartographic sheet labels and internal identifiers are intentionally unchanged. Desktop candidate checks have since passed on Linux, macOS and Windows; broader browser checks remain; the author confirmed basic manual viewer functionality on macOS and Windows.
- [x] Add a practical user manual and screenshots from a verified run: [English](USER_GUIDE_EN.md), [Italiano](USER_GUIDE_IT.md), [synthetic example generator](../examples/generate_synthetic_example.py). Verified against the exact 1.2.1 package with QGIS 3.40.6/Linux offscreen; the later 1.2.4 candidate passed Linux, macOS and Windows desktop checks; broader cross-platform use remains pending.

## Stage 2 — code and regression review

See [technical audit of 2026-12-18](TECHNICAL_AUDIT_2026-12-18.md) for evidence and pending blockers.

- [x] Initial static inventory and syntax check of all original Python modules.
- [x] Shared LAS record bounds validation, offline bundled JavaScript and safe viewer JSON; 19 headless synthetic tests passed.
- [x] Verified both vendored JavaScript blobs against upstream r147, included the MIT notice and replaced the empty icon with a readable provisional PNG.
- [ ] Validate the above fixes in a clean QGIS installation and in a browser with the bundled libraries.

- [x] Inventory plugin source, data files, vendored libraries and license notices. The fail-closed [dependency and packaged-asset audit](DEPENDENCY_AUDIT_2026-12-21.md) classifies all current imports and verifies the bundled three.js files and MIT notice.
- [ ] Audit imports, error handling, path handling, temporary files, external calls, and private-data exposure.
  - Implemented terrain archive, explicit online permission and local DEM hardening in 1.2.1; see [terrain security validation](TERRAIN_SECURITY_2026-12-19.md). Formal scanner results are recorded on 20 December; exception handling, live services and general file-path/resource review remain.
- [ ] Review geometry/CRS/unit checks; never assign an assumed CRS without explicit user confirmation.
  - Implemented shared LAS CRS preflight in the candidate; see [CRS validation](CRS_VALIDATION_2026-12-18.md). Live QGIS 3.40.6 WKT integration now passed; independent measurement and cross-platform checks remain.
- [ ] Validate plan, longitudinal profile, cross-sections, drawn traces, multi-cave view, PDF/DXF/project exports. Compare independent expected measurements.
  - Implemented metric separation, exact end stations, missing-data handling, shared profile lines and synthetic numerical cases; see [metric validation](METRIC_VALIDATION_2026-12-18.md). Live QGIS 3.40.6 synthetic layout and DXF smoke tests passed; see [layout validation](LAYOUT_VALIDATION_2026-12-19.md). Full real-world and workflow validation remains.
- [x] Confirm install, enable, run, unload and re-enable on a clean **Linux desktop** profile: exact 1.2.4 archive and native QGIS Desktop 3.40.11 installer; 44 checks passed. [Evidence](DESKTOP_VALIDATION_2026-12-20.md).
- [x] Repeat exact 1.2.4 desktop verification on **macOS**: author-provided QGIS Desktop 3.40.5 Darwin x86_64 report, 44/44 checks passed in a disposable profile. [Evidence](DESKTOP_RESULT_MACOS_2026-12-20.json).
- [x] Author-confirmed macOS synthetic WebGL manual smoke test: rendered 16,974 points, traverse start, free rotation, zoom, point size and traverse speed. [Evidence summary](DESKTOP_VALIDATION_2026-12-20.md#authors-macos-manual-3d-viewer-test--passed).
- [x] Windows native desktop verification of exact 1.2.4 candidate: 45/45 checks in QGIS 3.44.16 AMD64, successful R2 author-provided result. [Evidence](WINDOWS_VALIDATION_2026-12-21.md).
- [x] Author-confirmed Windows synthetic 3D viewer manual smoke test following rotation, zoom/pan, point size, virtual traverse, pause and speed instructions. [Evidence summary](WINDOWS_VALIDATION_2026-12-21.md#authors-windows-manual-3d-viewer-test--passed).
- [ ] Extend browser testing to other browsers/platforms, separately verify individual pan/pause/keyboard controls, network-disconnected use and large real surveys.
- [ ] QGIS 3.40 desktop verified on Linux/macOS, 3.44 on Windows. Test Windows specifically on minimum target 3.40 and broader target versions before claiming untested compatibility.
  - Use [the exact-ZIP desktop evidence check](DESKTOP_EVIDENCE_2026-12-28.md) to distinguish a passing report for another QGIS series or plugin archive from target coverage. This check does not execute QGIS or grant approval.
- [ ] Assess QGIS 4/Qt6 in a separate compatibility task. The current plugin entry point uses QAction imported from QtWidgets, and dialogs use exec_(); review Qt6 migration and all dependencies before changing metadata.
- [x] Reproducible small synthetic LAS fixture and expected results, generated by the live layout smoke script (no real cave location or private survey data).

## Stage 3 — distribution package

- [ ] Finalize compatibility and release version. Experimental candidate 1.2.4 prepared; Linux QGIS 3.40.6/3.40.11, macOS QGIS 3.40.5 and Windows QGIS 3.44.16 tested; broader target compatibility pending.
- [x] Update candidate changelog and ensure the built ZIP contains the package directory as its only top-level root, with metadata.txt, __init__.py, LICENSE and icon.
- [x] Inspect archive structure for hidden directories, cache files, private survey data, unexpected binaries, nested archives and vendored-license compliance. Candidate 1.2.4 ZIP contains 39 validated files and is below 25 MB. Limited custom AST, secret-pattern and archive check: 0 flags. Formal scanning completed; Bandit and detect-secrets locally clean in 1.2.4, lint review remains.
- [x] Candidate ZIP content compared byte for byte to source files; reproducible build script and current checksum in [terrain security validation](TERRAIN_SECURITY_2026-12-19.md). [Distribution migration](DISTRIBUTION_MIGRATION_2026-12-19.md) prepared: current development branch source tree excludes the tracked ZIP; stable 1.1 feed points to the verified version-specific Release asset in staging. Main and live feed unchanged.
- [x] Publish the explicitly approved stable 1.1 asset on GitHub Releases; verify GitHub's SHA-256 and actual downloaded bytes; update staged feed to the version-specific Release asset.
- [x] Verify anonymous external download: exact stable ZIP and staged feed matched (20 December).
- [ ] Verify clean desktop installation; merge only after separate author approval. Keep the existing repository URL and stable version.
- [x] Run formal local Bandit, detect-secrets and Flake8 checks; record versions, commands and findings. [Formal validation](FORMAL_VALIDATION_2026-12-20.md): 0 medium/high Bandit findings, 20 low; 0 potential secrets; 2,413 lint findings.
- [x] Correct/retest the twenty previously flagged B110/B112 paths. [1.2.4 validation](FAILURE_DIAGNOSTICS_2026-12-20.md): Bandit 0 findings, detect-secrets 0; 94 tests and 36 lifecycle checks passed.
- [ ] Review remaining 2,407 Flake8 findings and dependency advisories; QGIS's own security results still determine submission eligibility.
- [x] Install the **exact 1.2.4** candidate ZIP using the native installer in full Linux QGIS Desktop 3.40.11 with isolated profile; 44 checks passed, including installed byte comparison and synthetic export.
- [ ] Verify desktop installation of stable 1.1 through the staged external repository feed; separate from passed candidate desktop checks.

## Stage 4 — author approval and official submission

- [x] Produce a pre-submission readiness report with evidence, limitations and the tested ZIP checksum: [1.2.3 security preflight](SECURITY_PREFLIGHT_2026-12-19.md). **Not ready for upload** until the remaining gates are completed.
- [ ] Obtain explicit author approval before merging/publishing; sign in to the official portal and upload only the approved package.
- [ ] Inspect automated QGIS security scan; remediate critical findings and submit a new version if required.
- [ ] Respond to reviewer feedback and verify installation via the official plugin manager after approval.

The checked boxes in stage 1 reflect source/documentation preparation, not confirmation of runtime behavior or official acceptance.
