"""Read-only local SharkPlay game compatibility profile catalog."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PROFILE_PATHS = (
    Path(__file__).resolve().parents[2] / "data" / "game-profiles" / "profiles.json",
    Path("/usr/share/kikios/sharkplay/game-profiles/profiles.json"),
)


def load_profiles(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load the bundled JSON catalog. Invalid or missing data fails safely."""
    candidates = [Path(path)] if path else list(PROFILE_PATHS)
    payload = None
    for catalog_path in candidates:
        try:
            payload = json.loads(catalog_path.read_text(encoding="utf-8"))
            break
        except (OSError, json.JSONDecodeError):
            continue
    if payload is None:
        return []
    profiles = payload.get("profiles", []) if isinstance(payload, dict) else []
    if not isinstance(profiles, list):
        return []
    return [
        item for item in profiles
        if isinstance(item, dict)
        and isinstance(item.get("id"), str)
        and isinstance(item.get("name"), str)
    ]


def find_profile(query: str, profiles: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
    """Find an exact normalized name, ID, or alias; never guess fuzzy matches."""
    needle = " ".join(query.casefold().split())
    if not needle:
        return None
    for profile in profiles if profiles is not None else load_profiles():
        names = [profile.get("id", ""), profile.get("name", "")]
        names.extend(profile.get("aliases", []))
        if any(" ".join(str(name).casefold().split()) == needle for name in names):
            return profile
    return None


def winetricks_recommendations(profile: dict[str, Any]) -> dict[str, list[str]]:
    """Return only explicitly verified verbs separately from unverified candidates."""
    config = profile.get("winetricks", {})
    if not isinstance(config, dict):
        return {"verified": [], "candidates": []}
    verified = config.get("verified", [])
    candidates = config.get("candidates", [])
    return {
        "verified": [v for v in verified if isinstance(v, str)],
        "candidates": [
            item["verb"] for item in candidates
            if isinstance(item, dict) and isinstance(item.get("verb"), str)
        ],
    }
