#!/usr/bin/env python3
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("generate-iso-package-inventory.py")

class InventoryTest(unittest.TestCase):
    def test_inventory_captures_version_source_and_notice(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            out = Path(tmp) / "out"
            status = root / "var/lib/dpkg/status"
            notice = root / "usr/share/doc/demo-runtime/copyright"
            status.parent.mkdir(parents=True)
            notice.parent.mkdir(parents=True)
            status.write_text(
                "Package: demo-runtime\nStatus: install ok installed\n"
                "Version: 2:4.5-1\nArchitecture: amd64\n"
                "Source: demo-source (4.5-1)\n\n",
                encoding="utf-8",
            )
            notice.write_text("Format: fixture\nLicense: MIT\n", encoding="utf-8")
            subprocess.run([sys.executable, str(SCRIPT), str(root), str(out)], check=True)
            with (out / "packages.tsv").open(encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle, delimiter="\t"))
            self.assertEqual(row["package"], "demo-runtime")
            self.assertEqual(row["version"], "2:4.5-1")
            self.assertEqual(row["source"], "demo-source")
            self.assertEqual(row["copyright_notice"], "present")
            self.assertEqual(row["license_declarations"], "MIT")
            self.assertTrue((out / "copyright-notices.tar.gz").is_file())

    def test_empty_status_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, out = Path(tmp) / "root", Path(tmp) / "out"
            status = root / "var/lib/dpkg/status"
            status.parent.mkdir(parents=True)
            status.write_text("", encoding="utf-8")
            result = subprocess.run([sys.executable, str(SCRIPT), str(root), str(out)], capture_output=True)
            self.assertNotEqual(result.returncode, 0)

if __name__ == "__main__":
    unittest.main()
