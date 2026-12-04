import tempfile
import unittest
from pathlib import Path

from kiki_game_assistant.scanner import scan_file, scan_folder


class ScannerSymlinkTests(unittest.TestCase):
    def test_scan_file_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "real.exe"
            target.touch()
            link = root / "linked.exe"
            link.symlink_to(target)
            self.assertEqual(scan_file(link), [])

    def test_scan_folder_skips_symlink_executables(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "real.exe"
            target.touch()
            link = root / "linked.exe"
            link.symlink_to(target)
            self.assertEqual(scan_folder(root), [target])


if __name__ == "__main__":
    unittest.main()
