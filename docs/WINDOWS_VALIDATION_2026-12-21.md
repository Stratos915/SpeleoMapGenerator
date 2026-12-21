# Windows desktop validation — 21 December 2026

**Candidate 1.2.4, exact SHA-256 `85221df7d5292f0d02e248fbb3c8bbf8c696276004d5ce54c360de678864bc8e`. First run incomplete/failed; not a Windows compatibility pass.**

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
- R2 fixture independently executed with Linux QGIS 3.40.6 offscreen: 49 checks passed, correct resolved installed import and exact archive. Native Windows R2 launcher not yet executed; user must retry.

Windows desktop and full publication gates remain open. No merge or QGIS submission.
