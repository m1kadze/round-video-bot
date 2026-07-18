import shutil
from pathlib import Path


def remove_file(path: Path | str) -> None:
    Path(path).unlink(missing_ok=True)


def remove_directory(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)
