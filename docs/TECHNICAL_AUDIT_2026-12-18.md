# Technical pre-publication audit — 2026-12-18

Baseline: preparation branch commit 958ecb1339ac2c713adf0e1816f0a68d16c76154.
Purpose: remove concrete release blockers without changing the stable branch.

## Evidence and changes

| Priority | Finding | Action / status |
|---|---|---|
| High | Three different LAS point readers did not consistently check header bounds, compression, record length, count, finite scale/offset or file truncation. | Added one shared validator and integrated it into map, multi-cave and 3D point reading; headless regression tests use generated LAS 1.2/1.4 points, including truncated and invalid inputs. |
| High | When vendored JS was absent, the 3D exporter downloaded code and wrote it into the plugin directory or generated HTML with remote script URLs. | Uses the two bundled scripts only. Missing or short scripts produce a clear error; no remote fallback. |
| High | User-provided cave/station strings were inserted directly into an inline script as JSON, and sequential template replacements could interpret placeholders inside inserted data. | Escape HTML-sensitive characters in JSON and use one-pass substitution. Regression includes a script-closing string and literal placeholder. |
| High | Vendored three.js and OrbitControls had no full MIT license notice in the vendor directory. | Both file Git blob SHAs matched the upstream mrdoob/three.js r147 files (three.min.js 8dc08f72d829a1b0417f0f2568b84b20b59ec81a; OrbitControls e414ce2db74ac5f8867e7bff1efed42d5238dd2d). Included the exact upstream LICENSE in vendor/LICENSE-threejs. |
| Medium | Metadata icon.png pointed to a zero-byte file. | Replace with an original provisional 96 × 96 PNG icon, verified readable. |

## Dependency and package inventory

All 22 original Python modules were retrieved at the preparation branch and their Git blob identities checked. Python 3.12.16 parsed and compiled all 22. Static imports identify NumPy, SciPy, QGIS/PyQt and GDAL/osgeo; no laspy import. Availability of these libraries within each target QGIS Python installation has not been tested. Source contains GPL LICENSE and two vendored JavaScript files under MIT. The packaged stable ZIP is present in dist but was not downloaded, opened, rebuilt or submitted; no claim about its contents.

## Open blockers / next audit

- **CRS correctness:** single-cave dialog initializes EPSG:32633 and can retain it when a LAS does not declare a CRS. The existing message does not require confirmation for an undeclared CRS; coordinate labeling can be wrong. The raw readers do not validate or transform the CRS. Existing WKT/GeoTIFF EPSG readers are duplicated and limited (including a 64 KiB scan limit in the multi-cave reader); review horizontal vs vertical CRS, geographic/metric units, and explicitly confirmed local coordinates with PyQGIS before allowing metric exports. Absolute orientation, accuracy and georeferencing require independent controls.
- **LAS writer:** the multi-cave writer uses fixed 0.0001 scale with signed 32-bit coordinates and copies metadata; check for overflow at large extent, correct point counts/return counts, VLR/EVLR handling and source CRS. Current change only validates input records.
- **Memory:** whole-cloud reads and multi-cave processing can still allocate substantial RAM, even with a valid LAS. Test representative large files and use bounded processing where possible.
- **Optional remote terrain services:** source includes GDAL network access, basemap endpoints and an HTTP LiDAR-index endpoint. Verify availability, attribution, data disclosure/coordinate extent, user consent, proxy behavior and offline alternatives. No network request was exercised in this audit.
- **ZIP input:** terrain module uses extractall() on downloaded/user-supplied terrain ZIPs. Review extraction bounds, allowed paths/file types, resource limits and cache reuse; do not treat this static observation as a proven arbitrary-path vulnerability.
- **QGIS 4/Qt6 and platform checks:** QAction import/dialog APIs and GDAL binding behavior require real QGIS runtime tests. No QGIS/PyQt or Bandit is available in this test environment.
- **No completed functional QGIS validation:** PLAN/SECTION, profile, DXF/PDF/QGIS outputs, UI, install/unload, 3D browser rendering and scanner findings still require dedicated tests. Headless HTML smoke test used local stub library content; actual vendored hashes were independently compared upstream.
- **Release:** version stays 1.1 on this preparation branch; do not reuse the previous ZIP or update the public feed. Select new version and rebuild only as part of the approval candidate.

## Reproducible checks

From the repository root in an environment with Python 3 and NumPy:

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q SpeleoMapGenerator tests
```

19 headless regression tests passed (LAS validation, coordinates, RGB, sample, no remote fallback, JSON escaping, generated HTML smoke test). This is not a functional QGIS or browser test. The tests generate temporary synthetic coordinates and contain no real cave data.

Sources:
- ASPRS LAS specification 1.4 R15: https://www.asprs.org/wp-content/uploads/2021/04/LAS_latest.pdf
- Upstream MIT license: https://github.com/mrdoob/three.js/blob/r147/LICENSE
- QGIS publication requirements: https://plugins.qgis.org/docs/publish
- QGIS security scan documentation: https://plugins.qgis.org/docs/security-scanning
