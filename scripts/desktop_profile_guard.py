"""Refuse to install tests into any profile outside the disposable root."""
from pathlib import Path


def validate_profile(profile_path, plugin_path, root, profile_name):
    if not root or not profile_name or not profile_name.startswith("smg_test_"):
        raise RuntimeError("Explicit disposable profile identity required")
    base = Path(root)
    if not base.is_absolute() or not base.is_dir() or base.is_symlink():
        raise RuntimeError("Disposable profile root must be a real absolute directory")
    if Path(profile_name).name != profile_name:
        raise RuntimeError("Invalid disposable profile name")
    expected = base.resolve() / "profiles" / profile_name
    # Compare both settings and plugin destinations prior to installing anything.
    if Path(profile_path).resolve() != expected:
        raise RuntimeError("Active QGIS settings profile is NOT the requested test profile")
    if Path(plugin_path).resolve() != expected / "python" / "plugins":
        raise RuntimeError("QGIS plugin installation folder is NOT isolated")
    return expected
