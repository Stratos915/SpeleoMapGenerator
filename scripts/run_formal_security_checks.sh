#!/usr/bin/env bash
# Run in a disposable virtual environment with Bandit, detect-secrets and Flake8
# installed from their trusted package distributions. Results remain local.
set -euo pipefail
if [ "$#" -ne 2 ]; then
  echo "Usage: bash scripts/run_formal_security_checks.sh CANDIDATE.zip NEW_REPORT_DIR" >&2
  exit 2
fi
for tool in bandit detect-secrets flake8; do
  command -v "$tool" >/dev/null || { echo "Missing scanner: $tool" >&2; exit 2; }
done
zip_path="$(realpath "$1")"
mkdir "$2"
report="$(realpath "$2")"
python3 "$(dirname "$0")/security_preflight.py" "$zip_path" > "$report/static.txt"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
unzip -q "$zip_path" -d "$work"
(
  bandit --version
  detect-secrets --version
  flake8 --version
) > "$report/versions.txt"
cd "$work"
set +e
bandit -r SpeleoMapGenerator -f json -o "$report/bandit.json"
b=$?
detect-secrets scan --all-files SpeleoMapGenerator > "$report/detect-secrets.json"
d=$?
flake8 SpeleoMapGenerator > "$report/flake8.txt"
f=$?
set -e
printf 'bandit=%s detect-secrets=%s flake8=%s\n' "$b" "$d" "$f" > "$report/status.txt"
# Detect-secrets reports results in JSON; its successful exit does not mean no findings.
python3 - "$report/detect-secrets.json" <<'PY2'
import json, sys
with open(sys.argv[1]) as f:
    data = json.load(f)
n = sum(len(v) for v in data["results"].values())
print("Secret candidates requiring human review:", n)
raise SystemExit(bool(n))
PY2
test "$b" -eq 0 && test "$d" -eq 0 && test "$f" -eq 0
