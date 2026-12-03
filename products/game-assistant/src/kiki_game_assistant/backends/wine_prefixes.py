"""Read-only discovery of common Wine prefix locations."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path

MAX_PREFIX_CANDIDATES = 300


@dataclass(frozen=True)
class WinePrefix:
    name: str
    path: Path


def _is_prefix(path: Path) -> bool:
    # Wine prefixes contain registry files. Never create or modify them here.
    return path.is_dir() and (path / "system.reg").is_file() and (path / "user.reg").is_file()


def discover_wine_prefixes(extra_roots: tuple[str | Path, ...] = ()) -> list[WinePrefix]:
    """Find prefixes in a small set of conventional roots; do not recurse deeply."""
    home = Path.home()
    roots = (
        home / ".wine",
        home / ".local" / "share" / "lutris" / "prefixes",
        home / "Games",
        *(Path(root).expanduser() for root in extra_roots),
    )
    found: dict[str, WinePrefix] = {}
    checked = 0
    for root in roots:
        try:
            if root.is_symlink():
                continue
            if _is_prefix(root):
                resolved = str(root.resolve())
                found[resolved] = WinePrefix(root.name or str(root), root.resolve())
                continue
            if not root.is_dir():
                continue
            with os.scandir(root) as entries:
                for entry in entries:
                    checked += 1
                    if checked > MAX_PREFIX_CANDIDATES:
                        break
                    candidate = Path(entry.path)
                    if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                        continue
                    if _is_prefix(candidate):
                        resolved = str(candidate.resolve())
                        found[resolved] = WinePrefix(candidate.name, candidate.resolve())
        except OSError:
            continue
        if checked > MAX_PREFIX_CANDIDATES:
            break
    return sorted(found.values(), key=lambda item: str(item.path).casefold())
