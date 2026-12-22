# User guide and demonstration validation — 2026-12-19

Documentation-only follow-up on experimental 1.2.1: no plugin runtime code, metadata, or distribution ZIP was changed. The exact candidate ZIP tested has SHA-256 `ec9fdb1e7fd06351251dd983974ddb8960370349593ee4fcf4bc4864bc35a486`.

The synthetic inputs were created with [the standard-library generator](../examples/generate_synthetic_example.py); no real survey data. In QGIS 3.40.6/Linux offscreen:
- LAS projection metadata decoded to EPSG:32633; the CSV WKT layer was valid with one line.
- The actual dialog was instantiated, LAS selected, axis selected, parameters set, screenshot captured.
- The candidate engine was invoked directly with the documented inputs/settings, with no terrain or online access; this is not a full desktop click-through test.
- Actual result: 16,974 points, axis 10.30 m, 3D estimated floor-trace length 10.500694 m, depth observed 2.04 m, 22/22 valid floor samples and 100% coverage, seven stations, five sections, four A3 PDF pages at 1:50 for plan, profile and sections.
- The plan illustration was rendered directly from the resulting PDF; the screenshot is a real Qt dialog. The bilingual guide explains differences from theoretical values (10.504 m, 2.06 m) and the scope of the estimates.
- Mac and Windows desktop testing, QGIS 4, full interface translations, end-to-end live terrain and real-world validation are still pending. No submission or approval is implied.
