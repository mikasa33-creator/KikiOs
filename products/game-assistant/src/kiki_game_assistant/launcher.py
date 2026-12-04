"""Explicit, unprivileged launch helper with isolated per-game Wine prefixes."""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Mapping


def _safe_game_id(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", value).strip(".-_")
    return (cleaned or "manual-game")[:48]


def prefix_path(executable: str | Path, game_id: str) -> Path:
    """Return the stable, user-owned prefix path for one game executable."""
    game = Path(executable).expanduser()
    safe_id = _safe_game_id(game_id)
    # A confirmed profile ID shares one prefix across that game's launch EXEs.
    # Unknown/manual games are isolated by their full executable path.
    identity = str(game.resolve()) if safe_id == "manual-game" else safe_id.casefold()
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12]
    data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return data_home / "kikios" / "sharkplay" / "prefixes" / f"{safe_id}-{digest}"


def launch_with_wine(
    executable: str | Path,
    game_id: str,
    use_gamemode: bool = True,
    extra_env: Mapping[str, str] | None = None,
) -> subprocess.Popen:
    """Launch a user-selected EXE without a shell or elevated privileges.

    Wine initializes only the new dedicated prefix for this game. Existing
    user prefixes and system configuration are never edited by SharkPlay.
    """
    game = Path(executable).expanduser()
    if game.is_symlink() or not game.is_file() or game.suffix.lower() != ".exe":
        raise ValueError("Select a regular, non-symlink .exe file.")
    game = game.resolve()
    wine = shutil.which("wine") or shutil.which("wine64")
    if not wine:
        raise FileNotFoundError("Wine is not installed.")

    prefix = prefix_path(game, game_id)
    base = prefix.parent
    base.mkdir(parents=True, exist_ok=True)
    if prefix.is_symlink():
        raise ValueError("The SharkPlay prefix path is a symbolic link; refusing to use it.")
    prefix.mkdir(mode=0o700, exist_ok=True)

    environment = os.environ.copy()
    environment["WINEPREFIX"] = str(prefix)
    if extra_env:
        for key, value in extra_env.items():
            if key.startswith("LD_") or key in {"PATH", "HOME", "WINEPREFIX"}:
                raise ValueError(f"Environment override is not allowed: {key}")
            environment[key] = str(value)

    command = [wine, str(game)]
    gamemode = shutil.which("gamemoderun") if use_gamemode else None
    if gamemode:
        command.insert(0, gamemode)
    return subprocess.Popen(command, cwd=str(game.parent), env=environment, shell=False)
