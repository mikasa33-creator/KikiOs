import tempfile
import unittest
from pathlib import Path

from kiki_game_assistant.automation_engine import build_game_plan


class AutomationEngineTests(unittest.TestCase):
    def test_unknown_game_is_conservative(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory) / "game.exe"
            game.touch()
            plan = build_game_plan(
                game, None, {"vulkan_available": False},
                {"wine": True, "lutris": True, "gamemode": False, "mangohud": False, "vulkan": False},
            )
        self.assertFalse(plan["identity_confirmed"])
        self.assertIsNone(plan["profile_id"])
        self.assertEqual(plan["automatic_changes"], [])
        self.assertTrue(any("unknown" in item.lower() for item in plan["warnings"]))

    def test_unverified_verbs_are_never_promoted(self):
        profile = {
            "id": "sample-game", "name": "Sample Game", "runners": ["wine"],
            "confidence": "low",
            "winetricks": {"verified": [], "candidates": [{"verb": "sample"}]},
        }
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory) / "game.exe"
            game.touch()
            plan = build_game_plan(game, profile, {"vulkan_available": False},
                                   {"wine": True, "gamemode": False, "mangohud": False, "vulkan": False})
        self.assertEqual(plan["verified_winetricks"], [])
        self.assertEqual(plan["unverified_candidate_count"], 1)
        self.assertTrue(any("never be installed" in item for item in plan["warnings"]))

    def test_vulkan_does_not_force_dxvk(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory) / "game.exe"
            game.touch()
            plan = build_game_plan(game, None, {"vulkan_available": True},
                                   {"wine": True, "gamemode": False, "mangohud": False, "vulkan": True})
        self.assertFalse(any("force DXVK" in item for item in plan["warnings"]))
        self.assertTrue(any("DXVK/VKD3D still require" in item for item in plan["actions"]))


if __name__ == "__main__":
    unittest.main()
