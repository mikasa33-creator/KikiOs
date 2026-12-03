"""GTK4 interface for the KikiOS Game Assistant MVP."""
from __future__ import annotations

import json
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio

from .backends.lutris_cli import LutrisCLI
from .backends.wine_prefixes import discover_wine_prefixes
from .hardware import collect_hardware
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
        self.window.set_title("KikiOS Game Assistant")
        self.window.set_default_size(820, 560)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for edge in ("top", "bottom", "start", "end"):
            getattr(root, f"set_margin_{edge}")(18)
        self.window.set_child(root)
        title = Gtk.Label(label="Game Assistant")
        title.add_css_class("title-1")
        title.set_xalign(0)
        root.append(title)
        intro = Gtk.Label(label="Find your Windows games and check whether this PC has the tools they may need.")
        intro.set_wrap(True)
        intro.set_xalign(0)
        intro.add_css_class("dim-label")
        root.append(intro)
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        buttons = (
            ("Scan EXE", self._choose_file),
            ("Scan Game Folder", self._choose_folder),
            ("Check Hardware", self._show_hardware),
            ("Lutris Library", self._show_lutris_library),
            ("Wine Prefixes", self._show_wine_prefixes),
        )
        for label, callback in buttons:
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
            label = Gtk.Label(label=f"{path.name}\\n{path.parent}")
            label.set_xalign(0)
            label.set_wrap(True)
            for edge in ("top", "bottom", "start", "end"):
                getattr(label, f"set_margin_{edge}")(8 if edge in ("top", "bottom") else 10)
            row.set_child(label)
            self.game_list.append(row)
        self.status.set_text(f"Found {len(paths)} executable candidate(s). This does not confirm game identity.")

    def _show_text_dialog(self, title: str, body: str) -> None:
        dialog = Gtk.Window(title=title)
        dialog.set_transient_for(self.window)
        dialog.set_modal(True)
        dialog.set_default_size(680, 440)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        for edge in ("top", "bottom", "start", "end"):
            getattr(content, f"set_margin_{edge}")(16)
        dialog.set_child(content)
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        label = Gtk.Label(label=body)
        label.set_xalign(0)
        label.set_yalign(0)
        label.set_wrap(True)
        label.set_selectable(True)
        scroll.set_child(label)
        content.append(scroll)
        close = Gtk.Button(label="Close")
        close.connect("clicked", lambda _button: dialog.close())
        content.append(close)
        dialog.present()

    def _show_lutris_library(self, _button) -> None:
        result = LutrisCLI().list_games(installed_only=True)
        if not result.available:
            body = result.error or "Lutris is not available."
        elif not result.ok:
            body = result.error or result.stderr or f"Lutris exited with status {result.returncode}."
        elif result.data is not None:
            body = json.dumps(result.data, ensure_ascii=False, indent=2)
        else:
            body = result.stdout or "Lutris returned an empty game list."
        self._show_text_dialog("Installed Lutris Games (read-only)", body)

    def _show_wine_prefixes(self, _button) -> None:
        prefixes = discover_wine_prefixes()
        if prefixes:
            body = "\\n\\n".join(f"{item.name}\\n{item.path}" for item in prefixes)
        else:
            body = "No Wine prefixes found in the common locations.\\n\\nThis check is read-only and does not create a prefix."
        self._show_text_dialog("Wine Prefixes (read-only)", body)

    def _show_hardware(self, _button) -> None:
        details = collect_hardware()
        body = "\\n".join(f"{name}: {value}" for name, value in details.items())
        self._show_text_dialog("Hardware and gaming tools", body)


def main() -> None:
    GameAssistant().run()


if __name__ == "__main__":
    main()
