#!/usr/bin/env bash
# No network, no package publishing and no modifications to existing user profiles.
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo "Usage: bash run_desktop_validation.sh QGIS_EXECUTABLE CANDIDATE.zip EXPECTED_SHA256 OUTPUT_PARENT" >&2
    exit 2
fi
qgis_bin="$1"
candidate="$2"
expected="$3"
parent="$4"
test -x "$qgis_bin" || { echo "QGIS executable not found: $qgis_bin" >&2; exit 2; }
test -f "$candidate" || { echo "ZIP not found: $candidate" >&2; exit 2; }
test -d "$parent" || { echo "Output parent not found: $parent" >&2; exit 2; }
# Normalize before launching; the executable, archive and existing parent are explicit.
candidate="$(cd "$(dirname "$candidate")" && pwd -P)/$(basename "$candidate")"
parent="$(cd "$parent" && pwd -P)"
if command -v shasum >/dev/null 2>&1; then
    actual="$(shasum -a 256 "$candidate" | awk '{print $1}')"
else
    actual="$(sha256sum "$candidate" | awk '{print $1}')"
fi
if [ "$actual" != "$expected" ]; then
    echo "SHA-256 mismatch; nothing installed. Actual: $actual" >&2
    exit 3
fi
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
work="$(mktemp -d "$parent/SMG_test_1.2.4_XXXXXX")"
mkdir "$work/profile_root"
export SMG_CANDIDATE_ZIP="$candidate" SMG_EXPECTED_ZIP_SHA256="$expected"
export SMG_DESKTOP_PROFILES_ROOT="$work/profile_root" SMG_DESKTOP_PROFILE_NAME="smg_test_124"
export SMG_TEST_RESULT="$work/desktop_result.json" SMG_SYNTHETIC_OUTPUT_DIR="$work/synthetic"
export SMG_LIFECYCLE_SCRIPT="$script_dir/qgis_candidate_lifecycle.py" PYTHONUNBUFFERED=1
unset SMG_HEADLESS_PROFILE
printf 'Isolated test directory: %s\n' "$work"
printf 'The candidate hash matches. QGIS will open separately, perform checks and close when done.\n'
set +e
"$qgis_bin" --noplugins --noversioncheck --nocustomization --nologo \
  --profiles-path "$SMG_DESKTOP_PROFILES_ROOT" --profile "$SMG_DESKTOP_PROFILE_NAME" \
  --code "$SMG_LIFECYCLE_SCRIPT" 2>&1 | tee "$work/desktop.log"
rc=${PIPESTATUS[0]}
set -e
if [ ! -f "$SMG_TEST_RESULT" ]; then
    echo "QGIS did not produce the lifecycle report (exit $rc). Nothing can be concluded about plugin success."
    echo "Log: $work/desktop.log"
    exit 4
fi
cat "$SMG_TEST_RESULT"
echo
echo "Report: $SMG_TEST_RESULT"
if [ "$rc" -ne 0 ] || ! grep -Eq '"passed"[[:space:]]*:[[:space:]]*true' "$SMG_TEST_RESULT"; then
    echo "Validation failed or QGIS exited abnormally; inspect result and log."
    exit 5
fi
echo "Automated desktop lifecycle and synthetic output validated; browser interaction and real surveys still require review."
