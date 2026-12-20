# Formal validation — SpeleoMapGenerator 1.2.3

**20 December 2026 — historical 1.2.3 validation; not submitted to QGIS.** See the subsequent [1.2.4 remediation and revalidation](FAILURE_DIAGNOSTICS_2026-12-20.md).

The tested artifact was the archived `SpeleoMapGenerator_1.2.3_candidate.zip` (324,514 bytes, 38 files), SHA-256 `0d755a9171f80b4d12f50613ebff92b3091857e963c2791c46cb2df28d07264e`. No candidate source, version or release was changed during this validation.

## Formal local scans

The scanners were installed in a disposable Python 3.12.16 virtual environment on Linux. Reproduction (use a new report directory):

```bash
python3 -m venv .scanner-venv
source .scanner-venv/bin/activate
python -m pip install bandit==1.8.6 detect-secrets==1.5.0 flake8==7.3.0
bash scripts/run_formal_security_checks.sh /path/to/SpeleoMapGenerator_1.2.3_candidate.zip /path/to/new-report-dir
```

| Scanner | Result | Exit status |
|---|---|---|
| Bandit 1.8.6 | 0 high, 0 medium, 20 low; 0 scanner errors | 1 (findings) |
| detect-secrets 1.5.0 | 0 potential secrets in scan | 0 |
| Flake8 7.3.0 | 2,413 findings | 1 (findings) |
| Custom preflight | 0 flags | Passed |

The total Flake8 findings include 1,838 E501 (line length), 269 F401 (unused import), 134 F405 (names potentially defined by star imports), 60 E702 and 112 other findings. No F821, F822, F823, E902 or E999 were reported. Four F811 findings refer to duplicated terrain-helper imports in separate scopes in `speleomap_engine.py`. Review star imports and unused definitions individually rather than apply a blanket auto-fix. There is no claim of lint compliance.

### Bandit review and improvement priorities

All 20 findings were reviewed in their source context: 18 B110 and 2 B112. There are no suppressions added for this validation. The [QGIS rule reference](https://plugins.qgis.org/docs/security-scanning/rules) classifies both B110 and B112 as warnings. They concern exceptions which can hide failed operations. Warnings must not be interpreted as proof of exploitability or as harmless by default.

| File / original lines | Priority for next candidate |
|---|---|
| `smg_insieme.py:687` | High — report failure to remove a generated LAS. |
| `smg_insieme_dialog.py:178` | High — report a survey part skipped because metadata extraction failed. |
| `speleomap_engine.py:1254` | High — warn when saving the parameters needed for the combined survey fails. |
| `speleomap_engine.py:661` | High — report failure to transform the access coordinate. |
| `smg_terrain.py:260`, `smg_union.py:191` | High — report unreadable DEM or omitted terrain context. |
| `smg_qgz.py:83` | Medium — report inability to preserve layer ID during project export. |
| `smg_export_dxf.py:37` | Medium — verify behavior if requested DXF symbology is unavailable. |
| `smg_layout.py:199,209,216,240,262,330,335,348,381`, `smg_terrain.py:127,377`, `speleomap_engine.py:1028` | Lower — document/report compatibility fallbacks for legend, table, picture, map link, label and rendering styles. |

Prioritize diagnosable failures with targeted regression tests; preserve optional style compatibility. Avoid logging private file paths/coordinates unnecessarily. The 1.2.3 ZIP remains byte-identical; changes require a new version and revalidation.

The official repository's [scanner tools and policy](https://plugins.qgis.org/docs/security-scanning/tools) remain authoritative. These local runs are not an official QGIS scan, a dependency vulnerability audit or evidence of acceptance.

## Public stable distribution — anonymous verification passed

On 20 December, two independent client requests (curl and Python urllib through the existing distribution verifier, with no login/token supplied) successfully downloaded the public stable [v1.1 Release asset](https://github.com/Stratos915/SpeleoMapGenerator/releases/download/v1.1/SpeleoMapGenerator.zip). The 281,520 downloaded bytes matched the original stable backup byte for byte: SHA-256 `7441cb46038d7a7b9ac3a76b182d667f9e391aa304e7a8528e5f7d6bc8b262ee`. The verified generated feed matched the staged XML byte for byte. Main and the live feed are unchanged; the historical stable archive is not the hardened experimental candidate.

## Desktop validation — not completed

Existing candidate evidence: [security preflight](SECURITY_PREFLIGHT_2026-12-19.md) (74 unit tests, 36 lifecycle checks with the real QGIS Python loader/Qt menu fixture, live layout, terrain and localization smoke tests). These were not a desktop Plugin Manager run.

QGIS 3.40.6-Bratislava Linux full desktop was attempted three ways: normal startup without a display was rejected; Qt offscreen startup with a dummy display terminated before running the lifecycle script; Xvfb 21.1.16 could not establish its local display socket. No desktop lifecycle report was generated. This is an environment limitation, not evidence that the plugin crashes. No production profile or user's Mac was changed.

For the next full desktop check use the existing lifecycle script and the exact ZIP, in a **fresh separate profile**, closing existing desktop instances first. On macOS first verify the QGIS executable path (generally `/Applications/QGIS.app/Contents/MacOS/QGIS` or the installed QGIS LTR app bundle). Use an explicit new empty test directory, its absolute path, and the script retrieved from this branch:

```bash
export SMG_CANDIDATE_ZIP="/absolute/path/to/SpeleoMapGenerator_1.2.3_candidate.zip"
export SMG_TEST_RESULT="/absolute/path/to/new-test-dir/desktop_result.json"
"/path/to/QGIS.app/Contents/MacOS/QGIS" --noplugins --noversioncheck --nocustomization --nologo \
  --profiles-path "/absolute/path/to/new-test-dir/profiles" --profile candidate123 \
  --code "/absolute/path/to/qgis_candidate_lifecycle.py"
```

This command is a proposed test, not yet validated on macOS. Obtain `desktop_result.json`, confirm the SHA and passed status, then manually validate the synthetic survey, PDF/DXF, standalone 3D viewer, and stable feed in isolated profiles. Linux desktop and Windows checks remain pending.

## Submission gate

Do not merge the draft PR or publish the experimental archive. Correct/verify the flagged exception paths, complete desktop and cross-platform validation and check the exact package used for the submission. Obtain author approval for the final candidate and distribution cutover. The QGIS portal automated scan and reviewer decision are independent of these local results.
