# Official QGIS plugin repository — publication readiness

**31 December 2026 · exact candidate 1.2.5 (experimental), preparation only.** Author approved source alignment, subject to continuity checks; official QGIS submission remains separate. [Current pre-publication report](PREPUBLICATION_125_2026-12-31.md) and [native Mac](MACOS_VALIDATION_125_2026-12-31.md), [native Windows](WINDOWS_VALIDATION_125_2026-12-31.md), [section isolation](SECTION_SELECTION_2026-12-22.md) evidence.

## Verified technical gates
- [x] Exact package 40 files, 330,721 bytes; SHA-256 `f28275c40d7635ca148ab386b6fcc57c982f256ee89bc3506d92655cbd01ae8f`. Reproducible, source identical in the development branch, valid root/metadata/license/icon, no hidden generated files, executable binaries or nested ZIP; size <25 MB.
- [x] English description and about, IT/EN documentation, changelog, public GitHub repository and tracker, GPL v2+ with MIT notices, explicit QGIS 3.40–3.99 and NumPy/SciPy.
- [x] Synthetic example, [English guide](USER_GUIDE_EN.md), [Italian guide](USER_GUIDE_IT.md), and 1.2.5 [section selection](SECTION_SELECTION_2026-12-22.md).
- [x] Native Windows x64 hosted QGIS 3.44.16 51/51; macOS 15 arm64 and Intel 51/51 each; Linux native QGIS Desktop 3.40.11 51/51; QGIS 3.40.6 Qt/PyQGIS fixture 55/55.
- [x] Automated offline Chromium WebGL software-rendered test in both languages: 23/23 each (basic camera/UI/route/controls, no JS errors or remote traffic).
- [x] Formal Bandit and detect-secrets scans: zero reports; preflight zero flags; Flake8 2,441 non-blocking quality findings (not lint-clean).
- [x] Inventory runtime deps: NumPy and SciPy, QGIS/GDAL and bundled MIT JS; 4/4 inventory tests after matching 1.2.5 eager SciPy imports. Version-specific OSV query and independent NVD review documented; not comprehensive.
- [x] Review similar QGIS plugins and distinguish LAS-based output from LRUD/Toporobot workflows.
- [x] Existing 1.1 Release artifact verified byte-identical; source-only tree and stable 1.1 feed validated.

## Before upload
- [x] Author approves source-only alignment (31 December 2026), preserving stable feed 1.1 and immutable release.\n- [x] Staged external-feed install of 1.1 and anonymous download verified: native QGIS Desktop 3.40.11 (14/14) and exact 1.2.5 (51/51); [source alignment evidence](SOURCE_ALIGNMENT_125_2026-12-31.md).\n- [x] Post-cutover verification: live `main/plugins.xml` matched the prevalidated staged feed and the same exact stable 1.1 Release ZIP; [live verification](SOURCE_ALIGNMENT_125_2026-12-31.md#live-public-verification). [Migration and rollback](DISTRIBUTION_MIGRATION_2026-12-19.md).
- [x] Candidate status experimental=True; exact ZIP rebuilt on GitHub Actions and native installer confirmed identical source and installed files. If runtime/metadata changes, increment version and rerun checks.
- [ ] Review remaining non-blocking Flake8 issues and older three.js dependency; advisory on unused external model loaders described in the current report. No blanket suppressions.
- [ ] Targeted validation still desirable: native Windows minimum 3.40, GPU/browser/manual controls on Mac and Windows, Firefox/Safari, larger real scans and independent survey controls; no claim that all environments or geometry validated. QGIS 4 migration is a separate task.
- [ ] Author approves official submission as experimental; sign in using OSGeo ID. Verify version uniqueness and inspect portal's own security results (critical issues require remediation/new version).
- [ ] Respond to official reviewer feedback, verify official Plugin Manager installation after approval.

Historical status and evidence: [formal 1.2.3 validation](FORMAL_VALIDATION_2026-12-20.md), [1.2.4 remediation](FAILURE_DIAGNOSTICS_2026-12-20.md), [1.2.4 native desktop](DESKTOP_VALIDATION_2026-12-20.md) and [Windows](WINDOWS_VALIDATION_2026-12-21.md). The historic test evidence is not substituted for the current candidate. Official sources: https://plugins.qgis.org/docs/publish · https://plugins.qgis.org/docs/approval · https://plugins.qgis.org/docs/security-scanning/tools · https://plugins.qgis.org/docs/migrate-qgis4.


The [exact-ZIP desktop evidence checker](DESKTOP_EVIDENCE_2026-12-28.md) is retained from the independent preparation branch; historical 1.2.4 results do not count as 1.2.5 evidence.
