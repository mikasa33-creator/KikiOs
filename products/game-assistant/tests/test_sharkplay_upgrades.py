import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from kiki_game_assistant.hardware import format_diagnostics_report
from kiki_game_assistant.launcher import (
    launch_with_wine,
    log_path,
    prefix_info,
    prefix_path,
    reset_prefix,
)
from kiki_game_assistant.library import (
    load_library,
    record_launch,
    remove_entry,
    upsert_entry,
)
from kiki_game_assistant.scanner import is_utility_executable, scan_folder


class LibraryTests(unittest.TestCase):
    def test_upsert_record_and_remove(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / "Game.exe"
            game.touch()
            lib_file = root / "library.json"

            upsert_entry(
                game,
                profile_id="portal-2",
                use_gamemode=True,
                use_mangohud=True,
                graphics_backend="dxvk",
                launch_args="-novid -windowed",
                path=lib_file,
            )
            entries = load_library(lib_file)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["profile_id"], "portal-2")
            self.assertTrue(entries[0]["use_mangohud"])
            self.assertEqual(entries[0]["graphics_backend"], "dxvk")
            self.assertEqual(entries[0]["launch_args"], "-novid -windowed")

            record_launch(game, path=lib_file)
            entries = load_library(lib_file)
            self.assertEqual(entries[0]["launch_count"], 1)
            self.assertIsNotNone(entries[0]["last_launched"])

            remove_entry(game, path=lib_file)
            self.assertEqual(load_library(lib_file), [])

    def test_corrupt_library_recovers_safely(self):
        with tempfile.TemporaryDirectory() as directory:
            broken = Path(directory) / "library.json"
            broken.write_text("{not valid json", encoding="utf-8")
            self.assertEqual(load_library(broken), [])


class ScannerUtilityFilterTests(unittest.TestCase):
    def test_identifies_installers_and_crash_handlers(self):
        self.assertTrue(is_utility_executable("unins000.exe"))
        self.assertTrue(is_utility_executable("VC_redist.x64.exe"))
        self.assertTrue(is_utility_executable("UnityCrashHandler64.exe"))
        self.assertFalse(is_utility_executable("SkyrimSE.exe"))

    def test_scan_folder_optionally_skips_utilities(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "Game.exe").touch()
            (root / "unins000.exe").touch()
            (root / "dxsetup.exe").touch()

            all_exes = scan_folder(root, ignore_utilities=False)
            filtered = scan_folder(root, ignore_utilities=True)
            self.assertEqual(len(all_exes), 3)
            self.assertEqual([p.name for p in filtered], ["Game.exe"])


class LauncherUpgradeTests(unittest.TestCase):
    def test_launch_supports_mangohud_backend_args_and_log(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / "Sample.exe"
            game.touch()
            target_log = root / "logs" / "sample.log"

            with patch.dict(os.environ, {"XDG_DATA_HOME": str(root / "data")}):
                with patch("kiki_game_assistant.launcher.shutil.which") as which:
                    which.side_effect = lambda name: {
                        "wine": "/usr/bin/wine",
                        "gamemoderun": "/usr/bin/gamemoderun",
                        "mangohud": "/usr/bin/mangohud",
                    }.get(name)
                    with patch("kiki_game_assistant.launcher.subprocess.Popen") as popen:
                        launch_with_wine(
                            game,
                            "sample-game",
                            use_gamemode=True,
                            use_mangohud=True,
                            graphics_backend="wined3d",
                            launch_args='-windowed "-res=1280x720"',
                            log_file=target_log,
                        )
            args, kwargs = popen.call_args
            self.assertEqual(
                args[0],
                [
                    "/usr/bin/gamemoderun",
                    "/usr/bin/mangohud",
                    "/usr/bin/wine",
                    str(game.resolve()),
                    "-windowed",
                    "-res=1280x720",
                ],
            )
            self.assertFalse(kwargs["shell"])
            self.assertEqual(kwargs["env"]["PROTON_USE_WINED3D"], "1")
            self.assertTrue(target_log.parent.is_dir())

    def test_rejects_invalid_backend(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory) / "Sample.exe"
            game.touch()
            with patch("kiki_game_assistant.launcher.shutil.which", return_value="/usr/bin/wine"):
                with self.assertRaises(ValueError):
                    launch_with_wine(game, "sample-game", graphics_backend="vulkan-magic")

    def test_prefix_info_and_reset(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / "Sample.exe"
            game.touch()
            with patch.dict(os.environ, {"XDG_DATA_HOME": str(root / "data")}):
                info_before = prefix_info(game, "sample-game")
                self.assertFalse(info_before["exists"])
                self.assertFalse(reset_prefix(game, "sample-game"))

                pfx = prefix_path(game, "sample-game")
                (pfx / "drive_c").mkdir(parents=True)
                (pfx / "drive_c" / "file.bin").write_bytes(b"1234")
                lg = log_path(game, "sample-game")
                lg.parent.mkdir(parents=True, exist_ok=True)
                lg.write_text("ok", encoding="utf-8")

                info_after = prefix_info(game, "sample-game")
                self.assertTrue(info_after["exists"])
                self.assertTrue(info_after["initialized"])
                self.assertEqual(info_after["size_bytes"], 4)
                self.assertTrue(info_after["log_exists"])

                self.assertTrue(reset_prefix(game, "sample-game"))
                self.assertFalse(pfx.exists())


class DiagnosticsReportTests(unittest.TestCase):
    def test_formats_report_text(self):
        snapshot = {
            "display": {
                "Operating system": "Linux 6.12",
                "Wine": "wine-10.0",
                "MangoHud": "Available",
            }
        }
        report = format_diagnostics_report(snapshot)
        self.assertIn("KikiOS SharkPlay — System Diagnostics Report", report)
        self.assertIn("Wine: wine-10.0", report)
        self.assertIn("MangoHud: Available", report)


if __name__ == "__main__":
    unittest.main()
