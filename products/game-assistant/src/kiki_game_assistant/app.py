"""GTK4 interface for KikiOS SharkPlay."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio

from .automation_engine import build_game_plan
from .hardware import collect_hardware, collect_hardware_snapshot
from .launcher import launch_with_wine
from .profile_manager import load_profiles
from .scanner import scan_file, scan_folder


class GameAssistant(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(application_id="id.kikios.GameAssistant", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.window = None
        self.game_list = None
        self.status = None
        self.detected_paths = []

    def do_activate(self) -> None:
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self)
        self.window.set_title("KikiOS SharkPlay")
        self.window.set_default_size(900, 620)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_margin_top(18)
        root.set_margin_bottom(18)
        root.set_margin_start(18)
        root.set_margin_end(18)
        self.window.set_child(root)

        title = Gtk.Label(label="SharkPlay")
        title.add_css_class("title-1")
        title.set_xalign(0)
        root.append(title)
        intro = Gtk.Label(
            label="Find Windows games, inspect compatibility, and build a safe per-game launch plan."
        )
        intro.set_wrap(True)
        intro.set_xalign(0)
        intro.add_css_class("dim-label")
        root.append(intro)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for label, callback in (
            ("Scan EXE", self._choose_file),
            ("Scan Game Folder", self._choose_folder),
            ("Analyze selected game", self._analyze_selected),
            ("Game Profiles", self._show_profiles),
            ("Check Hardware", self._show_hardware),
        ):
            button = Gtk.Button(label=label)
            button.connect("clicked", callback)
            actions.append(button)
        root.append(actions)

        section = Gtk.Label(label="Detected executable candidates — select one to analyze")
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

        self.status = Gtk.Label(label="Choose an EXE or a game folder to begin.")
        self.status.set_xalign(0)
        self.status.set_wrap(True)
        self.status.add_css_class("dim-label")
        root.append(self.status)
        self.window.present()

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
                try:
                    self._add_paths(scan_folder(selected.get_path()))
                except OSError as error:
                    self.status.set_text(f"Could not scan folder: {error}")
        dialog.hide()

    def _add_paths(self, paths) -> None:
        added = 0
        for path in paths:
            resolved = path.resolve()
            if resolved in self.detected_paths:
                continue
            self.detected_paths.append(resolved)
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label=f"{resolved.name}\n{resolved.parent}")
            label.set_xalign(0)
            label.set_wrap(True)
            label.set_margin_top(8)
            label.set_margin_bottom(8)
            label.set_margin_start(10)
            label.set_margin_end(10)
            row.set_child(label)
            self.game_list.append(row)
            added += 1
        if not added:
            self.status.set_text("No new Windows .exe candidates found.")
        else:
            self.status.set_text(
                f"Added {added} executable candidate(s). Select a row and analyze it; filenames alone do not confirm identity."
            )

    def _analyze_selected(self, _button) -> None:
        row = self.game_list.get_selected_row()
        if row is None:
            self.status.set_text("Select a detected executable first.")
            return
        index = row.get_index()
        if index < 0 or index >= len(self.detected_paths):
            self.status.set_text("The selected executable is no longer available.")
            return
        executable = self.detected_paths[index]
        profiles = load_profiles()
        choices = ["Manual / unknown game"] + [item.get("name", item.get("id", "Unknown")) for item in profiles]

        dialog = Gtk.Window(title=f"SharkPlay plan — {executable.name}")
        dialog.set_transient_for(self.window)
        dialog.set_modal(True)
        dialog.set_default_size(680, 520)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        content.set_margin_top(18)
        content.set_margin_bottom(18)
        content.set_margin_start(18)
        content.set_margin_end(18)
        dialog.set_child(content)

        heading = Gtk.Label(label="Choose the game identity")
        heading.add_css_class("title-2")
        heading.set_xalign(0)
        content.append(heading)
        note = Gtk.Label(
            label="SharkPlay will not guess a game's identity from its filename. Choose a known profile or keep it as an unknown game."
        )
        note.set_wrap(True)
        note.set_xalign(0)
        note.add_css_class("dim-label")
        content.append(note)
        profile_picker = Gtk.DropDown.new_from_strings(choices)
        content.append(profile_picker)
        gamemode_toggle = Gtk.CheckButton(label="Use GameMode when available")
        gamemode_toggle.set_active(True)
        content.append(gamemode_toggle)

        plan_label = Gtk.Label(label="Build a plan to inspect the detected hardware and available tools.")
        plan_label.set_xalign(0)
        plan_label.set_yalign(0)
        plan_label.set_wrap(True)
        plan_label.set_selectable(True)
        content.append(plan_label)

        plan_state = {"profile": None, "built": False}
        build_button = Gtk.Button(label="Build compatibility plan")
        content.append(build_button)
        launch_button = Gtk.Button(label="Launch with isolated Wine prefix")
        launch_button.set_sensitive(False)
        content.append(launch_button)
        close_button = Gtk.Button(label="Close")
        close_button.connect("clicked", lambda _button: dialog.close())
        content.append(close_button)

        def build_plan(_button) -> None:
            selected = profile_picker.get_selected()
            profile = profiles[selected - 1] if selected > 0 and selected - 1 < len(profiles) else None
            snapshot = collect_hardware_snapshot()
            tools = {
                "wine": bool(snapshot.get("wine_available")),
                "lutris": bool(snapshot.get("lutris_available")),
                "gamemode": bool(snapshot.get("gamemode_available")),
                "mangohud": bool(snapshot.get("mangohud_available")),
                "vulkan": bool(snapshot.get("vulkan_available")),
            }
            plan = build_game_plan(executable, profile, snapshot, tools)
            plan_state["profile"] = profile
            plan_state["built"] = True
            lines = [
                f"Game: {plan['game_name']}",
                f"Identity confirmed: {'Yes' if plan['identity_confirmed'] else 'No — manual profile needed'}",
                f"Profile confidence: {plan['confidence']}",
                f"Runner: {plan['runner'] or 'Unavailable'}",
                "Prefix: dedicated per-game prefix; existing prefixes are not modified",
                "",
                "Plan:",
            ]
            lines.extend(f"• {item}" for item in plan["actions"])
            if plan["warnings"]:
                lines.extend(["", "Warnings:"])
                lines.extend(f"• {item}" for item in plan["warnings"])
            lines.extend(["", "No system settings or packages will be changed."])
            plan_label.set_text("\n".join(lines))
            launch_button.set_sensitive(bool(plan["runner"]))

        def launch(_button) -> None:
            profile = plan_state["profile"]
            game_id = profile.get("id") if profile else "manual-game"
            try:
                launch_with_wine(
                    executable,
                    game_id,
                    use_gamemode=gamemode_toggle.get_active(),
                )
            except (OSError, ValueError) as error:
                plan_label.set_text(f"Could not launch game: {error}")
                return
            self.status.set_text(
                f"Started {executable.name} with an isolated SharkPlay Wine prefix."
            )
            dialog.close()

        build_button.connect("clicked", build_plan)
        launch_button.connect("clicked", launch)
        dialog.present()

    def _show_profiles(self, _button) -> None:
        profiles = load_profiles()
        dialog = Gtk.Window(title="SharkPlay Game Profiles")
        dialog.set_transient_for(self.window)
        dialog.set_modal(True)
        dialog.set_default_size(680, 520)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        content.set_margin_top(16)
        content.set_margin_bottom(16)
        content.set_margin_start(16)
        content.set_margin_end(16)
        dialog.set_child(content)

        heading = Gtk.Label(label=f"Compatibility catalog · {len(profiles)} profiles")
        heading.add_css_class("title-2")
        heading.set_xalign(0)
        content.append(heading)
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
        for profile in profiles:
            config = profile.get("winetricks", {})
            verified = config.get("verified", []) if isinstance(config, dict) else []
            candidates = config.get("candidates", []) if isinstance(config, dict) else []
            verified_text = ", ".join(verified) if verified else "None verified"
            candidate_text = ", ".join(
                item.get("verb", "") for item in candidates if isinstance(item, dict)
            ) or "None listed"
            detail = (
                f"{profile.get('name', 'Unknown game')}\n"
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
        if not profiles:
            empty = Gtk.Label(label="No profile catalog found. Reinstall SharkPlay data files.")
            empty.set_margin_top(20)
            listing.append(empty)
        scroll.set_child(listing)
        content.append(scroll)
        close = Gtk.Button(label="Close")
        close.connect("clicked", lambda _button: dialog.close())
        content.append(close)
        dialog.present()

    def _show_hardware(self, _button) -> None:
        details = collect_hardware()
        dialog = Gtk.Window(title="Hardware and gaming tools")
        dialog.set_transient_for(self.window)
        dialog.set_modal(True)
        dialog.set_default_size(620, 420)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        content.set_margin_top(16)
        content.set_margin_bottom(16)
        content.set_margin_start(16)
        content.set_margin_end(16)
        dialog.set_child(content)
        heading = Gtk.Label(label="System check")
        heading.add_css_class("title-2")
        heading.set_xalign(0)
        content.append(heading)
        for name, value in details.items():
            line = Gtk.Label(label=f"{name}: {value}")
            line.set_xalign(0)
            line.set_wrap(True)
            content.append(line)
        close = Gtk.Button(label="Close")
        close.connect("clicked", lambda _button: dialog.close())
        content.append(close)
        dialog.present()


def main() -> None:
    GameAssistant().run()


if __name__ == "__main__":
    main()
