"""Read-only Windows executable discovery."""
from pathlib import Path
import os
import re

MAX_EXECUTABLES = 500
MAX_VISITED_DIRECTORIES = 10000

_UTILITY_EXE_PATTERNS = (
    re.compile(r"^unins\d*\.exe$", re.I),
    re.compile(r"^uninstall.*\.exe$", re.I),
    re.compile(r"^setup.*\.exe$", re.I),
    re.compile(r"^vc_?redist.*\.exe$", re.I),
    re.compile(r"^dxsetup\.exe$", re.I),
    re.compile(r"^directx.*\.exe$", re.I),
    re.compile(r"^dotnet.*\.exe$", re.I),
    re.compile(r"^ue\d*prereq.*\.exe$", re.I),
    re.compile(r"^unitycrashhandler.*\.exe$", re.I),
    re.compile(r"^crashreport.*\.exe$", re.I),
    re.compile(r"^easyanticheat_setup\.exe$", re.I),
)


def is_utility_executable(path: str | Path) -> bool:
    """Return True if the filename matches common installers or crash handlers."""
    name = Path(path).name
    return any(pattern.match(name) for pattern in _UTILITY_EXE_PATTERNS)


def scan_file(path: str | Path) -> list[Path]:
    candidate = Path(path).expanduser()
    if candidate.is_symlink() or not candidate.is_file() or candidate.suffix.lower() != ".exe":
        return []
    return [candidate.resolve()]


def scan_folder(path: str | Path, ignore_utilities: bool = False) -> list[Path]:
    root = Path(path).expanduser()
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    found: list[Path] = []
    visited = 0
    for current, dirs, files in os.walk(root, followlinks=False):
        visited += 1
        dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
        for name in files:
            candidate = Path(current) / name
            if (
                name.lower().endswith(".exe")
                and not candidate.is_symlink()
                and candidate.is_file()
                and (not ignore_utilities or not is_utility_executable(name))
            ):
                found.append(candidate)
                if len(found) >= MAX_EXECUTABLES:
                    return sorted(found, key=lambda item: str(item).lower())
        if visited >= MAX_VISITED_DIRECTORIES:
            break
    return sorted(found, key=lambda item: str(item).lower())
