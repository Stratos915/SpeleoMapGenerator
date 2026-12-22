"""Localized diagnostics without exposing exception contents."""
from .smg_i18n import tr


def warn(source, error=None, *, diagnostics=None):
    """Report a stable user-facing message and exception class, not contents."""
    from qgis.core import Qgis, QgsMessageLog

    message = tr(source)
    if error is not None:
        message += " (" + type(error).__name__ + ")"
    if diagnostics is not None and message not in diagnostics:
        diagnostics.append(message)
    QgsMessageLog.logMessage(
        message, "SpeleoMap Generator", Qgis.Warning, False
    )
    return message


def write_parameters(path, values, diagnostics):
    """Write a new parameter file, never replace an existing file."""
    import json
    from pathlib import Path

    target = Path(path)
    created = False
    try:
        payload = json.dumps(
            values, ensure_ascii=False, indent=1, allow_nan=False
        )
        with target.open("x", encoding="utf-8") as handle:
            created = True
            handle.write(payload)
    except (OSError, TypeError, ValueError) as error:
        warn(
            'File parametri non salvato: il rilievo d’insieme '
            'potrebbe richiedere la rigenerazione della parte.',
            error, diagnostics=diagnostics)
        if created:
            try:
                target.unlink(missing_ok=True)
            except OSError as cleanup_error:
                warn(
                    'File parametri incompleto non eliminato: non '
                    'utilizzarlo.',
                    cleanup_error, diagnostics=diagnostics)
        return False
    return True
