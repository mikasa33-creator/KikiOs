import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from kiki_game_assistant.launcher import _safe_game_id, prefix_path, launch_with_wine


class LauncherTests(unittest.TestCase):
    def test_game_id_is_sanitized(self):
        self.assertEqual(_safe_game_id("../../Bad Game"), "Bad-Game")

    def test_prefix_is_isolated_under_xdg_data_home(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory) / "sample.exe"
            game.touch()
            with patch.dict(os.environ, {"XDG_DATA_HOME": directory}):
                prefix = prefix_path(game, "sample-game")
            self.assertTrue(str(prefix).startswith(directory))
            self.assertIn("sample-game-", prefix.name)

    def test_confirmed_game_shares_prefix_across_launch_executables(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "launcher.exe"
            second = Path(directory) / "game.exe"
            first.touch()
            second.touch()
            with patch.dict(os.environ, {"XDG_DATA_HOME": directory}):
                first_prefix = prefix_path(first, "sample-game")
                second_prefix = prefix_path(second, "sample-game")
            self.assertEqual(first_prefix, second_prefix)

    def test_manual_games_keep_separate_prefixes(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.exe"
            second = Path(directory) / "second.exe"
            first.touch()
            second.touch()
            with patch.dict(os.environ, {"XDG_DATA_HOME": directory}):
                first_prefix = prefix_path(first, "manual-game")
                second_prefix = prefix_path(second, "manual-game")
            self.assertNotEqual(first_prefix, second_prefix)

    def test_rejects_symlink_executable(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "real.exe"
            target.touch()
            link = Path(directory) / "link.exe"
            link.symlink_to(target)
            with patch("kiki_game_assistant.launcher.shutil.which", return_value="/usr/bin/wine"):
                with self.assertRaises(ValueError):
                    launch_with_wine(link, "sample-game")

    def test_missing_wine_fails_without_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory) / "sample.exe"
            game.touch()
            with patch("kiki_game_assistant.launcher.shutil.which", return_value=None):
                with self.assertRaises(FileNotFoundError):
                    launch_with_wine(game, "sample-game")


if __name__ == "__main__":
    unittest.main()
