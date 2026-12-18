# Metric validation / Validazione metrica — 2026-12-18

## Corrected behaviors

- A regular station/profiling sequence includes the exact end of the plan axis
  even if axis length is not divisible by the station or sample step.
- Projection on the finite plan axis uses actual nearest-point distance,
  including beyond the ends, rather than perpendicular distance to the
  infinite segment. Degenerate axes are rejected.
- The principal profile samples floor and roof estimates (2nd/98th percentiles)
  at 0.5 m intervals, using a 0.30 m total longitudinal slice and the same lateral
  half-width as the plotted longitudinal section. Interpolation only between
  consecutive valid samples; no extrapolation or interpolation across missing
  samples. Principal floor and roof lines in PDF and DXF use these same samples,
  without joining missing intervals.
- Plan axis length is distinct from 3D estimated floor-trace length
  (sum of hypot(plan chainage difference, floor difference) over valid
  adjacent samples). A complete 3D total is null when any sample interval lacks
  usable floor estimates; indicate the partial sum and plan-interval coverage.
  This is not the measured development of a complete cave network.
- Depth and rise relative to the selected entrance and relief between sampled
  floor extrema are distinct. Missing entrance reference gives null relative
  relief rather than an arbitrary cloud-median height. Estimates from incomplete
  profiles describe observed samples only.
- Station table straight chords use projected grid distances and grid azimuth,
  as do Survex/Compass calculations. Geographic azimuth stays available in a
  separate CSV column; unknown slopes/lengths are empty rather than false
  horizontal shots. The derived station-chord length is not the same as the
  along-axis 3D estimate. SVX/DAT output is withheld on incomplete profiles
  or undetermined/degenerate station shots; existing files are not deleted.
- A continuous derived 3D axis/visit is not produced if any required floor/roof
  center sample is missing. This conservative policy avoids fabricating a
  continuous measured route; the separate multi-part viewer still uses its
  existing point-cloud route algorithm and omits station markers without Z.
- The GPS-anchored station-height estimate is now explicitly labeled
  quota_stimata_da_gps (previously quota_slm). It is not a verified orthometric
  elevation. XYZ are not transformed using that GPS reference.
- Export a new *_misure.json sidecar with reference, method, profile
  completeness, station counts, separate distances, limits, and export warning.
  Existing multi-part imports accept missing station elevations in CSV; aggregate
  plan length is labeled as such. The CSV schema changes are intentional:
  appended azimut_reticolo; distance is now in projection-grid metres, not
  ellipsoidal metres; GPS estimated elevation column renamed and unavailable
  numeric cells left empty.

## Numerical acceptance case

A synthetic LAS encoded at millimetre scale contains a narrow straight
inclined corridor: plan axis 4.30 m, floor at 10.00 m at entrance and 6.56 m
at end, roof 2.00 m above the floor, no real-world location. The fixture
exercises the actual shared LAS reader, finite-polyline projection,
longitudinal samples, interpolation, metric summary and segmented profile.

| Metric | Independent expected value | Test result |
| --- | ---: | --- |
| Plan length | 4.30 m | Pass |
| End station chainage (2 m spacing) | 4.30 m | Pass |
| Estimated inclined floor-trace length | sqrt(4.30² + 3.44²) = 5.5067 m | Pass |
| Observed depth below entrance | 3.44 m | Pass |
| Observed rise above entrance | 0.00 m | Pass |
| Roof–floor difference | 2.00 m | Pass |
| Missing sample at 2 m: supported plan intervals | 3.30 / 4.30 m ≈ 76.74% | Pass |
| Missing sample: total 3D length | null | Pass |

A second shot case uses 3 m east, 4 m north, 5 m down: independent expected
grid plan distance 5 m, slope −45°, 3D chord sqrt(50) m. Tests verify the
Survex distance in metres and the Compass distance in feet to export precision.
Other tests cover axis bends, duplicate vertices, points beyond endpoint,
missing elevation/entrance, blocked exports and non-determined vertical azimuth.

## Execution

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q SpeleoMapGenerator tests
```

46 tests discovered, 45 passed, 1 skipped (QGIS runtime not installed).
12 new synthetic metric tests passed. No live QGIS layout, rendered PDF, CAD
round-trip, geographic placement, multi-part geometry, or real-world control
point validation was performed. The percentile estimates may represent
other surfaces where the floor/roof or nearby branches are not separately
identified; valid samples do not demonstrate uninterrupted physical coverage.
The 3D estimate follows a single plan axis: shafts, overlapping levels,
whole-network development, angular/grid scale corrections, uncertainty and
automatic centerline quality still need separate evaluation. The new
continuous-3D guard may suppress a viewer on previously accepted partial data.
The Compass format still needs validation with the actual application.

## Next milestone

Validate exact candidate in QGIS 3.40 LTR using the synthetic case and a
separate surveyed example with independent control points. Inspect all four
pages and section profiles; check physical horizontal/vertical scale, optional
grid, UIS cartouche and CAD coordinate dimensions, including the use of local
profile coordinates in QGIS maps. Compare numerical JSON/CSV outputs with
measurements in QGIS and CAD. Validate missing-data outputs (including
potential old files in reused folders). Do not mark the publication checklist
complete before this evidence is collected.
