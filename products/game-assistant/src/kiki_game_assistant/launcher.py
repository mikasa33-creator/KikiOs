"""Explicit, unprivileged launch helper with isolated per-game Wine prefixes."""
from __future__ import annotations

import hashlib
import os
import re
import shlex
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path

VALID_BACKENDS = ("auto", "wined3d", "dxvk")


def _safe_game_id(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", value).strip(".-_")
    return (cleaned or "manual-game")[:48]


def _sharkplay_data_dir() -> Path:
    data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return data_home / "kikios" / "sharkplay"


def prefix_path(executable: str | Path, game_id: str) -> Path:
    """Return the stable, user-owned prefix path for one game executable."""
    game = Path(executable).expanduser()
    safe_id = _safe_game_id(game_id)
    # A confirmed profile ID shares one prefix across that game's launch EXEs.
    # Unknown/manual games are isolated by their full executable path.
    identity = str(game.resolve()) if safe_id == "manual-game" else safe_id.casefold()
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12]
    return _sharkplay_data_dir() / "prefixes" / f"{safe_id}-{digest}"


def log_path(executable: str | Path, game_id: str) -> Path:
    """Return the dedicated launch log file path for a game."""
    prefix = prefix_path(executable, game_id)
    return _sharkplay_data_dir() / "logs" / f"{prefix.name}.log"


def _directory_size_bytes(directory: Path) -> int:
    total = 0
    if not directory.is_dir():
        return 0
    for root, dirs, files in os.walk(directory, followlinks=False):
        root_path = Path(root)
        dirs[:] = [name for name in dirs if not (root_path / name).is_symlink()]
        for name in files:
            candidate = root_path / name
            if not candidate.is_symlink():
                try:
                    total += candidate.stat().st_size
                except OSError:
                    continue
    return total


def prefix_info(executable: str | Path, game_id: str) -> dict[str, object]:
    """Inspect a game's isolated Wine prefix and log status without modifying it."""
    prefix = prefix_path(executable, game_id)
    log_file = log_path(executable, game_id)
    exists = prefix.is_dir() and not prefix.is_symlink()
    initialized = exists and (prefix / "drive_c").is_dir()
    return {
        "path": prefix,
        "exists": exists,
        "initialized": initialized,
        "size_bytes": _directory_size_bytes(prefix) if exists else 0,
        "log_path": log_file,
        "log_exists": log_file.is_file() and not log_file.is_symlink(),
    }


def reset_prefix(executable: str | Path, game_id: str) -> bool:
    """Safely remove an isolated SharkPlay prefix so Wine recreates it cleanly."""
    prefix = prefix_path(executable, game_id)
    base = (_sharkplay_data_dir() / "prefixes").resolve()
    if prefix.is_symlink():
        raise ValueError("Refusing to remove a symlink prefix path.")
    if not prefix.exists():
        return False
    resolved = prefix.resolve()
    if resolved.parent != base:
        raise ValueError("Refusing to remove a directory outside SharkPlay prefixes.")
    shutil.rmtree(resolved)
    return True


def _parse_launch_args(launch_args: str | Sequence[str] | None) -> list[str]:
    if not launch_args:
        return []
    if isinstance(launch_args, str):
        return shlex.split(launch_args)
    return [str(arg) for arg in launch_args]


def launch_with_wine(
    executable: str | Path,
    game_id: str,
    use_gamemode: bool = True,
    extra_env: Mapping[str, str] | None = None,
    *,
    use_mangohud: bool = False,
    graphics_backend: str = "auto",
    launch_args: str | Sequence[str] | None = None,
    log_file: str | Path | None = None,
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
    backend = graphics_backend.lower() if graphics_backend else "auto"
    if backend not in VALID_BACKENDS:
        raise ValueError(f"Unsupported graphics backend: {graphics_backend}")

    prefix = prefix_path(game, game_id)
    base = prefix.parent
    base.mkdir(parents=True, exist_ok=True)
    if prefix.is_symlink():
        raise ValueError("The SharkPlay prefix path is a symbolic link; refusing to use it.")
    prefix.mkdir(mode=0o700, exist_ok=True)

    environment = os.environ.copy()
    environment["WINEPREFIX"] = str(prefix)
    if backend == "wined3d":
        environment["PROTON_USE_WINED3D"] = "1"
        environment["WINEDLLOVERRIDES"] = "d3d11,d3d10core,dxgi=b"
    elif backend == "dxvk":
        environment.pop("PROTON_USE_WINED3D", None)
        environment["WINEDLLOVERRIDES"] = "d3d11,d3d10core,dxgi=n,b"

    if extra_env:
        for key, value in extra_env.items():
            if key.startswith("LD_") or key in {"PATH", "HOME", "WINEPREFIX"}:
                raise ValueError(f"Environment override is not allowed: {key}")
            environment[key] = str(value)

    command = [wine, str(game), *_parse_launch_args(launch_args)]
    mangohud = shutil.which("mangohud") if use_mangohud else None
    if mangohud:
        command.insert(0, mangohud)
    gamemode = shutil.which("gamemoderun") if use_gamemode else None
    if gamemode:
        command.insert(0, gamemode)

    popen_kwargs: dict[str, object] = {
        "cwd": str(game.parent),
        "env": environment,
        "shell": False,
    }
    stream = None
    if log_file is not None:
        target_log = Path(log_file)
        if target_log.is_symlink():
            raise ValueError("The SharkPlay log path is a symbolic link; refusing to use it.")
        target_log.parent.mkdir(parents=True, exist_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(target_log, flags, 0o600)
        stream = os.fdopen(fd, "w", encoding="utf-8", errors="replace")
        popen_kwargs["stdout"] = stream
        popen_kwargs["stderr"] = subprocess.STDOUT

    try:
        return subprocess.Popen(command, **popen_kwargs)
    finally:
        if stream is not None:
            stream.close()
