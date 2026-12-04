"""GTK4 interface for KikiOS SharkPlay."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio

from .hardware import collect_hardware
from .profile_manager import load_profiles
from .scanner import scan_file, scan_folder


class GameAssistant(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(application_id="id.kikios.GameAssistant", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.window = None
        self.game_list = None
        self.status = None

    def do_activate(self) -> None:
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self)
        self.window.set_title("KikiOS SharkPlay")
        self.window.set_default_size(820, 560)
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
        intro = Gtk.Label(label="Find your Windows games, browse compatibility profiles, and check this PC's gaming tools.")
        intro.set_wrap(True)
        intro.set_xalign(0)
        intro.add_css_class("dim-label")
        root.append(intro)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for label, callback in (
            ("Scan EXE", self._choose_file),
            ("Scan Game Folder", self._choose_folder),
            ("Game Profiles", self._show_profiles),
            ("Check Hardware", self._show_hardware),
        ):
            button = Gtk.Button(label=label)
            button.connect("clicked", callback)
            actions.append(button)
        root.append(actions)

        section = Gtk.Label(label="Detected executable files")
        section.set_xalign(0)
        section.add_css_class("title-2")
        root.append(section)
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        self.game_list = Gtk.ListBox()
        self.game_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self.game_list.add_css_class("boxed-list")
        scroll.set_child(self.game_list)
        root.append(scroll)

        self.status = Gtk.Label(label="Choose an EXE or a game folder to begin.")
        self.status.set_xalign(0)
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
        if not paths:
            self.status.set_text("No Windows .exe files found.")
            return
        for path in paths:
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label=f"{path.name}\n{path.parent}")
            label.set_xalign(0)
            label.set_wrap(True)
            label.set_margin_top(8)
            label.set_margin_bottom(8)
            label.set_margin_start(10)
            label.set_margin_end(10)
            row.set_child(label)
            self.game_list.append(row)
        self.status.set_text(
            f"Found {len(paths)} executable candidate(s). File names alone do not confirm game identity."
        )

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
            label="Only verified verbs are installation recommendations. Candidate verbs are unverified and must not be installed automatically."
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
