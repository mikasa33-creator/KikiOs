"""GTK4 interface for KikiOS SharkPlay."""
from __future__ import annotations

import shlex
import subprocess
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk

from .automation_engine import build_game_plan
from .hardware import collect_hardware_snapshot, format_diagnostics_report
from .launcher import (
    VALID_BACKENDS,
    launch_with_wine,
    log_path,
    prefix_info,
    reset_prefix,
)
from .library import load_library, record_launch, remove_entry, upsert_entry
from .profile_manager import load_profiles, winetricks_recommendations
from .scanner import scan_file, scan_folder

TIGER_SHARK_CSS = """
window {
    background-color: #071923;
    color: #eafbff;
}
headerbar {
    background-color: #05131d;
    border-bottom: 1px solid rgba(50, 230, 242, 0.28);
}
.sharkplay-title {
    color: #55eaf2;
    font-weight: 800;
}
.sharkplay-badge {
    background-color: rgba(50, 230, 242, 0.14);
    color: #55eaf2;
    border: 1px solid rgba(50, 230, 242, 0.35);
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 700;
}
.sharkplay-card {
    background-color: #0b2431;
    border: 1px solid rgba(50, 230, 242, 0.22);
    border-radius: 8px;
    padding: 12px;
}
listbox.boxed-list {
    background-color: #0b2431;
    border: 1px solid rgba(50, 230, 242, 0.22);
    border-radius: 8px;
}
listbox.boxed-list row:selected {
    background-color: rgba(50, 230, 242, 0.22);
}
button.suggested-action {
    background-color: #32e6f2;
    color: #051a22;
    font-weight: 700;
}
button.suggested-action:hover {
    background-color: #7df2f9;
}
"""

BACKEND_LABELS = (
    "Auto (detect per GPU)",
    "WineD3D (OpenGL fallback)",
    "DXVK (Vulkan override)",
)


def _format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KiB"
    if size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MiB"
    return f"{size_bytes / (1024 * 1024 * 1024):.2f} GiB"


def _copy_to_clipboard(widget: Gtk.Widget, text: str) -> None:
    clipboard = widget.get_display().get_clipboard()
    clipboard.set(text)


def _perf_mode_is_on() -> bool:
    helper = Path("/usr/local/bin/kikios-performance-mode")
    if not helper.is_file():
        return False
    try:
        res = subprocess.run(
            [str(helper), "status"],
            check=False,
            capture_output=True,
            text=True,
            timeout=1.5,
        )
        return (res.stdout or "").strip() == "on"
    except (OSError, subprocess.TimeoutExpired):
        return False


