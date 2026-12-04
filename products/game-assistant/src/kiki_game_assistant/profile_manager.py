"""Read-only local SharkPlay game compatibility profile catalog."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_PROFILE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "game-profiles"
    / "profiles.json"
)


def load_profiles(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load the bundled JSON catalog. Invalid or missing data fails safely."""
    catalog_path = Path(path) if path else DEFAULT_PROFILE_PATH
    try:
        payload = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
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
