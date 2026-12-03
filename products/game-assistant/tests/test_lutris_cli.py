from __future__ import annotations

import subprocess
import unittest
from unittest.mock import Mock, patch

from kiki_game_assistant.backends.lutris_cli import LutrisCLI


class LutrisCLITests(unittest.TestCase):
    def test_missing_lutris_is_reported_without_running_process(self) -> None:
        runner = Mock()
        with patch("kiki_game_assistant.backends.lutris_cli.shutil.which", return_value=None):
            result = LutrisCLI(executable=None, runner=runner).version()
        self.assertFalse(result.available)
        self.assertIn("not installed", result.error or "")
        runner.assert_not_called()

    def test_version_uses_argument_array_and_no_shell(self) -> None:
        runner = Mock(return_value=subprocess.CompletedProcess(
            args=["/usr/bin/lutris", "--version"], returncode=0,
            stdout="lutris 0.5.19", stderr=""))
        result = LutrisCLI(executable="/usr/bin/lutris", runner=runner).version()
        self.assertTrue(result.ok)
        self.assertEqual(result.stdout, "lutris 0.5.19")
        kwargs = runner.call_args.kwargs
        self.assertIs(kwargs["shell"], False)
        self.assertEqual(runner.call_args.args[0], ["/usr/bin/lutris", "--version"])

    def test_list_games_requests_json_and_installed_filter(self) -> None:
        runner = Mock(return_value=subprocess.CompletedProcess(
            args=[], returncode=0, stdout='[{"id": 7, "name": "Example"}]', stderr=""))
        result = LutrisCLI(executable="lutris", runner=runner).list_games()
        self.assertTrue(result.ok)
        self.assertEqual(result.data[0]["id"], 7)
        self.assertEqual(runner.call_args.args[0], ["lutris", "--list-games", "--json", "--installed"])

    def test_nonzero_exit_is_preserved(self) -> None:
        runner = Mock(return_value=subprocess.CompletedProcess(args=[], returncode=2, stdout="", stderr="bad args"))
        result = LutrisCLI(executable="lutris", runner=runner).version()
        self.assertFalse(result.ok)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, "bad args")

    def test_timeout_is_handled(self) -> None:
        runner = Mock(side_effect=subprocess.TimeoutExpired(cmd="lutris", timeout=1))
        result = LutrisCLI(executable="lutris", runner=runner).version()
        self.assertFalse(result.ok)
        self.assertIn("timed out", result.error or "")


if __name__ == "__main__":
    unittest.main()
