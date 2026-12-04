import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from kiki_game_assistant.launcher import launch_with_wine


class LauncherProcessTests(unittest.TestCase):
    def test_launch_uses_isolated_prefix_and_no_shell(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / "Sample Game.exe"
            game.touch()
            with patch.dict(os.environ, {"XDG_DATA_HOME": str(root / "data")}):
                with patch("kiki_game_assistant.launcher.shutil.which") as which:
                    which.side_effect = lambda name: {
                        "wine": "/usr/bin/wine",
                        "gamemoderun": "/usr/bin/gamemoderun",
                    }.get(name)
                    with patch("kiki_game_assistant.launcher.subprocess.Popen") as popen:
                        launch_with_wine(game, "sample-game", use_gamemode=True)
            args, kwargs = popen.call_args
            self.assertEqual(args[0][0], "/usr/bin/gamemoderun")
            self.assertEqual(args[0][1], "/usr/bin/wine")
            self.assertEqual(args[0][2], str(game.resolve()))
            self.assertFalse(kwargs["shell"])
            self.assertIn("sample-game-", kwargs["env"]["WINEPREFIX"])
            self.assertTrue(Path(kwargs["env"]["WINEPREFIX"]).is_dir())


if __name__ == "__main__":
    unittest.main()
