# Real-survey validation — 22 December 2026

**Outcome: export and runtime smoke test passed; geometric validation partial.**

Exact experimental v1.2.4 candidate SHA-256 `85221df7d5292f0d02e248fbb3c8bbf8c696276004d5ce54c360de678864bc8e`. All extracted files compared against the ZIP. Engine run in an isolated offline QGIS 3.40.6/Linux profile, using an existing user-provided real LAS and matched reference axis and profile layers. No source changes and no reprojection. The original survey and detailed results are kept privately; no location, coordinates, input identifiers or raw survey data are included here.

- Over one million LAS points processed. Declared metric horizontal CRS; vertical datum and absolute geographic alignment not independently validated.
- Imported reference axis agreed exactly with independent polyline-length calculation (this is not an automatic-axis test).
- Comparison against 41 existing profile stations from a previous calculation on the same cloud: median absolute floor/roof differences approximately 3/5 cm, median clearance difference 8 cm. On the common interval, the sampled floor trace differed by about 9 cm and net elevation change by about 1 cm. Local differences were appreciably larger, including up to about 48 cm in clearance. No predetermined tolerance or independent field control was used; these are method-comparison statistics only.
- Full floor sample coverage; exported PDF (five A3 sheets), three editable DXFs reopened with OGR, a QGZ reopened with 26 valid layers and no WMS, CSV/JSON, Survex/Compass and offline HTML with embedded point data. The real HTML was not interactively tested; Survex/Compass import was not tested.
- Visual inspection of all PDF pages found sections containing disconnected/other nearby geometry when the input includes adjacent structures and a winding passage. This is a geometric quality limitation, not an export failure. Do not mark the sections independently validated. Improve passage-specific point selection and section filtering or explicitly require a suitable separated/cropped input; test on winding and multi-level fixtures and on a real survey before claiming broad geometric validation.
- The full floor-path estimate, station chord lengths and plan chainage remain distinct quantities; no claim of total cave development or independent depth accuracy is made.

Next: resolve transverse-section selection ambiguity, add regression fixtures, then repeat the real-survey comparison and manual viewer test. Independent field controls, other workflows, remaining lint/dependency review and official QGIS decision are pending. Keep the candidate, stable archive/feed and main unchanged. No merge or official QGIS submission.
