# Native macOS validation — candidate 1.2.5 (2026-12-31)

**PASS** on both Apple Silicon (arm64) and Intel (x86_64). QGIS Desktop **3.44.16-Solothurn** on hosted macOS 15, with the exact candidate ZIP SHA-256 `f28275c40d7635ca148ab386b6fcc57c982f256ee89bc3506d92655cbd01ae8f`. No plugin runtime source changed; the 40 candidate files were checked against the Git tree by blob hashes and the exact ZIP was rebuilt on the workflow's Ubuntu job, with a matching SHA-256.

## Evidence

- [Successful workflow run 52914720132](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/52914720132), commit `4f8f1eb7c7fb5829868d6c0704738bf243076f60`.
- Apple Silicon job 163820387251, native machine reported `arm64`, [archived report](MACOS_RESULT_125_ARM64_2026-12-31.json): **51/51 checks**, passed. [Job](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/52914720132/job/163820387251).
- Intel job 163820387260, native machine reported `x86_64`, [archived report](MACOS_RESULT_125_INTEL_2026-12-31.json): **51/51 checks**, passed. [Job](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/52914720132/job/163820387260).
- Both reports record NumPy 2.5.2 and SciPy 1.18.0, installed module origin verified, exact ZIP byte match, native QGIS ZIP installer, actual application UI, isolated profile, Italian/English lifecycle, and section checkbox enabled by default and reversible. Both ran ten 1.2.5 section regression cases plus live automatic isolation, opt-out, manual override, audit totals and preserved metrics.
- Identical synthetic results: 16,974 points, plan axis 10.30 m, observed depth 2.04 m, five sections, four PDF sheets, three editable DXFs, 26 valid project layers, no WMS and HTML with embedded points; structured warnings empty. The interactive WebGL browser behavior was not tested.
- Non-blocking QGIS/Qt log warnings: font alias/Open Sans, null QAction and window position. GitHub Actions also emitted Node runtime deprecation warnings. Neither job failed.
- Separate local Linux PyQGIS/Qt fixture re-run of the expanded checks against the recovered exact library ZIP: **55/55**, QGIS 3.40.6, including the ten selection regressions and integration. This is supplementary, not native Mac evidence.

## Remaining

The author reports that Windows collaudo has been performed; request that exact 1.2.5 Windows desktop_result.json to document its machine, QGIS version, actual checks and SHA-256. Previous 1.2.4 evidence is not substituted. These Mac tests are genuine hosted desktop runtime tests, not tests on the author's own computer; manual visual verification, real-survey checks on the target OS and browser WebGL remain separate. Formal security/lint rescans and official QGIS repository submission/approval remain pending. Only tests and documentation were added; stable 1.1 and main, and the 1.2.5 plugin itself remain unchanged. No merge or publication.

**Subsequent validation (2026-12-31):** [Native hosted Windows x64 desktop validation](WINDOWS_VALIDATION_125_2026-12-31.md) independently passed 51/51 on the same candidate; the author's own report remains unacquired.
