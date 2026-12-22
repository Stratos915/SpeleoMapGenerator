"""Inventory plugin runtime imports and packaged third-party assets.

This is a source audit, not a package installer or vulnerability scanner.  It
uses only the Python standard library so it can run before QGIS is available.
Unknown absolute import roots are treated as errors: a new dependency must be
classified deliberately and documented before a candidate is built.
"""
import argparse
import ast
import configparser
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "SpeleoMapGenerator"

# Keep this explicit for compatibility with the Python 3.9 baseline used by
# QGIS 3.40 on the author's Mac.  sys.stdlib_module_names is newer than 3.9.
STDLIB_ROOTS = {
    "base64", "configparser", "contextlib", "csv", "datetime", "heapq",
    "json", "math", "os", "pathlib", "re", "shutil", "stat", "struct",
    "tempfile", "traceback", "typing", "unicodedata", "urllib", "zipfile",
}
PROVIDED_BY_QGIS = {"qgis": "QGIS", "osgeo": "QGIS/GDAL"}
EXTERNAL_PYTHON = {"numpy": "NumPy", "scipy": "SciPy"}
VENDORED_ASSETS = {
    "vendor/three.min.js": "vendor/LICENSE-threejs",
    "vendor/OrbitControls.js": "vendor/LICENSE-threejs",
}


class ImportVisitor(ast.NodeVisitor):
    def __init__(self, path):
        self.path = path
        self.function_depth = 0
        self.sites = []

    def _add(self, root, line):
        self.sites.append({"root": root, "file": self.path.name, "line": line,
                           "loading": "lazy" if self.function_depth else "eager"})

    def visit_Import(self, node):
        for alias in node.names:
            self._add(alias.name.split(".")[0], node.lineno)

    def visit_ImportFrom(self, node):
        if node.level == 0 and node.module:
            self._add(node.module.split(".")[0], node.lineno)

    def _visit_function(self, node):
        self.function_depth += 1
        self.generic_visit(node)
        self.function_depth -= 1

    visit_FunctionDef = _visit_function
    visit_AsyncFunctionDef = _visit_function


def import_sites(package=PACKAGE):
    sites = []
    syntax_errors = []
    for path in sorted(package.glob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            syntax_errors.append({"file": path.name, "line": exc.lineno,
                                  "message": exc.msg})
            continue
        visitor = ImportVisitor(path)
        visitor.visit(tree)
        sites.extend(visitor.sites)
    return sites, syntax_errors


def _group(sites, roots):
    grouped = {}
    for root in sorted(roots):
        matching = [site for site in sites if site["root"] == root]
        grouped[root] = {
            "files": sorted({site["file"] for site in matching}),
            "eager_imports": sum(site["loading"] == "eager" for site in matching),
            "lazy_imports": sum(site["loading"] == "lazy" for site in matching),
            "sites": matching,
        }
    return grouped


def audit(root=ROOT):
    package = root / "SpeleoMapGenerator"
    sites, syntax_errors = import_sites(package)
    roots = {site["root"] for site in sites}
    known = STDLIB_ROOTS | set(PROVIDED_BY_QGIS) | set(EXTERNAL_PYTHON)

    config = configparser.ConfigParser(interpolation=None)
    metadata_path = package / "metadata.txt"
    if metadata_path.is_file():
        config.read(metadata_path, encoding="utf-8")
    about = config.get("general", "about", fallback="")

    package_files = sorted(
        path.relative_to(package).as_posix()
        for path in package.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    )
    assets = {}
    for asset, notice in VENDORED_ASSETS.items():
        assets[asset] = {
            "present": (package / asset).is_file(),
            "license_notice": notice,
            "license_present": (package / notice).is_file(),
        }

    errors = []
    if syntax_errors:
        errors.append("Python syntax errors were found")
    unknown = sorted(roots - known)
    if unknown:
        errors.append("Unclassified absolute import roots: " + ", ".join(unknown))
    for root, label in EXTERNAL_PYTHON.items():
        if root not in roots:
            errors.append(f"Declared runtime dependency not imported: {label}")
        if label.lower() not in about.lower():
            errors.append(f"metadata.txt about field does not declare {label}")
    for asset, status in assets.items():
        if not status["present"]:
            errors.append("Missing vendored asset: " + asset)
        if not status["license_present"]:
            errors.append("Missing license notice for vendored asset: " + asset)

    return {
        "schema": 1,
        "package": package.name,
        "python_files": len(list(package.glob("*.py"))),
        "package_files": package_files,
        "external_python": _group(sites, EXTERNAL_PYTHON),
        "provided_by_qgis": _group(sites, PROVIDED_BY_QGIS),
        "stdlib_roots": sorted(roots & STDLIB_ROOTS),
        "unknown_roots": unknown,
        "vendored_assets": assets,
        "syntax_errors": syntax_errors,
        "errors": errors,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT,
                        help="repository root (default: current checkout)")
    parser.add_argument("--output", type=Path,
                        help="optional JSON report path; existing files are refused")
    args = parser.parse_args(argv)
    report = audit(args.root.resolve())
    data = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        if args.output.exists():
            raise FileExistsError(args.output)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(data, encoding="utf-8")
    print(data, end="")
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
