# Native Windows validation — candidate 1.2.5 (2026-12-31)

**PASS**: QGIS Desktop **3.44.16-Solothurn**, native AMD64 process on a GitHub-hosted Windows Server 2022 Datacenter x64 VM (build 20348). Exact candidate ZIP SHA-256 `f28275c40d7635ca148ab386b6fcc57c982f256ee89bc3506d92655cbd01ae8f` matches the already tested macOS package. No plugin runtime source changed.

## Evidence

- [Successful workflow run 53010873425](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/53010873425), commit `6951a2a9cc98fc8989987aaa312ebc3f2f938853`.
- [Native desktop job 164140212799](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/53010873425/job/164140212799): **51/51 checks**, passed. [Archived JSON report](WINDOWS_RESULT_125_X64_2026-12-31.json) records the actual installed runtime, not a Linux simulation.
- QGIS official standalone MSI `QGIS-OSGeo4W-3.44.16-1.msi`, installed after matching the official SHA-256 `6d1dc453ab537b2bba53194e6d240d9aa56e04d4a08b6194aebc2c0176562621`. Native QGIS launcher used with safe quoting and isolated profile. QGIS closed normally after reporting.
- NumPy 2.5.4; SciPy 1.18.1. Native ZIP installation, byte-identical installed files, runtime import from installed package, Italian/English lifecycle, all three dialogs, section filter default and reversible, ten 1.2.5 regression cases and integration for automatic isolation, opt-out, manual override, audit totals and invariant metrics.
- Synthetic outputs: 16,974 points, plan axis 10.30 m, observed depth 2.04 m, 5 sections, 4 PDF sheets, three editable DXFs reopened, 26 valid project layers, no WMS, and standalone 3D HTML with embedded points. Structured warnings: none. WebGL interaction not tested.
- Five separate disposable profile guard unit tests passed during package build. GitHub Actions emitted non-blocking Node deprecation warnings.

## Scope and next steps

The author previously performed a Windows PC test. The original personal-PC report is not required for this independent hosted Windows runtime evidence; this report is **not** from the author's Windows 11 PC and does not claim Windows 11-specific or GPU/manual validation. The same candidate also passed [native macOS ARM and Intel validation](MACOS_VALIDATION_125_2026-12-31.md) and Linux PyQGIS/Qt fixture tests. Real-survey target-OS verification, interactive browser WebGL, formal security/conformity rescans and QGIS submission/approval remain pending. Only validation workflow and documentation were added; main, stable and 1.2.5 runtime package unchanged. No merge or publication.
