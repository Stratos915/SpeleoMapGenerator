# Experimental 1.2.5 — Conservative automatic transverse section isolation

Date: 22 December 2026. Base: exact 1.2.4 candidate (SHA-256 `85221df7d5292f0d02e248fbb3c8bbf8c696276004d5ce54c360de678864bc8e`). New 1.2.5 ZIP: 40 files, 330,721 bytes; SHA-256 `f28275c40d7635ca148ab386b6fcc57c982f256ee89bc3506d92655cbd01ae8f`. No original LAS changes or stable feed update.

## Method and limitations
The existing slice plane and chainage gate are unchanged. Occupied 0.10 m transverse/vertical cells form a sparse connected graph with links <=2.1 grid cells. A central anchor uses points within 0.22 m of the 2D plan axis. A single supported anchor (>=30 points, >=3 central points, extends on both lateral sides, >=0.30 m high) permits exclusion of other disjoint components only when a bounding interval is separated by >0.30 m and the component has no central points. Nearby or overlapping fragments are preserved. Multiple substantial central components, unsupported anchors or oversized grids retain all points (ambiguous); two flat bands representing an open floor/roof-only scan remain unmodified. Fully connected or touching adjacent geometry cannot be reliably separated by this method. The method is a heuristic, not a proof of passage identity, nor a 3D georeferencing correction.

The main dialog has a bilingual enabled-by-default option; disabling it retains all points in the existing slice. User-drawn section traces always retain the original slice. Combined-survey regeneration uses the engine default. Review marks (* filtered, ? ambiguous) are shown in section labels, a structured warning is displayed, and a per-cut CSV records status, component count, and raw/used/excluded point counts. The plan-trace layer records the selection status. Insufficient-data or invalid cuts are recorded even when not rendered. The full LAS, plan outline, profile and metrics are not filtered by this feature. Use manual traces or independently separated inputs for ambiguous or multi-level cases.

## Validation
- All 104 unit/regression tests passed against files extracted from the exact candidate ZIP (10 new section tests; lateral distractor including a larger component, shifted/shuffled input, vertical stacking, an actual tight U bend with broad chainage overlap, near fragment, sparse/no-anchor and extreme extent cases).
- Live QGIS 3.40.6/Linux synthetic layout checks: grid on/off, 4/5 A3 sheets, 26 valid project layers each, DXF/frame/grid and decimal labels; all passed.
- New synthetic QGIS end-to-end checks: automatic retention of target and exclusion of neighboring passage, opt-out restores all points, manual trace unaffected, CSV totals and identical numerical metrics; passed.
- Installed exact ZIP into a disposable PyQGIS/Qt menu fixture, 49/49 lifecycle and synthetic export checks passed. This is not a native desktop Windows/Mac test of 1.2.5.
- Private real survey repeated with the same matched axis and LAS, parameters and QGIS version as prior 1.2.4 report. All 20 sections rendered; 4 marked filtered, 16 unchanged. 12,233 of 100,853 slice-point occurrences excluded from those section drawings only. Visual inspection confirms removal of separated clusters in the previously problematic cuts. Remaining connected complex geometry still requires operator interpretation; no independent field measurements.
- The profile, station, derived traverse CSVs and metrics JSON are byte-identical to 1.2.4 for this test. All 3 DXFs reopen, PDF 5 pages, QGZ restored with 26 valid layers and no WMS, embedded standalone HTML created. Real WebGL interaction and external CAD/Survex/Compass applications not separately tested.
- All source files in 1.2.4 matched the base Git tree by blob hashes. Only 5 plugin files have changed/been added. Existing native 1.2.4 Windows/Mac/Linux results do not transfer to 1.2.5; repeat native desktop and real viewer tests before publication. Formal security/lint rescans are not completed here. No merge, official submission or stable release.

Run unit tests: `QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest discover -s tests -p 'test_*.py'`.
Run new integration: `QT_QPA_PLATFORM=offscreen QGIS_PREFIX_PATH=/usr /usr/bin/python3 tests/run_qgis_sections_smoke.py`.

No private input, location, coordinates or raw geometry in this repository report.
