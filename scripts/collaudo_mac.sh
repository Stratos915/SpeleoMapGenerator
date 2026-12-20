#!/usr/bin/env bash
# Launcher for the user's own Mac: no sudo, no downloads, no existing profile changes.
set -euo pipefail
if [ "$(uname -s)" != "Darwin" ]; then
    echo "Questo avvio è destinato a macOS." >&2; exit 2
fi
if pgrep -x QGIS >/dev/null 2>&1 || pgrep -x qgis >/dev/null 2>&1 || pgrep -x QGIS-LTR >/dev/null 2>&1; then
    echo "Salva i progetti e chiudi QGIS normalmente; poi ripeti il comando." >&2; exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
if [ "$#" -gt 1 ]; then
    echo "Uso: bash scripts/collaudo_mac.sh [/Applications/QGIS.app]" >&2; exit 2
fi
if [ "$#" -eq 1 ]; then
    app="$1"
else
    shopt -s nullglob
    apps=(/Applications/QGIS*.app "$HOME"/Applications/QGIS*.app)
    if [ "${#apps[@]}" -ne 1 ]; then
        echo "Seleziona l'applicazione QGIS 3.40 (LTR), indicando il percorso come argomento." >&2
        printf '  %s\n' "${apps[@]}"
        exit 2
    fi
    app="${apps[0]}"
fi
test -d "$app/Contents" || { echo "App QGIS non trovata: $app" >&2; exit 2; }
executablename="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleExecutable' "$app/Contents/Info.plist")"
qgis_bin="$app/Contents/MacOS/$executablename"
expected="85221df7d5292f0d02e248fbb3c8bbf8c696276004d5ce54c360de678864bc8e"
candidate="$root/SpeleoMapGenerator_1.2.4_candidate.zip"
echo "Verifica con: $app"
exec bash "$root/scripts/run_desktop_validation.sh" "$qgis_bin" "$candidate" "$expected" "$root"
