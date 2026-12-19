# Terrain input and external-service hardening — experimental candidate 1.2.1

Scope: harden the plugin's terrain workflows before official submission. Main,
the stable installer, and the external feed remain unchanged. No real cave data
or live provider requests were used in this verification.

## Changes and behavior

- Replace unrestricted ZIP extraction and reuse of a shared extraction
  directory with a fresh private temporary directory. Inspect member paths
  (including ignored entries), reject absolute/traversal paths, backslashes,
  ambiguous case/Unicode duplicates and special files/symlinks. Generate output
  filenames internally. Extract only selected TIFF/BigTIFF files, preferring
  DTM to DSM as previously. Ignore VRT, XML and other sidecars. Require a TIFF
  signature, validate CRC via streaming ZIP reads, limit declared and copied
  lengths, check free disk, clean temporary files on completion or failure.
- Limits: 4,096 ZIP entries; 512 TIFFs; 2 GiB per TIFF; 8 GiB total selected
  uncompressed data; 25 million output DEM pixels. For larger terrain datasets
  select a smaller area or prepare the GeoTIFF separately. These are conservative
  engineering limits, not scientifically derived survey requirements.
- GDAL opens an explicitly selected local DEM as single-band GTiff with internal
  georeferencing. Auto-discovery no longer opens VRT, IMG or ASC, which may have
  external dependencies. Convert trusted alternate formats to an internally
  georeferenced GeoTIFF first. Reject an output that would overwrite the original
  terrain input (including hardlinks).
- Single-survey, drawn-trace and multi-part dialogs have an initially unchecked
  per-operation online-consent control; reset after starting work, not stored in
  QGIS settings. Terrain without consent uses local GeoTIFF/DTM or omits the
  unavailable DEM; no automatic online basemap, cadastre, index, TINITALY
  or Copernicus fallback. Multi-part context also skips prior basemap layers
  and excludes recognized remote layers when exporting the offline QGZ.
- The six plugin terrain-network entry points check explicit permission.
  The manual MASE lookup prompts separately before sending the bounding box.
  Legacy MASE URL changed to HTTPS, with no HTTP fallback. Direct Qt requests
  use a no-less-safe redirect policy, validate expected response formats and
  limit response size after QGIS receives it. Copernicus GDAL configuration
  is scoped and restored, with TLS verification requested and timeouts.
- Raster requests are bounded before output allocation; downloaded cadastral
  images checked for format, exact dimensions and supported bands before read.
- User-visible combined-survey names go through the existing filename slug
  function where they become generated file/directory names, reducing accidental
  path traversal. Explicit user-selected output directories are unchanged.

## Tested exact artifact

`SpeleoMapGenerator_1.2.1_candidate.zip` — 304,144 bytes; 36 entries.
SHA-256: `ec9fdb1e7fd06351251dd983974ddb8960370349593ee4fcf4bc4864bc35a486`.

Built by `scripts/build_candidate.py`; files compared byte for byte with the
source and the extracted ZIP by the existing build/lifecycle tests. Tested on
Linux QGIS 3.40.6-Bratislava with the actual QGIS Python loader, Qt fixture,
GDAL, NumPy and SciPy in an isolated profile.

| Check | Result |
|---|---|
| Unit/regression suite, including 12 added security tests | 61/61 |
| Exact ZIP lifecycle and three dialogs, including default online consent off | 21/21 |
| Live layout smoke: 4 and 5 A3 sheets, DXF and 26 valid QGZ layers per run | Pass |
| Actual GeoTIFF ZIP, separate DTM and DSM (20 and 99 m), additional VRT | DTM selected; 20 m min/max, 100% crop coverage |
| Six low-level online entry points without consent | All refused |
| Single cave with local LiDAR and with no local DEM, prior remote selections | Both generated 5-page PDFs and QGZ; no mocked provider called and no WMS layer in QGZ |

The live tests use synthetic LAS and synthetic terrain; this is not a
real-survey accuracy or data-provider availability assessment. Run:

```sh
QT_QPA_PLATFORM=offscreen QGIS_PREFIX_PATH=/usr /usr/bin/python3 -m unittest discover -s tests -v
QT_QPA_PLATFORM=offscreen QGIS_PREFIX_PATH=/usr /usr/bin/python3 tests/run_qgis_layout_smoke.py
QT_QPA_PLATFORM=offscreen QGIS_PREFIX_PATH=/usr PYTHONPATH="$PWD" /usr/bin/python3 tests/run_qgis_terrain_smoke.py
```

## Remaining limitations / publication gates

The consent protects plugin-controlled external terrain requests, not arbitrary
network activity by QGIS or other plugins. A previously open project may contain
its own remote layers, and an explicitly authorized online project can retain
remote basemaps and fetch tiles at reopen. Geographic extent/tile coordinates
and IP are disclosed to authorized providers; raw LAS is not uploaded by these
terrain functions. Do not equate this with a firewall or an anonymity guarantee.

The QGIS blocking request buffers replies first, so post-receipt size checks
do not fully prevent memory exhaustion. Native GDAL decoders still need trusted
and maintained dependencies. HTTPS endpoint behavior, redirects and attribution
need testing against the live providers before enabling them in production.
The current legacy MASE HTTPS URL has not been verified reachable.

The combined context and trace dialogs opened, but full multi-part registration,
union rendering with preexisting remote layers and drawn ROI workflows were
not end-to-end rerun. Windows/macOS full desktop Plugin Manager and native
temporary-file cleanup on Windows are untested. Broad review of overwrite
behavior, LAS writer and resource use is not complete.

Manual source grep and compilation completed; no `extractall()` remains in
plugin Python. Bandit and detect-secrets were unavailable in this environment.
QGIS official security checks and review remain mandatory; no upload or merge
has been performed. See https://plugins.qgis.org/docs/security-scanning
and https://docs.python.org/3/library/zipfile.html.

