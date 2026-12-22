# Localization candidate 1.2.2 — 19 December 2026

**Experimental; not submitted to QGIS.** This is a separate development candidate. Main, stable ZIP and external repository feed are unchanged.

## Usage / Uso

1. Install the candidate ZIP in a separate QGIS profile (do not replace the stable installation).
2. Plugins → SpeleoMap Generator → **Lingua interfaccia / Interface language…**.
3. Choose **Italiano** or **English**. Italian remains the default; the choice is stored in the user's QGIS profile. When the modeless trace window is open, a confirmation prevents discarding unsaved dialog edits without warning.
4. The menus update immediately; newly opened plugin windows and generated 3D HTML controls use the chosen language.

In italiano la voce principale è ora **Genera mappa della grotta**; in inglese **Generate Cave Map**. Le istruzioni e i parametri del manuale 1.2.1 restano applicabili. Non cambia la lingua generale di QGIS.

![Parameters tab in English](images/parameters_en_122.png)

![Combined survey in English](images/combined_en_122.png)

Actual Qt/QGIS Linux offscreen dialog captures from the synthetic example. The combined-survey dialog now has scrollable instructions and tables with headers sized for the selected language. No real survey data.

## Scope and compatibility

- Plugin UI: single-survey, combined-survey and custom traces, menu selector, parameter labels, warnings/errors, progress, completion messages and static 3D HTML viewer texts.
- Language-independent settings keys, combo-box data values, station and UIS codes, CRS identifiers, numeric formulas, filename conventions, CSV schemas, DXF layer names and project-layer identifiers.
- Existing cartographic labels and generated PDF title block conventions are not fully translated; user-entered title-block text may be provided in either language. Human-readable diagnostic/report strings can change by locale; numeric fields remain unchanged.
- QGIS-native buttons, widgets, file dialogs and third-party error details use their own locale; the plugin cannot change those independently. English viewer content is generated at export time, not retroactively applied to older HTML files.
- No network service is required to change language or generate the viewer; original request permissions remain off by default.

## Exact tested package

- Version: 1.2.2, experimental=True
- Size: 321,553 bytes, 37 files
- SHA-256: `52af0199fbdd4259219dfa08d7839916b89d564b8bc5eb8edc2756441e179a8f`
- Actual QGIS 3.40.6 on Linux, PyQGIS and Qt offscreen.
- 67 automated regression tests (including six localization tests); 36 actual-QGIS/Qt lifecycle checks with the exact installed ZIP, including English selection, cancellation, dialog close confirmation, persistent setting after reload, busy trace guard and return to Italian.
- Both grid/layout regression runs, local LiDAR/DEM terrain smoke runs and the two-language synthetic comparison passed. All six online terrain entry points remain denied without consent.
- The example in both languages: 16,974 points, plan axis 10.30 m, depth observed 2.04 m, four A3 sheets, 26 valid project layers. Metrics, depth, scales, DXF feature geometry/layer names, QGIS layer inventory, CSV bytes and viewer numeric metadata and Base64 data matched exactly. The viewer template controls differed as intended.
- Build: `python3 scripts/build_candidate.py /absolute/path/SpeleoMapGenerator_1.2.2_candidate.zip` (destination must not already exist).
- Test: `QT_QPA_PLATFORM=offscreen QGIS_PREFIX_PATH=/usr /usr/bin/python3 -m unittest discover -s tests -q`; see `tests/run_qgis_i18n_smoke.py`, `tests/run_qgis_layout_smoke.py`, `tests/run_qgis_terrain_smoke.py`, and `scripts/qgis_candidate_lifecycle.py`. For terrain smoke, put repository root in PYTHONPATH.

## Still pending

Full desktop Plugin Manager install with real QGIS iface (macOS/Windows especially), live external-provider validation, full multi-cave and trace workflow acceptance, interactive browser/WebGL testing, formal security scan and submission review. The localized viewer was generated and its payload verified; it was not interactively rendered in a browser. No claim is made for QGIS 4 or official QGIS approval.
