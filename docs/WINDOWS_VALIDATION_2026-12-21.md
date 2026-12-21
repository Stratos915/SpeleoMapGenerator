# Windows desktop validation — 21 December 2026

**Candidate 1.2.4, exact SHA-256 `85221df7d5292f0d02e248fbb3c8bbf8c696276004d5ce54c360de678864bc8e`. First run incomplete/failed; the subsequent R2 run passed 45/45 checks (see below).**

## Author-provided first Windows result

QGIS Desktop 3.44.16-Solothurn, Windows AMD64. The author supplied the actual JSON report from the disposable-profile test, following an earlier Windows batch-launch path-quoting error (the `C:\Program Files` path had been split). Calling the QGIS LTR batch launcher with proper quoting allowed QGIS to start. Seven checks passed: profile freshness, hash, NumPy/SciPy imports, installer destination isolation, native extraction, exact installed bytes and plugin enabled. The next assertion failed: runtime import path did not satisfy the original comparison. No UI or synthetic output checks completed.

```json
{
  "mode": "desktop QGIS",
  "zip_sha256": "85221df7d5292f0d02e248fbb3c8bbf8c696276004d5ce54c360de678864bc8e",
  "qgis": "3.44.16-Solothurn",
  "os": "Windows",
  "machine": "AMD64",
  "checks": [
    "fresh desktop profile contains no previous candidate",
    "exact expected ZIP SHA-256 confirmed in QGIS",
    "NumPy and SciPy runtime dependencies import with recorded versions",
    "desktop profile isolation verified before native installer",
    "QGIS ZIP extraction created plugin",
    "installed files equal exact ZIP",
    "plugin enabled"
  ],
  "runtime_dependencies": {
    "numpy": "2.5.4",
    "scipy": "1.18.1"
  },
  "passed": false,
  "error": "Traceback (most recent call last):\n  File \"<string>\", line 286, in finish\n  File \"<string>\", line 155, in run\n  File \"<string>\", line 58, in check\nAssertionError: runtime imports installed plugin, not source checkout\n"
}
```

The screenshot also showed an extracted `SpeleoMapGenerator` source directory beside the original kit; an import from this directory is a plausible cause, but the original result did not record actual module paths. Another plausible cause is asymmetric path normalization in the original harness. Neither is confirmed. The check is not waived.

## Revised Windows kit R2

- Retain the exact 327,825-byte candidate ZIP, unchanged; no plugin source or stable release change.
- Use `call` for the detected QGIS .bat launchers (preserve quoted Program Files path), create a fresh test directory and launch from it, refuse a colocated extracted source directory.
- Compare the resolved imported `__init__.py` path directly with the resolved expected installed `__init__.py` path; explicitly record the two local paths and the match flag. A mismatch still fails. Review/redact local paths before publicly archiving a future report.
- Retain isolated profile and installation-destination guards, exact SHA-256 check, 45 expected Windows desktop checks including runtime dependency versions.
- R2 fixture independently executed with Linux QGIS 3.40.6 offscreen: 49 checks passed, correct resolved installed import and exact archive. At this initial R2 preparation stage the native Windows launcher had not yet been executed; see subsequent result.

The original failed run remains part of the evidence; see successful rerun below.

## Author-provided R2 native Windows run — passed

On 21 December 2026 the author supplied the successful R2 desktop JSON report: [machine-readable result](DESKTOP_RESULT_WINDOWS_2026-12-21.json). Local path prefixes were replaced with the same placeholder in both import-path fields before public archiving; original paths were exactly equal, and `matches_installed` was true. **45/45 checks passed**, `passed: true`, on QGIS Desktop 3.44.16-Solothurn, Windows AMD64, NumPy 2.5.4 and SciPy 1.18.1. The exact candidate SHA-256 matches Linux and macOS results. Native install in disposable profile, installed bytes, enabled plugin, correct module origin, Italian/English lifecycle, unload/re-enable and synthetic output checks all passed.

Synthetic export: 16,974 points, plan axis 10.30 m, observed depth 2.04 m, five sections, four PDF sheets, three editable reopenable DXFs, embedded 3D HTML data, 26 valid QGZ layers and no remote WMS provider, synthetic warnings empty. Browser WebGL interaction on Windows was not tested by this automated run.

This completes the tested Windows native desktop candidate smoke test, alongside Linux 3.40.11 and macOS 3.40.5. The successful R2 rerun establishes correct import origin for that run, but does not prove which specific cause accounted for the first failure. Further real-survey comparisons, view/output and broader browser checks, stable-feed desktop validation, lint/dependency advisory review, author approval and the official QGIS repository decision remain outstanding. No candidate code change, merge, or official submission.
