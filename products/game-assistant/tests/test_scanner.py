import tempfile
import unittest
from pathlib import Path
from kiki_game_assistant.scanner import scan_file, scan_folder

class ScannerTests(unittest.TestCase):
    def test_scan_file_accepts_exe_case_insensitively(self):
        with tempfile.TemporaryDirectory() as temp:
            executable = Path(temp) / "Game.EXE"
            executable.touch()
            self.assertEqual(scan_file(executable), [executable.resolve()])

    def test_scan_file_rejects_non_executable(self):
        with tempfile.TemporaryDirectory() as temp:
            file_path = Path(temp) / "readme.txt"
            file_path.touch()
            self.assertEqual(scan_file(file_path), [])

    def test_scan_folder_finds_nested_executables(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            nested = root / "bin"
            nested.mkdir()
            (root / "Launcher.exe").touch()
            (nested / "Game.exe").touch()
            (root / "notes.txt").touch()
            found = scan_folder(root)
            self.assertEqual({item.name for item in found}, {"Launcher.exe", "Game.exe"})

    def test_scan_folder_rejects_missing_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(NotADirectoryError):
                scan_folder(Path(temp) / "missing")

if __name__ == "__main__":
    unittest.main()