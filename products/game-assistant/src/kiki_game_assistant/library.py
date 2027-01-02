"""Persistent local game library storage for KikiOS SharkPlay."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_BACKENDS = ("auto", "wined3d", "dxvk")


def library_path() -> Path:
    """Return the user-owned library JSON path under XDG_DATA_HOME."""
    data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return data_home / "kikios" / "sharkplay" / "library.json"


def _normalize_entry(raw: dict[str, Any]) -> dict[str, Any] | None:
    raw_path = raw.get("path")
    if not isinstance(raw_path, str) or not raw_path.strip():
        return None
    backend = str(raw.get("graphics_backend", "auto")).lower()
    if backend not in VALID_BACKENDS:
        backend = "auto"
    profile_id = raw.get("profile_id")
    if profile_id is not None and not isinstance(profile_id, str):
        profile_id = None
    last_launched = raw.get("last_launched")
    if last_launched is not None and not isinstance(last_launched, str):
        last_launched = None
    try:
        launch_count = max(0, int(raw.get("launch_count", 0)))
    except (TypeError, ValueError):
        launch_count = 0
    return {
        "path": raw_path,
        "name": str(raw.get("name") or Path(raw_path).name),
        "profile_id": profile_id,
        "use_gamemode": bool(raw.get("use_gamemode", True)),
        "use_mangohud": bool(raw.get("use_mangohud", False)),
        "use_game_boost": bool(raw.get("use_game_boost", False)),
        "graphics_backend": backend,
        "launch_args": str(raw.get("launch_args", "")),
        "last_launched": last_launched,
        "launch_count": launch_count,
    }


def load_library(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load saved SharkPlay entries; missing or corrupt files fail safely."""
    target = Path(path) if path is not None else library_path()
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    entries = payload.get("games", []) if isinstance(payload, dict) else []
    if not isinstance(entries, list):
        return []
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in entries:
        if not isinstance(item, dict):
            continue
        normalized = _normalize_entry(item)
        if normalized and normalized["path"] not in seen:
            seen.add(normalized["path"])
            result.append(normalized)
    return result


def save_library(entries: list[dict[str, Any]], path: str | Path | None = None) -> Path:
    """Atomically write the game library JSON file."""
    target = Path(path) if path is not None else library_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    cleaned = [
        item for raw in entries
        if isinstance(raw, dict) and (item := _normalize_entry(raw)) is not None
    ]
    payload = {"schema_version": 1, "games": cleaned}
    tmp_name = ""
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_name = handle.name
            handle.write(json.dumps(payload, indent=2) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, target)
    except OSError:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        raise
    return target


def upsert_entry(
    executable: str | Path,
    *,
    profile_id: str | None = None,
    use_gamemode: bool | None = None,
    use_mangohud: bool | None = None,
    use_game_boost: bool | None = None,
    graphics_backend: str | None = None,
    launch_args: str | None = None,
    path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Insert or update a game entry in the persistent library."""
    exe_str = str(Path(executable).expanduser().resolve())
    entries = load_library(path)
    existing = next((item for item in entries if item["path"] == exe_str), None)
    if existing is None:
        existing = {
            "path": exe_str,
            "name": Path(exe_str).name,
            "profile_id": profile_id,
            "use_gamemode": True if use_gamemode is None else bool(use_gamemode),
            "use_mangohud": False if use_mangohud is None else bool(use_mangohud),
            "use_game_boost": False if use_game_boost is None else bool(use_game_boost),
            "graphics_backend": graphics_backend if graphics_backend in VALID_BACKENDS else "auto",
            "launch_args": "" if launch_args is None else str(launch_args),
            "last_launched": None,
            "launch_count": 0,
        }
        entries.append(existing)
    else:
        if profile_id is not None:
            existing["profile_id"] = profile_id or None
        if use_gamemode is not None:
            existing["use_gamemode"] = bool(use_gamemode)
        if use_mangohud is not None:
            existing["use_mangohud"] = bool(use_mangohud)
        if use_game_boost is not None:
            existing["use_game_boost"] = bool(use_game_boost)
        if graphics_backend in VALID_BACKENDS:
            existing["graphics_backend"] = graphics_backend
        if launch_args is not None:
            existing["launch_args"] = str(launch_args)
    save_library(entries, path)
    return entries


def remove_entry(executable: str | Path, path: str | Path | None = None) -> list[dict[str, Any]]:
    """Remove a game entry from the library by path."""
    target_str = str(Path(executable).expanduser())
    entries = [
        item for item in load_library(path)
        if item["path"] != target_str and str(Path(item["path"])) != target_str
    ]
    save_library(entries, path)
    return entries


def record_launch(executable: str | Path, path: str | Path | None = None) -> list[dict[str, Any]]:
    """Increment launch counter and update timestamp for an entry."""
    exe_str = str(Path(executable).expanduser().resolve())
    entries = load_library(path)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    found = False
    for item in entries:
        if item["path"] == exe_str:
            item["launch_count"] = item.get("launch_count", 0) + 1
            item["last_launched"] = now
            found = True
            break
    if not found:
        entries.append({
            "path": exe_str,
            "name": Path(exe_str).name,
            "profile_id": None,
            "use_gamemode": True,
            "use_mangohud": False,
            "use_game_boost": False,
            "graphics_backend": "auto",
            "launch_args": "",
            "last_launched": now,
            "launch_count": 1,
        })
    save_library(entries, path)
    return entries
