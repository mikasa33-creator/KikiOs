from __future__ import annotations

import subprocess
import unittest
from unittest.mock import Mock, patch

from kiki_game_assistant.hardware import _run


class HardwareCommandTests(unittest.TestCase):
    def test_commands_are_argument_arrays_without_shell(self) -> None:
        completed = subprocess.CompletedProcess(args=["glxinfo", "-B"], returncode=0, stdout="OpenGL renderer: Test GPU", stderr="")
        runner = Mock(return_value=completed)
        with patch("kiki_game_assistant.hardware.shutil.which", return_value="/usr/bin/glxinfo"), patch(
            "kiki_game_assistant.hardware.subprocess.run", runner
        ):
            result = _run(["glxinfo", "-B"])
        self.assertIn("OpenGL renderer", result)
        self.assertIs(runner.call_args.kwargs["shell"], False)
        self.assertEqual(runner.call_args.args[0], ["glxinfo", "-B"])

    def test_missing_command_is_reported(self) -> None:
        with patch("kiki_game_assistant.hardware.shutil.which", return_value=None):
            self.assertEqual(_run(["not-installed"]), "Not installed")


if __name__ == "__main__":
    unittest.main()
