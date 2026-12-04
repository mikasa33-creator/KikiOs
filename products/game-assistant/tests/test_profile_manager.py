import json
import tempfile
import unittest
from pathlib import Path

from kiki_game_assistant.profile_manager import find_profile, load_profiles, winetricks_recommendations


class ProfileManagerTests(unittest.TestCase):
    def test_loads_bundled_catalog(self):
        profiles = load_profiles()
        self.assertGreaterEqual(len(profiles), 10)

    def test_exact_alias_lookup(self):
        profile = find_profile("GTA 4")
        self.assertIsNotNone(profile)
        self.assertEqual(profile["id"], "grand-theft-auto-iv")

    def test_unknown_title_does_not_fuzzy_match(self):
        self.assertIsNone(find_profile("Grand Theft Auto"))

    def test_candidate_verbs_are_not_verified(self):
        profile = find_profile("Bayonetta")
        recommendations = winetricks_recommendations(profile)
        self.assertEqual(recommendations["verified"], [])
        self.assertEqual(set(recommendations["candidates"]), {"wmp11", "quartz"})

    def test_invalid_catalog_fails_safely(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.json"
            path.write_text("{broken", encoding="utf-8")
            self.assertEqual(load_profiles(path), [])


if __name__ == "__main__":
    unittest.main()
