"""Deterministic, conservative game setup planning for proprietary SharkPlay.

This module produces recommendations only. It never installs packages, edits
system settings, changes existing Wine prefixes, or executes game files.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any


def _tool_available(name: str) -> bool:
    return shutil.which(name) is not None


def build_game_plan(
    executable: str | Path,
    profile: dict[str, Any] | None,
    hardware: dict[str, Any] | None = None,
    available_tools: dict[str, bool] | None = None,
) -> dict[str, Any]:
    """Build a safe, explainable plan from an explicitly selected game profile."""
    game_path = Path(executable).expanduser()
    hardware = hardware or {}
    tools = available_tools or {
        "wine": _tool_available("wine") or _tool_available("wine64"),
        "lutris": _tool_available("lutris"),
        "gamemode": _tool_available("gamemoderun"),
        "mangohud": _tool_available("mangohud"),
        "vulkan": bool(hardware.get("vulkan_available", False)),
    }
    profile = profile if isinstance(profile, dict) else None
    game_name = profile.get("name", game_path.stem) if profile else game_path.stem
    runners = profile.get("runners", []) if profile else []
    runners = [item for item in runners if isinstance(item, str)] if isinstance(runners, list) else []
    winetricks = profile.get("winetricks", {}) if profile else {}
    verified = winetricks.get("verified", []) if isinstance(winetricks, dict) else []
    candidates = winetricks.get("candidates", []) if isinstance(winetricks, dict) else []
    verified = [item for item in verified if isinstance(item, str)] if isinstance(verified, list) else []
    candidates = candidates if isinstance(candidates, list) else []

    actions: list[str] = []
    warnings: list[str] = []
    if profile:
        actions.append(f"Game identity selected explicitly: {game_name}.")
    else:
        warnings.append("Game identity is unknown. Select a matching profile before relying on game-specific advice.")
    wine_supported = not profile or "wine" in runners
    if tools.get("wine") and wine_supported:
        actions.append("Wine is available and supported by this profile. A dedicated per-game prefix can be used for isolation.")
    elif not tools.get("wine"):
        warnings.append("Wine is not installed; SharkPlay will not install it automatically.")
    else:
        warnings.append("This profile does not list Wine as a supported runner; SharkPlay will not force it.")
    if tools.get("gamemode"):
        actions.append("GameMode is available and can be requested for this launch.")
    else:
        actions.append("GameMode is unavailable; launch can continue without it.")
    if tools.get("mangohud"):
        actions.append("MangoHud is available as an optional overlay; it stays disabled by default.")
    else:
        actions.append("MangoHud is unavailable; no overlay will be injected.")
    if hardware.get("vulkan_available") and tools.get("vulkan", True):
        actions.append("Vulkan was detected. DXVK/VKD3D still require game- and driver-specific evidence.")
    else:
        warnings.append("Vulkan was not confirmed. Do not force DXVK or VKD3D.")
    if verified:
        actions.append("Profile lists verified Winetricks verbs: " + ", ".join(verified) + ". They are shown for review, not installed automatically.")
    if candidates:
        warnings.append("Unverified Winetricks candidates exist. They will never be installed automatically.")
    if not tools.get("wine") and "lutris" in runners and tools.get("lutris"):
        warnings.append("Lutris is present, but automated Lutris entry creation is not implemented in this release.")
    elif "lutris" in runners and tools.get("lutris"):
        actions.append("Lutris is available; this release uses a dedicated direct-Wine launch instead of editing Lutris entries.")

    return {
        "game_name": game_name,
        "profile_id": profile.get("id") if profile else None,
        "identity_confirmed": profile is not None,
        "confidence": profile.get("confidence", "unknown") if profile else "manual",
        "runner": "wine" if tools.get("wine") and wine_supported else None,
        "prefix_policy": "new-dedicated-prefix-per-game",
        "gamemode_available": bool(tools.get("gamemode")),
        "mangohud_available": bool(tools.get("mangohud")),
        "vulkan_available": bool(hardware.get("vulkan_available", tools.get("vulkan", False))),
        "verified_winetricks": verified,
        "unverified_candidate_count": len(candidates),
        "actions": actions,
        "warnings": warnings,
        "automatic_changes": [],
    }
