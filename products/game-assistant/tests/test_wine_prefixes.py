from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from kiki_game_assistant.backends.wine_prefixes import discover_wine_prefixes


class WinePrefixDiscoveryTests(unittest.TestCase):
    def test_detects_prefix_without_modifying_it(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            home.mkdir()
            prefix = root / "ExamplePrefix"
            prefix.mkdir()
            (prefix / "system.reg").write_text("registry", encoding="utf-8")
            (prefix / "user.reg").write_text("registry", encoding="utf-8")
            before = sorted(path.name for path in prefix.iterdir())
            with patch.object(Path, "home", return_value=home):
                found = discover_wine_prefixes((root,))
            after = sorted(path.name for path in prefix.iterdir())
        self.assertEqual([item.name for item in found], ["ExamplePrefix"])
        self.assertEqual(before, after)

    def test_ignores_incomplete_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            home.mkdir()
            (root / "NotAPrefix").mkdir()
            with patch.object(Path, "home", return_value=home):
                self.assertEqual(discover_wine_prefixes((root,)), [])


if __name__ == "__main__":
    unittest.main()