def _run_game_boost() -> None:
    perf_helper = Path("/usr/local/bin/kikios-performance-mode")
    if perf_helper.is_file():
        try:
            subprocess.run(
                [str(perf_helper), "on", "--quiet"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=4.5,
            )
            return
        except (OSError, subprocess.TimeoutExpired):
            pass
    helper = Path("/usr/local/bin/kikios-game-boost")
    if not helper.is_file():
        return
    try:
        subprocess.run(
            [str(helper), "run"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2.5,
        )
    except (OSError, subprocess.TimeoutExpired):
        pass


class GameAssistant(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(
            application_id="id.kikios.GameAssistant",
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self.window = None
        self.game_list = None
        self.search_entry = None
        self.ignore_utils_toggle = None
        self.perf_mode_button = None
        self.status = None
        self.library_entries: list[dict] = []
        self.visible_entries: list[dict] = []

    def _install_css(self) -> None:
        provider = Gtk.CssProvider()
        provider.load_from_data(TIGER_SHARK_CSS.encode("utf-8"))
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display,
                provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )

    def do_activate(self) -> None:
        if self.window:
            self.window.present()
            return
        self._install_css()
        self.library_entries = load_library()

        self.window = Gtk.ApplicationWindow(application=self)
        self.window.set_title("KikiOS SharkPlay")
        self.window.set_default_size(980, 680)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_margin_top(18)
        root.set_margin_bottom(18)
        root.set_margin_start(18)
        root.set_margin_end(18)
        self.window.set_child(root)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        title_box.set_hexpand(True)
        title = Gtk.Label(label="SharkPlay")
        title.add_css_class("title-1")
        title.add_css_class("sharkplay-title")
        title.set_xalign(0)
        title_box.append(title)
        intro = Gtk.Label(
            label="Manage your Windows game library with isolated Wine prefixes, MangoHud, GameMode, and safe diagnostics."
        )
        intro.set_wrap(True)
        intro.set_xalign(0)
        intro.add_css_class("dim-label")
        title_box.append(intro)
        header.append(title_box)

        badge = Gtk.Label(label="TIGER SHARK EDITION")
        badge.add_css_class("sharkplay-badge")
        badge.set_valign(Gtk.Align.START)
        header.append(badge)
        root.append(header)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for label, callback, css_class in (
            ("Scan EXE", self._choose_file, None),
            ("Scan Folder", self._choose_folder, None),
            ("Configure & Launch", self._analyze_selected, "suggested-action"),
            ("Quick Launch", self._quick_launch_selected, None),
            ("Remove", self._remove_selected, None),
            ("Profiles", self._show_profiles, None),
            ("Hardware", self._show_hardware, None),
        ):
            button = Gtk.Button(label=label)
            if css_class:
                button.add_css_class(css_class)
            button.connect("clicked", callback)
            actions.append(button)
        self.perf_mode_button = Gtk.Button(label="Performance Mode: OFF")
        self.perf_mode_button.connect("clicked", self._toggle_perf_mode)
        actions.append(self.perf_mode_button)
        self._refresh_perf_mode_button()
        root.append(actions)

        filter_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text("Filter saved games by name or folder...")
        self.search_entry.set_hexpand(True)
        self.search_entry.connect("search-changed", lambda _entry: self._render_library())
        filter_row.append(self.search_entry)

        self.ignore_utils_toggle = Gtk.CheckButton(
            label="Skip installers & crash handlers when scanning folders"
        )
        self.ignore_utils_toggle.set_active(True)
        filter_row.append(self.ignore_utils_toggle)
        root.append(filter_row)

        section = Gtk.Label(label="Game Library")
        section.set_xalign(0)
        section.add_css_class("title-2")
        root.append(section)

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        self.game_list = Gtk.ListBox()
        self.game_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.game_list.add_css_class("boxed-list")
        scroll.set_child(self.game_list)
        root.append(scroll)

        self.status = Gtk.Label(label="Ready.")
        self.status.set_xalign(0)
        self.status.set_wrap(True)
        self.status.add_css_class("dim-label")
        root.append(self.status)

        self._render_library()
        if self.library_entries:
            self.status.set_text(
                f"Loaded {len(self.library_entries)} saved game(s) from your SharkPlay library."
            )
        else:
            self.status.set_text("Choose an EXE or scan a game folder to build your library.")
        self.window.present()

    def _render_library(self) -> None:
        while (child := self.game_list.get_first_child()) is not None:
            self.game_list.remove(child)
        query = (self.search_entry.get_text() if self.search_entry else "").strip().casefold()
        self.visible_entries = []
        profiles_by_id = {item["id"]: item.get("name", item["id"]) for item in load_profiles()}

        for entry in self.library_entries:
            haystack = f"{entry.get('name', '')} {entry.get('path', '')}".casefold()
            if query and query not in haystack:
                continue
            self.visible_entries.append(entry)
            exe = Path(entry["path"])
            profile_id = entry.get("profile_id")
            profile_label = profiles_by_id.get(profile_id, "Manual / custom") if profile_id else "Manual / custom"
            flags = [f"Backend: {entry.get('graphics_backend', 'auto')}"]
            if entry.get("use_gamemode", True):
                flags.append("GameMode")
            if entry.get("use_mangohud", False):
                flags.append("MangoHud")
            if not exe.exists():
                flags.append("Missing file")
            launches = entry.get("launch_count", 0)
            row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            row_box.set_margin_top(10)
            row_box.set_margin_bottom(10)
            row_box.set_margin_start(12)
            row_box.set_margin_end(12)

            top_line = Gtk.Label(label=f"{exe.name}  —  {profile_label}")
            top_line.set_xalign(0)
            top_line.set_wrap(True)
            row_box.append(top_line)

            meta_line = Gtk.Label(
                label=f"{exe.parent}   •   {' · '.join(flags)}   •   Launches: {launches}"
            )
            meta_line.set_xalign(0)
            meta_line.set_wrap(True)
            meta_line.add_css_class("dim-label")
            row_box.append(meta_line)

            row = Gtk.ListBoxRow()
            row.set_child(row_box)
            self.game_list.append(row)

        if not self.visible_entries:
            empty = Gtk.Label(
                label="No games match your filter." if query else "Your library is empty. Click Scan EXE or Scan Folder to start."
            )
            empty.set_margin_top(24)
            empty.set_margin_bottom(24)
            empty.add_css_class("dim-label")
            row = Gtk.ListBoxRow()
            row.set_selectable(False)
            row.set_child(empty)
            self.game_list.append(row)

    def _selected_entry(self) -> dict | None:
        row = self.game_list.get_selected_row()
        if row is None:
            self.status.set_text("Select a game from the library first.")
            return None
        index = row.get_index()
        if index < 0 or index >= len(self.visible_entries):
            self.status.set_text("The selected item is not a valid game entry.")
            return None
        return self.visible_entries[index]

    def _chooser(self, title: str, action: Gtk.FileChooserAction, callback) -> None:
        dialog = Gtk.FileChooserNative.new(title, self.window, action, "_Open", "_Cancel")
        dialog.connect("response", callback)
        dialog.show()

    def _choose_file(self, _button) -> None:
        self._chooser("Select a Windows executable", Gtk.FileChooserAction.OPEN, self._file_response)

    def _choose_folder(self, _button) -> None:
        self._chooser("Select a game folder", Gtk.FileChooserAction.SELECT_FOLDER, self._folder_response)

    def _file_response(self, dialog, response) -> None:
        if response == Gtk.ResponseType.ACCEPT:
            selected = dialog.get_file()
            if selected and selected.get_path():
                self._add_paths(scan_file(selected.get_path()))
        dialog.hide()

    def _folder_response(self, dialog, response) -> None:
        if response == Gtk.ResponseType.ACCEPT:
            selected = dialog.get_file()
            if selected and selected.get_path():
                ignore_utils = bool(self.ignore_utils_toggle and self.ignore_utils_toggle.get_active())
                try:
                    self._add_paths(scan_folder(selected.get_path(), ignore_utilities=ignore_utils))
                except OSError as error:
                    self.status.set_text(f"Could not scan folder: {error}")
        dialog.hide()

    def _add_paths(self, paths) -> None:
        existing_paths = {item["path"] for item in self.library_entries}
        added = 0
        for path in paths:
            resolved = str(path.resolve())
            if resolved in existing_paths:
                continue
            self.library_entries = upsert_entry(resolved)
            existing_paths.add(resolved)
            added += 1
        self._render_library()
        if not added:
            self.status.set_text("No new Windows .exe candidates found.")
        else:
            self.status.set_text(
                f"Added {added} executable(s) to your saved library. Select one to configure or launch."
            )

    def _remove_selected(self, _button) -> None:
        entry = self._selected_entry()
        if entry is None:
            return
        self.library_entries = remove_entry(entry["path"])
        self._render_library()
        self.status.set_text(f"Removed {entry.get('name', 'game')} from the library (files and prefix kept intact).")

    def _refresh_perf_mode_button(self, force_state: bool | None = None) -> None:
        if self.perf_mode_button is None:
            return
        active = _perf_mode_is_on() if force_state is None else force_state
        self.perf_mode_button.set_label(
            "Performance Mode: ON" if active else "Performance Mode: OFF"
        )
        if active:
            self.perf_mode_button.add_css_class("suggested-action")
        else:
            self.perf_mode_button.remove_css_class("suggested-action")

    def _toggle_perf_mode(self, _button) -> None:
        helper = Path("/usr/local/bin/kikios-performance-mode")
        if not helper.is_file():
            self.status.set_text("Game/Performance Mode helper is not installed on this system.")
            return
        self.status.set_text("Toggling Game / Performance Mode...")

        def worker() -> None:
            try:
                res = subprocess.run(
                    [str(helper), "toggle"],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=6.0,
                )
                msg = (res.stdout or "").strip().splitlines()[0] if (res.stdout or "").strip() else "Performance Mode updated."
            except (OSError, subprocess.TimeoutExpired) as exc:
                msg = f"Failed to toggle Performance Mode: {exc}"
            active = _perf_mode_is_on()

            def finish() -> bool:
                self._refresh_perf_mode_button(active)
                self.status.set_text(msg)
                return False

            GLib.idle_add(finish)

        threading.Thread(target=worker, daemon=True).start()

    def _quick_launch_selected(self, _button) -> None:
        entry = self._selected_entry()
        if entry is None:
            return
        executable = Path(entry["path"])
        game_id = entry.get("profile_id") or "manual-game"
        target_log = log_path(executable, game_id)
        if bool(entry.get("use_game_boost", False)):
            _run_game_boost()
            self._refresh_perf_mode_button()
        try:
            launch_with_wine(
                executable,
                game_id,
                use_gamemode=bool(entry.get("use_gamemode", True)),
                use_mangohud=bool(entry.get("use_mangohud", False)),
                graphics_backend=str(entry.get("graphics_backend", "auto")),
                launch_args=str(entry.get("launch_args", "")),
                log_file=target_log,
            )
        except (OSError, ValueError) as error:
            self.status.set_text(f"Could not launch {executable.name}: {error}")
            return
        self.library_entries = record_launch(executable)
        self._render_library()
        self.status.set_text(f"Started {executable.name}. Log: {target_log}")

    def _analyze_selected(self, _button) -> None:
        entry = self._selected_entry()
        if entry is None:
            return
        executable = Path(entry["path"])
        profiles = load_profiles()
        choices = ["Manual / unknown game"] + [item.get("name", item.get("id", "Unknown")) for item in profiles]

        dialog = Gtk.Window(title=f"SharkPlay — {executable.name}")
        dialog.set_transient_for(self.window)
        dialog.set_modal(True)
        dialog.set_default_size(740, 640)

        scroll = Gtk.ScrolledWindow()
        dialog.set_child(scroll)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        content.set_margin_top(18)
        content.set_margin_bottom(18)
        content.set_margin_start(18)
        content.set_margin_end(18)
        scroll.set_child(content)

        heading = Gtk.Label(label=f"Game Configuration — {executable.name}")
        heading.add_css_class("title-2")
        heading.add_css_class("sharkplay-title")
        heading.set_xalign(0)
        content.append(heading)

        note = Gtk.Label(
            label="SharkPlay will not guess a game's identity from its filename. Choose a profile or keep it manual."
        )
        note.set_wrap(True)
        note.set_xalign(0)
        note.add_css_class("dim-label")
        content.append(note)

        profile_picker = Gtk.DropDown.new_from_strings(choices)
        current_profile_id = entry.get("profile_id")
        if current_profile_id:
            for idx, profile in enumerate(profiles):
                if profile.get("id") == current_profile_id:
                    profile_picker.set_selected(idx + 1)
                    break
        content.append(profile_picker)

        options_grid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        gamemode_toggle = Gtk.CheckButton(label="Use GameMode when available")
        gamemode_toggle.set_active(bool(entry.get("use_gamemode", True)))
        options_grid.append(gamemode_toggle)

        mangohud_toggle = Gtk.CheckButton(label="Enable MangoHud overlay")
        mangohud_toggle.set_active(bool(entry.get("use_mangohud", False)))
        options_grid.append(mangohud_toggle)
        content.append(options_grid)

        boost_toggle = Gtk.CheckButton(
            label="Activate Game/Performance Mode before launch (performance power, solid UI, stop background apps)"
        )
        boost_toggle.set_active(bool(entry.get("use_game_boost", False)))
        content.append(boost_toggle)

        backend_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        backend_label = Gtk.Label(label="Graphics backend:")
        backend_row.append(backend_label)
        backend_picker = Gtk.DropDown.new_from_strings(list(BACKEND_LABELS))
        current_backend = str(entry.get("graphics_backend", "auto"))
        if current_backend in VALID_BACKENDS:
            backend_picker.set_selected(VALID_BACKENDS.index(current_backend))
        backend_picker.set_hexpand(True)
        backend_row.append(backend_picker)
        content.append(backend_row)

        args_entry = Gtk.Entry()
        args_entry.set_placeholder_text("Optional launch arguments (e.g. -windowed -skipintro)")
        args_entry.set_text(str(entry.get("launch_args", "")))
        content.append(args_entry)

        prefix_label = Gtk.Label(label="Checking prefix status...")
        prefix_label.set_xalign(0)
        prefix_label.set_wrap(True)
        prefix_label.add_css_class("sharkplay-card")
        content.append(prefix_label)

        plan_label = Gtk.Label(label="Analyzing hardware and available gaming tools...")
        plan_label.set_xalign(0)
        plan_label.set_yalign(0)
        plan_label.set_wrap(True)
        plan_label.set_selectable(True)
        plan_label.add_css_class("sharkplay-card")
        content.append(plan_label)

        snapshot_holder: dict[str, dict | None] = {"data": None}

        def selected_profile() -> dict | None:
            idx = profile_picker.get_selected()
            return profiles[idx - 1] if 0 < idx <= len(profiles) else None

        def selected_game_id() -> str:
            profile = selected_profile()
            return profile["id"] if profile else "manual-game"

        def selected_backend() -> str:
            idx = backend_picker.get_selected()
            return VALID_BACKENDS[idx] if 0 <= idx < len(VALID_BACKENDS) else "auto"

        def refresh_prefix_status() -> None:
            game_id = selected_game_id()
            info = prefix_info(executable, game_id)
            state = "Initialized" if info["initialized"] else ("Folder created" if info["exists"] else "Not created yet")
            log_state = str(info["log_path"]) if info["log_exists"] else "No log yet"
            prefix_label.set_text(
                f"Prefix status: {state} ({_format_size(int(info['size_bytes']))})\n"
                f"Path: {info['path']}\n"
                f"Last log: {log_state}"
            )

        def render_plan() -> None:
            snapshot = snapshot_holder["data"]
            if snapshot is None:
                return
            mangohud_toggle.set_sensitive(bool(snapshot.get("mangohud_available")))
            profile = selected_profile()
            tools = {
                "wine": bool(snapshot.get("wine_available")),
                "lutris": bool(snapshot.get("lutris_available")),
                "gamemode": bool(snapshot.get("gamemode_available")),
                "mangohud": bool(snapshot.get("mangohud_available")),
                "vulkan": bool(snapshot.get("vulkan_available")),
            }
            plan = build_game_plan(executable, profile, snapshot, tools)
            lines = [
                f"Game: {plan['game_name']}",
                f"Identity confirmed: {'Yes' if plan['identity_confirmed'] else 'No — manual profile'}",
                f"Confidence: {plan['confidence']}",
                f"Runner: {plan['runner'] or 'Unavailable'}",
                f"Vulkan detected: {'Yes' if plan['vulkan_available'] else 'No'}",
                "",
                "Plan:",
            ]
            lines.extend(f"• {item}" for item in plan["actions"])
            if plan["warnings"]:
                lines.extend(["", "Warnings:"])
                lines.extend(f"• {item}" for item in plan["warnings"])
            if profile:
                recs = winetricks_recommendations(profile)
                if recs["verified"]:
                    lines.append(f"\nVerified Winetricks: {', '.join(recs['verified'])}")
                if recs["candidates"]:
                    lines.append(f"Unverified candidates (manual review only): {', '.join(recs['candidates'])}")
            plan_label.set_text("\n".join(lines))
            launch_button.set_sensitive(bool(plan["runner"]))
            refresh_prefix_status()

        def save_current_settings() -> None:
            profile = selected_profile()
            self.library_entries = upsert_entry(
                executable,
                profile_id=profile["id"] if profile else "",
                use_gamemode=gamemode_toggle.get_active(),
                use_mangohud=mangohud_toggle.get_active(),
                use_game_boost=boost_toggle.get_active(),
                graphics_backend=selected_backend(),
                launch_args=args_entry.get_text().strip(),
            )
            self._render_library()

        button_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        save_button = Gtk.Button(label="Save Settings")
        launch_button = Gtk.Button(label="Launch Game")
        launch_button.add_css_class("suggested-action")
        launch_button.set_sensitive(False)
        open_prefix_btn = Gtk.Button(label="Open Prefix")
        view_log_btn = Gtk.Button(label="View Last Log")
        reset_prefix_btn = Gtk.Button(label="Reset Prefix")
        copy_wt_btn = Gtk.Button(label="Copy Winetricks Cmd")
        close_button = Gtk.Button(label="Close")

        for btn in (save_button, launch_button, open_prefix_btn, view_log_btn, reset_prefix_btn, copy_wt_btn, close_button):
            button_row.append(btn)
        content.append(button_row)

        def on_save(_btn) -> None:
            save_current_settings()
            self.status.set_text(f"Saved launch settings for {executable.name}.")

        def on_launch(_btn) -> None:
            save_current_settings()
            if boost_toggle.get_active():
                _run_game_boost()
                self._refresh_perf_mode_button()
            game_id = selected_game_id()
            target_log = log_path(executable, game_id)
            try:
                launch_with_wine(
                    executable,
                    game_id,
                    use_gamemode=gamemode_toggle.get_active(),
                    use_mangohud=mangohud_toggle.get_active(),
                    graphics_backend=selected_backend(),
                    launch_args=args_entry.get_text().strip(),
                    log_file=target_log,
                )
            except (OSError, ValueError) as error:
                plan_label.set_text(f"Could not launch game: {error}")
                return
            self.library_entries = record_launch(executable)
            self._render_library()
            self.status.set_text(f"Started {executable.name}. Log: {target_log}")
            dialog.close()

        def on_open_prefix(_btn) -> None:
            info = prefix_info(executable, selected_game_id())
            target = Path(info["path"])
            target.mkdir(parents=True, exist_ok=True)
            Gio.AppInfo.launch_default_for_uri(target.as_uri(), None)

        def on_view_log(_btn) -> None:
            info = prefix_info(executable, selected_game_id())
            log_file = Path(info["log_path"])
            log_win = Gtk.Window(title=f"Launch Log — {executable.name}")
            log_win.set_transient_for(dialog)
            log_win.set_default_size(680, 440)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            box.set_margin_top(12)
            box.set_margin_bottom(12)
            box.set_margin_start(12)
            box.set_margin_end(12)
            log_win.set_child(box)
            scroller = Gtk.ScrolledWindow()
            scroller.set_vexpand(True)
            text_view = Gtk.TextView()
            text_view.set_editable(False)
            text_view.set_monospace(True)
            try:
                if log_file.is_symlink():
                    body = "Refusing to read a symbolic link log file."
                elif log_file.is_file():
                    body = log_file.read_text(encoding="utf-8", errors="replace")
                else:
                    body = "No launch log recorded yet."
            except OSError as error:
                body = f"Could not read log: {error}"
            text_view.get_buffer().set_text(body)
            scroller.set_child(text_view)
            box.append(scroller)
            btn_close = Gtk.Button(label="Close")
            btn_close.connect("clicked", lambda _b: log_win.close())
            box.append(btn_close)
            log_win.present()

        def on_reset_prefix(_btn) -> None:
            confirm = Gtk.Window(title="Confirm Prefix Reset")
            confirm.set_transient_for(dialog)
            confirm.set_modal(True)
            confirm.set_default_size(420, 160)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            box.set_margin_top(16)
            box.set_margin_bottom(16)
            box.set_margin_start(16)
            box.set_margin_end(16)
            confirm.set_child(box)
            msg = Gtk.Label(
                label=f"Delete the isolated Wine prefix for {executable.name}? Game files will NOT be touched."
            )
            msg.set_wrap(True)
            msg.set_xalign(0)
            box.append(msg)
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            cancel_btn = Gtk.Button(label="Cancel")
            do_reset_btn = Gtk.Button(label="Delete Prefix")
            do_reset_btn.add_css_class("destructive-action")
            cancel_btn.connect("clicked", lambda _b: confirm.close())

            def confirm_delete(_b) -> None:
                try:
                    removed = reset_prefix(executable, selected_game_id())
                except (OSError, ValueError) as error:
                    plan_label.set_text(f"Could not reset prefix: {error}")
                else:
                    plan_label.set_text(
                        "Prefix deleted. It will be recreated cleanly on next launch."
                        if removed else "No existing prefix folder to delete."
                    )
                    refresh_prefix_status()
                confirm.close()

            do_reset_btn.connect("clicked", confirm_delete)
            row.append(cancel_btn)
            row.append(do_reset_btn)
            box.append(row)
            confirm.present()

        def on_copy_winetricks(_btn) -> None:
            profile = selected_profile()
            if not profile:
                plan_label.set_text("Select a matching game profile to build a Winetricks command.")
                return
            recs = winetricks_recommendations(profile)
            verbs = recs["verified"] or recs["candidates"]
            if not verbs:
                plan_label.set_text(f"No Winetricks verbs listed for {profile.get('name', 'this profile')}.")
                return
            prefix = prefix_info(executable, profile["id"])["path"]
            quoted_verbs = " ".join(shlex.quote(str(verb)) for verb in verbs)
            cmd = f"WINEPREFIX={shlex.quote(str(prefix))} winetricks {quoted_verbs}"
            _copy_to_clipboard(dialog, cmd)
            plan_label.set_text(
                f"Copied command to clipboard (review carefully before running):\n{cmd}"
            )

        save_button.connect("clicked", on_save)
        launch_button.connect("clicked", on_launch)
        open_prefix_btn.connect("clicked", on_open_prefix)
        view_log_btn.connect("clicked", on_view_log)
        reset_prefix_btn.connect("clicked", on_reset_prefix)
        copy_wt_btn.connect("clicked", on_copy_winetricks)
        close_button.connect("clicked", lambda _b: dialog.close())
        profile_picker.connect("notify::selected", lambda *_args: render_plan())

        refresh_prefix_status()
        dialog.present()

        def worker() -> None:
            snapshot = collect_hardware_snapshot()

            def apply_snapshot() -> bool:
                snapshot_holder["data"] = snapshot
                render_plan()
                return False

            GLib.idle_add(apply_snapshot)

        threading.Thread(target=worker, daemon=True).start()

    def _show_profiles(self, _button) -> None:
        profiles = load_profiles()
        dialog = Gtk.Window(title="SharkPlay Game Profiles")
        dialog.set_transient_for(self.window)
        dialog.set_modal(True)
        dialog.set_default_size(700, 560)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        content.set_margin_top(16)
        content.set_margin_bottom(16)
        content.set_margin_start(16)
        content.set_margin_end(16)
        dialog.set_child(content)

        heading = Gtk.Label(label=f"Compatibility catalog · {len(profiles)} profiles")
        heading.add_css_class("title-2")
        heading.add_css_class("sharkplay-title")
        heading.set_xalign(0)
        content.append(heading)

        search = Gtk.SearchEntry()
        search.set_placeholder_text("Search game name, alias, or genre...")
        content.append(search)

        note = Gtk.Label(
            label="Verified verbs and unverified candidates are displayed separately. No Winetricks verbs are installed automatically."
        )
        note.set_xalign(0)
        note.set_wrap(True)
        note.add_css_class("dim-label")
        content.append(note)

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        listing = Gtk.ListBox()
        listing.set_selection_mode(Gtk.SelectionMode.NONE)
        listing.add_css_class("boxed-list")
        scroll.set_child(listing)
        content.append(scroll)

        def populate() -> None:
            while (child := listing.get_first_child()) is not None:
                listing.remove(child)
            needle = search.get_text().strip().casefold()
            shown = 0
            for profile in profiles:
                aliases = " ".join(str(a) for a in profile.get("aliases", []))
                blob = f"{profile.get('name', '')} {profile.get('id', '')} {aliases} {profile.get('genre', '')}".casefold()
                if needle and needle not in blob:
                    continue
                shown += 1
                config = profile.get("winetricks", {})
                verified = config.get("verified", []) if isinstance(config, dict) else []
                candidates = config.get("candidates", []) if isinstance(config, dict) else []
                verified_text = ", ".join(verified) if verified else "None verified"
                candidate_text = ", ".join(
                    item.get("verb", "") for item in candidates if isinstance(item, dict)
                ) or "None listed"
                detail = (
                    f"{profile.get('name', 'Unknown game')}  ({profile.get('genre', 'Game')})\n"
                    f"Status: {profile.get('status', 'unknown')} · Confidence: {profile.get('confidence', 'unknown')}\n"
                    f"Winetricks verified: {verified_text}\n"
                    f"Unverified candidates: {candidate_text}\n"
                    f"Runners: {', '.join(profile.get('runners', []))}\n"
                    f"{profile.get('notes', '')}"
                )
                label = Gtk.Label(label=detail)
                label.set_xalign(0)
                label.set_wrap(True)
                label.set_margin_top(10)
                label.set_margin_bottom(10)
                label.set_margin_start(10)
                label.set_margin_end(10)
                row = Gtk.ListBoxRow()
                row.set_child(label)
                listing.append(row)
            if shown == 0:
                empty = Gtk.Label(label="No matching profiles found.")
                empty.set_margin_top(20)
                empty.set_margin_bottom(20)
                listing.append(empty)

        search.connect("search-changed", lambda _e: populate())
        populate()

        close = Gtk.Button(label="Close")
        close.connect("clicked", lambda _button: dialog.close())
        content.append(close)
        dialog.present()

    def _show_hardware(self, _button) -> None:
        dialog = Gtk.Window(title="Hardware and gaming tools")
        dialog.set_transient_for(self.window)
        dialog.set_modal(True)
        dialog.set_default_size(680, 480)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        content.set_margin_top(16)
        content.set_margin_bottom(16)
        content.set_margin_start(16)
        content.set_margin_end(16)
        dialog.set_child(content)

        heading = Gtk.Label(label="System Diagnostics")
        heading.add_css_class("title-2")
        heading.add_css_class("sharkplay-title")
        heading.set_xalign(0)
        content.append(heading)

        report_box = Gtk.ScrolledWindow()
        report_box.set_vexpand(True)
        report_view = Gtk.TextView()
        report_view.set_editable(False)
        report_view.set_monospace(True)
        report_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        report_view.get_buffer().set_text("Scanning hardware and gaming tools in background...")
        report_box.set_child(report_view)
        content.append(report_box)

        latest_report = {"text": ""}

        button_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        copy_button = Gtk.Button(label="Copy Report")
        copy_button.add_css_class("suggested-action")
        copy_button.set_sensitive(False)
        refresh_button = Gtk.Button(label="Refresh")
        close_button = Gtk.Button(label="Close")
        button_row.append(copy_button)
        button_row.append(refresh_button)
        button_row.append(close_button)
        content.append(button_row)

        def load_async() -> None:
            copy_button.set_sensitive(False)
            report_view.get_buffer().set_text("Scanning hardware and gaming tools in background...")

            def worker() -> None:
                snapshot = collect_hardware_snapshot()
                report = format_diagnostics_report(snapshot)

                def apply_report() -> bool:
                    latest_report["text"] = report
                    report_view.get_buffer().set_text(report)
                    copy_button.set_sensitive(True)
                    return False

                GLib.idle_add(apply_report)

            threading.Thread(target=worker, daemon=True).start()

        copy_button.connect(
            "clicked",
            lambda _b: _copy_to_clipboard(dialog, latest_report["text"]),
        )
        refresh_button.connect("clicked", lambda _b: load_async())
        close_button.connect("clicked", lambda _b: dialog.close())

        dialog.present()
        load_async()


def main() -> None:
    GameAssistant().run()


if __name__ == "__main__":
    main()
