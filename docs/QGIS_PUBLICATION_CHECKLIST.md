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
- [ ] Full English UI or translation resources; retain Italian localization.
- [ ] Add a practical user manual and screenshots from a verified run.

## Stage 2 — code and regression review

See [technical audit of 2026-12-18](TECHNICAL_AUDIT_2026-12-18.md) for evidence and pending blockers.

- [x] Initial static inventory and syntax check of all original Python modules.
- [x] Shared LAS record bounds validation, offline bundled JavaScript and safe viewer JSON; 19 headless synthetic tests passed.
- [x] Verified both vendored JavaScript blobs against upstream r147, included the MIT notice and replaced the empty icon with a readable provisional PNG.
- [ ] Validate the above fixes in a clean QGIS installation and in a browser with the bundled libraries.

- [ ] Inventory plugin source, data files, vendored libraries and license notices.
- [ ] Audit imports, error handling, path handling, temporary files, external calls, and private-data exposure.
- [ ] Review geometry/CRS/unit checks; never assign an assumed CRS without explicit user confirmation.
  - Implemented shared LAS CRS preflight in the candidate; see [CRS validation](CRS_VALIDATION_2026-12-18.md). 33 headless tests passed, live QGIS test skipped. Leave this item open until runtime and independent measurement checks pass.
- [ ] Validate plan, longitudinal profile, cross-sections, drawn traces, multi-cave view, PDF/DXF/project exports. Compare independent expected measurements.
  - Implemented metric separation, exact end stations, missing-data handling, shared profile lines and synthetic numerical cases; see [metric validation](METRIC_VALIDATION_2026-12-18.md). 45 headless tests passed, live QGIS still untested.
- [ ] Confirm install, enable, run, unload, re-enable without crashes in a clean QGIS profile.
- [ ] Test QGIS 3.40 on macOS, Windows and Linux; report exact versions and whether tests were run. Do not claim compatibility without evidence.
- [ ] Assess QGIS 4/Qt6 in a separate compatibility task. The current plugin entry point uses QAction imported from QtWidgets, and dialogs use exec_(); review Qt6 migration and all dependencies before changing metadata.
- [ ] Create a small synthetic LAS example and documented expected results (no real cave location or private survey data).

## Stage 3 — distribution package

- [ ] Bring the minimum supported version and tested compatibility into agreement; choose a fresh release version following semantic versioning.
- [ ] Update changelog and ensure the built ZIP contains the package directory as its only top-level root, with metadata.txt, __init__.py, LICENSE and icon.
- [ ] Inspect archive for hidden directories, cache files, credentials, private data, unexpected binaries, nested archives and vendored-license compliance. Keep archive within 25 MB.
- [ ] Verify the archive corresponds exactly to the candidate source revision; do not reuse the existing dist ZIP after metadata changes. Preserve existing external distribution until a safe migration to release artifacts is agreed.
- [ ] Run security and formatting checks locally when available (e.g. Bandit, secret detection); record exact commands and findings. QGIS's own security results still determine submission eligibility.
- [ ] Install the **exact** candidate ZIP in a clean QGIS profile and execute regression checks.

## Stage 4 — author approval and official submission

- [ ] Produce a final readiness report with evidence, limitations and the tested ZIP checksum.
- [ ] Obtain explicit author approval before merging/publishing; sign in to the official portal and upload only the approved package.
- [ ] Inspect automated QGIS security scan; remediate critical findings and submit a new version if required.
- [ ] Respond to reviewer feedback and verify installation via the official plugin manager after approval.

The checked boxes in stage 1 reflect source/documentation preparation, not confirmation of runtime behavior or official acceptance.
