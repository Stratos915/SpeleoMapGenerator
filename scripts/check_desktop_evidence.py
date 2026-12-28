"""Match desktop validation reports to the exact candidate ZIP (not approval)."""
import argparse
import configparser
import hashlib
import json
from pathlib import Path
import re
import zipfile

PLATFORMS = ("Linux", "Darwin", "Windows")
CHECKS = {
    "exact expected ZIP SHA-256 confirmed in QGIS",
    "desktop profile isolation verified before native installer",
    "installed files equal exact ZIP",
    "runtime imports installed plugin, not source checkout",
    "four PDF layout pages and PDF signature",
    "all exported QGIS project layers valid",
    "second unload succeeded",
} | {"editable DXF reopens with features: Synthetic_test_" + name + ".dxf"
     for name in ("pianta", "profilo", "sezioni")}


def evaluate(candidate, reports, required_series):
    digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
    with zipfile.ZipFile(candidate) as archive:
        metadata = configparser.ConfigParser(interpolation=None)
        metadata.read_string(archive.read("SpeleoMapGenerator/metadata.txt").decode("utf-8"))
        version = metadata["general"]["version"]
    required_checks = CHECKS | {"runtime version " + version}
    observed = {os: set() for os in PLATFORMS}
    for path in reports:
        report = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(report, dict):
            raise ValueError(f"{path.name}: expected a report object")
        platform = report.get("os")
        qgis = report.get("qgis")
        match = re.fullmatch(r"(\d+\.\d+)\.\d+(?:-\S+)?", qgis or "") if isinstance(qgis, str) else None
        checks = report.get("checks")
        if (platform not in PLATFORMS or report.get("mode") != "desktop QGIS"
                or report.get("passed") is not True or report.get("error")
                or report.get("zip_sha256") != digest or not match
                or not isinstance(checks, list) or not all(isinstance(c, str) for c in checks)
                or not required_checks.issubset(checks)):
            raise ValueError(f"{path.name}: not passing desktop evidence for candidate {version}/{digest}")
        observed[platform].add((match[1], qgis))
    return {os: {"qgis": sorted(qgis for _, qgis in runs),
                 "covered": any(series == required_series for series, _ in runs)}
            for os, runs in observed.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("reports", nargs="+", type=Path)
    parser.add_argument("--series", default="3.40", help="Required major.minor for all three platforms")
    args = parser.parse_args()
    if not re.fullmatch(r"\d+\.\d+", args.series):
        parser.error("--series must be major.minor")
    try:
        matrix = evaluate(args.candidate, args.reports, args.series)
    except (ValueError, OSError, KeyError, configparser.Error, zipfile.BadZipFile) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps({"required_series": args.series, "platforms": matrix}, indent=2))
    return 0 if all(row["covered"] for row in matrix.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
