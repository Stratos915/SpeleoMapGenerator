# Runtime dependency and packaged-asset audit — 21 December 2026

Scope: source and package inventory on `release/qgis-repository-preparation`.
This is not a vulnerability scan, a Windows compatibility result or an
official QGIS repository decision. The stable 1.1 release and experimental
1.2.4 candidate archive are unchanged.

## Reproducible source audit

`scripts/audit_runtime_dependencies.py` parses every Python module in the
plugin and fails on an unclassified absolute import. It separates:

- Python standard-library modules;
- `qgis` and `osgeo`, supplied by the QGIS/GDAL runtime;
- external Python runtime dependencies, currently only NumPy and SciPy;
- the two bundled three.js r147 assets and their shared MIT notice.

The audit also verifies that `metadata.txt` explicitly declares NumPy and
SciPy, that all plugin files are inventoried and that vendored assets and their
license notice are present. It performs no installation and no network access.

Run from the repository root:

```bash
python3 scripts/audit_runtime_dependencies.py \
  --output /tmp/smg-runtime-dependencies.json
python3 -m unittest tests.test_runtime_dependencies -v
```

Observed in this checkout:

- 33 Python modules and 39 candidate-package files inventoried;
- no syntax errors or unclassified import roots;
- NumPy has 15 eager and 3 lazy import sites and is therefore required to load
  the affected workflows;
- SciPy has 16 lazy import sites in the alignment, 3D, combined-survey and cave
  geometry workflows, and those features require it at runtime;
- `qgis` and `osgeo` are platform-provided and must not be vendored;
- `vendor/three.min.js` and `vendor/OrbitControls.js` are both accompanied by
  `vendor/LICENSE-threejs`.

## Desktop evidence and remaining limitation

The exact 1.2.4 package already loaded and completed synthetic exports in QGIS
3.40.11 on Linux and QGIS 3.40.5 on macOS. Those successful runs demonstrate
that NumPy and SciPy were importable in those tested environments, but the
previous JSON reports did not record their exact versions. The lifecycle test
now writes `runtime_dependencies.numpy` and `runtime_dependencies.scipy` to
future machine-readable reports and adds an explicit dependency check.

The development runner used for this source audit has NumPy 2.3.5 and SciPy
1.17.0, but that is not the QGIS Python environment and is not compatibility
evidence. A separate import-only check using the installed QGIS 3.40.6 Python
environment succeeded with NumPy 2.2.4 and SciPy 1.15.3. The complete desktop
lifecycle could not be rerun in this executor because no graphical display or
Xvfb was available; therefore no new desktop result is claimed. Windows QGIS
remains untested. Users must obtain NumPy and SciPy from
their QGIS distribution or its documented Python environment; the plugin must
not silently modify the system Python installation.

## Acceptance status

Completed here:

- deterministic dependency and vendored-asset inventory;
- fail-closed regression tests for new unclassified imports;
- non-destructive JSON evidence output;
- version capture for future real-QGIS desktop runs.

Still required before claiming cross-platform dependency compatibility:

- execute the updated lifecycle check in clean Linux, macOS and Windows QGIS
  profiles and retain exact versions;
- review dependency advisories against those exact platform versions;
- do not infer QGIS 4/Qt6 compatibility from QGIS 3.x results.

## Update for 1.2.5 (31 December 2026)
The new section selection module imports SciPy eagerly at three sites, unlike 1.2.4; inventory/test updated to reflect this. Native 1.2.5 macOS/Windows runtime versions recorded. See [pre-publication report](PREPUBLICATION_125_2026-12-31.md) and exact-version OSV/NVD review. The previous description is historical.
