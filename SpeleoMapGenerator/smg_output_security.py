"""Non-destructive output allocation, independent of QGIS."""
from pathlib import Path
import tempfile
import shutil

from .smg_i18n import tr


def prepare_run_directory(path):
    """Use a new/empty user-selected folder, otherwise a fresh revision.

    Do not merge a run into existing files, including dangling links. A
    deliberately selected parent may contain ordinary data. This protects
    against accidental overwrites, not a local attacker changing paths concurrently.
    """
    folder = Path(path).expanduser().absolute()
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise ValueError(tr("La cartella risultati deve essere una cartella reale, non un file o un link."))
    folder.mkdir(parents=True, exist_ok=True)
    folder = folder.resolve(strict=True)
    if any(folder.iterdir()):
        folder = Path(tempfile.mkdtemp(prefix="SMG_run_", dir=folder))
    return str(folder)

def copy_local_asset(source, output_dir, copied):
    """Deduplicate identical source paths, never overwrite same-named assets."""
    source = Path(source).resolve(strict=True)
    if not source.is_file():
        raise ValueError(tr("Il file da copiare non e' un file regolare."))
    key = str(source)
    if key in copied:
        return copied[key]
    folder = Path(output_dir) / "dati_progetto"
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise ValueError(tr("La cartella risultati deve essere una cartella reale, non un file o un link."))
    folder.mkdir(exist_ok=True)
    for i in range(1, 10001):
        dst = folder / (source.name if i == 1 else f"{source.stem}_{i}{source.suffix}")
        try:
            target = dst.open("xb")
        except FileExistsError:
            continue
        try:
            with target, source.open("rb") as src:
                shutil.copyfileobj(src, target)
        except Exception:
            dst.unlink()
            raise
        copied[key] = str(dst)
        return str(dst)
    raise RuntimeError(tr("Troppi file con lo stesso nome nella cartella risultati."))
