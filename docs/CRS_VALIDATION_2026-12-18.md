# CRS preflight / Controllo georeferenziazione — 2026-12-18

## Summary

The release-preparation candidate no longer defaults a single survey to UTM 33N,
inherits the project CRS for a new survey, or allows a click-through override
of a conflicting LAS declaration. All three entry points use the same guard:
single survey (including terrain-index lookup), multi-survey (including preview,
existing group layers and connections), and drawn sections/profiles (including
loading the cloud and creating trace layers). The core generation functions also
validate before output side effects. User confirmation defaults to No.

- LAS 1.0–1.4: bounds-checked VLRs and LAS 1.4 EVLRs, only LASF_Projection
  metadata; GeoKeyDirectory and coordinate WKT record 2112, not math transform
  record 2111. Skip unrelated record payloads. Treat invalid/contradictory metadata
  differently from missing metadata.
- Resolve full WKT via QGIS, including horizontal/vertical components where present.
  Do not pick the last EPSG code in the WKT. Prefer the projected GeoTIFF key over its
  geographic base; reject explicit non-metric units, geographic/unresolved or
  conflicting CRS and incompatible declared vertical CRS across scans.
- Use only a valid projected, metric EPSG CRS for these existing georeferenced
  workflows. No automatic reprojection, guessed location or vertical-datum
  transformation. Even metadata that matches the selection does not prove a
  correct position, rotation or absolute elevation. Require independent surveyor
  confirmation of XYZ units, orientation, location and compatible heights. List
  missing horizontal/vertical metadata in the confirmation and output report.
- Retain the first source's projection EVLRs when rewriting/combining LAS 1.4;
  update EVLR offset/count. This does not synthesize missing CRS metadata or
  normalize other LAS records. The union still inherits projection metadata
  from its first input. Do not mix vertical datums without prior normalization.

## Evidence and limits

Run from the repository root:

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q SpeleoMapGenerator tests
```

34 discovered: 33 passed, 1 skipped (live QGIS not installed in the execution
environment). Synthetic tests cover WKT EVLR retention, wrong record/user IDs,
projected GeoKey precedence, metadata beyond 64 KiB, truncated/conflicting
metadata, unknown vs invalid CRS, rejection of non-metric and conflicting CRS,
confirmation policy, vertical incompatibility and LAS writer EVLR round-trip.
QGIS calls in headless policy tests use a test double; the real-WKT test is
skipped without QGIS. No real cave data, independent geodetic controls, graphical
interface, PDF/DXF accuracy, DEM integration or operating-system installation
was tested here.

This conservative candidate requires georeferenced, projected-metric XY in
the selected CRS before running the existing georeferenced workflows. Local,
unoriented scans require an expressly designed local-only workflow or prior
georeferencing; assigning the selected EPSG is not georeferencing. Custom CRS,
complex unsupported GeoTIFF declarations, LAZ and coordinate conversion are
not supported by this preflight. Existing layer geometry cannot be verified
against the physical survey by metadata alone. Remaining LAS writer issues
(e.g. non-projection EVLRs, extra data, point-format-specific attributes) are
out of this change.

## Next acceptance tests (QGIS 3.40 LTR)

1. Install exact candidate in a clean profile; test CRS widget initial state and
   file changes (including typing paths), load valid metric EPSG:32633 and
   EPSG:32634 examples; verify cancellation, missing declaration and conflict paths.
2. Load projected/vertical compound WKT, geographic CRS, feet and malformed
   metadata; compare with QGIS/PDAL/CloudCompare. Confirm no side effects on
   cancellation; check generated LAS metadata with an independent reader.
3. With known control points, compare plan extent, north/orientation, elevations,
   development, depth and longitudinal sections; verify DXF/PDF/QGZ consistency
   and check DEM's vertical datum independently. Run the same tests for multi-part
   and drawn traces with known reference geometry.

## Technical references

- ASPRS LAS 1.4 specification: https://www.asprs.org/wp-content/uploads/2021/04/LAS_latest.pdf
- QGIS 3.40 API: https://api.qgis.org/api/3.40/classQgsCoordinateReferenceSystem.html
- QGIS 3.40 API: https://api.qgis.org/api/3.40/classQgsProjectionSelectionWidget.html

No stable-branch merge, release or official QGIS repository submission is
authorized by this source-only candidate change.
