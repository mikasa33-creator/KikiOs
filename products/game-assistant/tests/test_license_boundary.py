"""Static tests protecting the proprietary/Lutris process boundary.

Run with:
    python3 -m unittest discover -s tests -v

These checks are guardrails, not a legal determination.
"""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src" / "kiki_game_assistant"


class LutrisImportBoundaryTests(unittest.TestCase):
    def test_application_does_not_import_lutris_modules(self) -> None:
        violations: list[str] = []

        for path in SOURCE.rglob("*.py"):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            except (OSError, SyntaxError) as error:
                self.fail(f"Could not inspect {path}: {error}")

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name == "lutris" or alias.name.startswith("lutris."):
                            violations.append(f"{path.relative_to(ROOT)}:{node.lineno}: import {alias.name}")
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    if module == "lutris" or module.startswith("lutris."):
                        violations.append(f"{path.relative_to(ROOT)}:{node.lineno}: from {module} import ...")

        self.assertEqual(
            violations,
            [],
            "Game Assistant must not import Lutris implementation modules. "
            "Use the independent CLI adapter instead.\n" + "\n".join(violations),
        )

    def test_source_tree_does_not_vendor_lutris_python_package(self) -> None:
        vendored = [
            path for path in SOURCE.rglob("*.py")
            if path.parent.name.lower() == "lutris"
        ]
        self.assertEqual(
            vendored,
            [],
            "Do not vendor Lutris Python modules inside Game Assistant.",
        )


if __name__ == "__main__":
    unittest.main()
