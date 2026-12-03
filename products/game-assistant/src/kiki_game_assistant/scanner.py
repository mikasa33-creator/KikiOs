"""Read-only Windows executable discovery."""
from pathlib import Path
import os

MAX_EXECUTABLES = 500
MAX_VISITED_DIRECTORIES = 10000

def scan_file(path: str | Path) -> list[Path]:
    candidate = Path(path).expanduser()
    if candidate.is_file() and candidate.suffix.lower() == ".exe":
        return [candidate.resolve()]
    return []

def scan_folder(path: str | Path) -> list[Path]:
    root = Path(path).expanduser()
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    found: list[Path] = []
    visited = 0
    for current, dirs, files in os.walk(root, followlinks=False):
        visited += 1
        dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
        for name in files:
            if name.lower().endswith(".exe"):
                found.append(Path(current) / name)
                if len(found) >= MAX_EXECUTABLES:
                    return sorted(found, key=lambda item: str(item).lower())
        if visited >= MAX_VISITED_DIRECTORIES:
            break
    return sorted(found, key=lambda item: str(item).lower())