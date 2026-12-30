#!/usr/bin/env python3
"""KikiOS GTK4 command palette for the native Labwc/Wayland desktop.

Provides a fast Spotlight-style launcher with application discovery, real icons,
and optional SharkPlay quick access. Window overlays that require X11 are not
started in the native Wayland session; Waybar and Labwc provide those controls.
"""
from __future__ import annotations

import configparser
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

PALETTE_CSS = """
window {
    background-color: #0b0e1a;
    color: #f1f5ff;
    font-family: "Noto Sans", sans-serif;
}
window.kikios-palette {
    background-color: rgba(14, 18, 34, 0.96);
    border: 1px solid rgba(148, 163, 255, 0.24);
    border-radius: 14px;
}
window.kikios-pod {
    background-color: rgba(11, 14, 26, 0.90);
    border: 1px solid rgba(148, 163, 255, 0.18);
    border-radius: 10px;
}
entry.palette-search {
    background-color: #161b31;
    color: #f1f5ff;
    border: 1px solid rgba(148, 163, 255, 0.22);
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 14px;
}
entry.palette-search:focus {
    border-color: #38bdf8;
}
button.accent-btn {
    background-color: #38bdf8;
    color: #09101f;
    font-weight: 700;
    border-radius: 8px;
    padding: 4px 12px;
    min-height: 26px;
}
button.accent-btn:hover {
    background-color: #7dd3fc;
}
button.subtle-btn {
    background-color: rgba(255, 255, 255, 0.05);
    color: #d6ddf4;
    border: 1px solid rgba(148, 163, 255, 0.14);
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 12px;
}
button.subtle-btn:hover {
    background-color: rgba(168, 85, 247, 0.20);
    border-color: rgba(168, 85, 247, 0.45);
    color: #ffffff;
}
button.ws-btn {
    background-color: transparent;
    color: #8d98ba;
    border: none;
    border-radius: 7px;
    padding: 3px 9px;
    min-height: 26px;
    font-size: 12px;
    font-weight: 600;
}
button.ws-btn.active {
    background-color: rgba(56, 189, 248, 0.20);
    color: #f1f5ff;
}
button.danger-btn {
    background-color: rgba(248, 113, 113, 0.14);
    color: #fca5a5;
    border: 1px solid rgba(248, 113, 113, 0.30);
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 11px;
}
button.danger-btn:hover {
    background-color: rgba(248, 113, 113, 0.28);
    color: #ffffff;
}
label.section-label {
    color: #8d98ba;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.4px;
}
label.muted-small {
    color: #8d98ba;
    font-size: 11px;
}
listbox.palette-list {
    background-color: transparent;
}
listbox.palette-list row {
    padding: 8px 10px;
    border-radius: 9px;
}
listbox.palette-list row:hover,
listbox.palette-list row:selected {
    background-color: rgba(168, 85, 247, 0.20);
}
"""

WORKSPACE_COUNT = 4
FIELD_CODES_RE = re.compile(r"\s+%[fFuUdDnNickvm]")


def install_css() -> None:
    provider = Gtk.CssProvider()
    provider.load_from_data(PALETTE_CSS.encode("utf-8"))
    display = Gdk.Display.get_default()
    if display is not None:
        Gtk.StyleContext.add_provider_for_display(
            display,
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )


def _run_quiet(cmd: list[str], timeout: float = 2.0) -> str:
    if not cmd or not shutil.which(cmd[0]):
        return ""
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        return res.stdout if res.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _spawn(cmd: list[str]) -> None:
    if not cmd:
        return
    try:
        subprocess.Popen(cmd, start_new_session=True, shell=False)
    except OSError:
        pass


def get_screen_width() -> int:
    out = _run_quiet(["xrandr", "--current"])
    for line in out.splitlines():
        match = re.search(r"\bconnected\b.*?\b(\d+)x(\d+)\+\d+\+\d+", line)
        if match:
            return max(640, int(match.group(1)))
    return 1280


def pin_window_x11(title: str, x: int, y: int) -> None:
    if not shutil.which("wmctrl"):
        return
    _run_quiet(["wmctrl", "-r", title, "-e", f"0,{x},{y},-1,-1"])
    _run_quiet(["wmctrl", "-r", title, "-b", "add,above,sticky,skip_taskbar,skip_pager"])


def switch_workspace(index: int) -> None:
    if shutil.which("wmctrl"):
        _run_quiet(["wmctrl", "-s", str(index)])


def current_workspace() -> int:
    out = _run_quiet(["wmctrl", "-d"])
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "*":
            try:
                return int(parts[0])
            except ValueError:
                return 0
    return 0


def list_open_windows() -> list[tuple[str, str, str]]:
    out = _run_quiet(["wmctrl", "-l"])
    items: list[tuple[str, str, str]] = []
    skip_titles = {
        "KikiOS Bar Left",
        "KikiOS Bar Right",
        "KikiOS Launcher",
        "KikiOS Windows",
        "Desktop",
    }
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) < 4:
            continue
        win_id, ws, _host, title = parts
        if title.strip() in skip_titles or ws == "-1":
            continue
        items.append((win_id, ws, title.strip()))
    return items


def discover_desktop_apps() -> list[dict[str, str]]:
    search_dirs = [
        Path.home() / ".local" / "share" / "applications",
        Path("/usr/local/share/applications"),
        Path("/usr/share/applications"),
    ]
    apps: list[dict[str, str]] = []
    seen_names: set[str] = set()
    for directory in search_dirs:
        if not directory.is_dir():
            continue
        for entry in sorted(directory.glob("*.desktop")):
            parser = configparser.ConfigParser(interpolation=None)
            try:
                parser.read(entry, encoding="utf-8")
            except (OSError, configparser.Error):
                continue
            if not parser.has_section("Desktop Entry"):
                continue
            sec = parser["Desktop Entry"]
            if sec.get("Type", "") != "Application":
                continue
            if sec.get("NoDisplay", "false").lower() == "true":
                continue
            if sec.get("Hidden", "false").lower() == "true":
                continue
            name = sec.get("Name", "").strip()
            raw_exec = sec.get("Exec", "").strip()
            if not name or not raw_exec:
                continue
            key = name.casefold()
            if key in seen_names:
                continue
            seen_names.add(key)
            cleaned_exec = FIELD_CODES_RE.sub("", raw_exec).strip()
            apps.append({
                "name": name,
                "comment": sec.get("Comment", "").strip(),
                "exec": cleaned_exec,
                "icon": sec.get("Icon", "application-x-executable").strip(),
                "terminal": sec.get("Terminal", "false").lower(),
                "categories": sec.get("Categories", ""),
            })
    apps.sort(key=lambda item: item["name"].casefold())
    return apps


def load_sharkplay_games() -> list[dict]:
    data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    lib_file = data_home / "kikios" / "sharkplay" / "library.json"
    try:
        payload = json.loads(lib_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    games = payload.get("games", []) if isinstance(payload, dict) else []
    return [g for g in games if isinstance(g, dict) and isinstance(g.get("path"), str)]


def launch_app_entry(entry: dict[str, str]) -> None:
    try:
        argv = shlex.split(entry["exec"])
    except ValueError:
        return
    if not argv:
        return
    if entry.get("terminal") == "true":
        terminal = shutil.which("foot")
        if not terminal:
            return
        argv = [terminal, "-e", *argv]
    _spawn(argv)


class MinimalHudApp(Gtk.Application):
    """Optional minimal floating top-corner helper bar."""

    def __init__(self) -> None:
        super().__init__(application_id="id.kikios.KikiShellHud")
        self.left_win = None
        self.right_win = None
        self.ws_buttons: list[Gtk.Button] = []
        self.clock_label = None
        self._last_width = 0

    def do_activate(self) -> None:
        if self.left_win:
            self.left_win.present()
            self.right_win.present()
            return
        install_css()
        self._build_left()
        self._build_right()
        self._tick()
        GLib.timeout_add(1500, self._tick)

    def _build_left(self) -> None:
        win = Gtk.ApplicationWindow(application=self)
        win.set_title("KikiOS Bar Left")
        win.set_decorated(False)
        win.set_resizable(False)
        win.add_css_class("kikios-pod")

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        box.set_margin_top(4)
        box.set_margin_bottom(4)
        box.set_margin_start(6)
        box.set_margin_end(6)
        win.set_child(box)

        btn = Gtk.Button(label="Apps")
        btn.add_css_class("accent-btn")
        btn.connect("clicked", lambda _b: _spawn(["kikishell-hub"]))
        box.append(btn)

        self.ws_buttons = []
        for idx in range(WORKSPACE_COUNT):
            wb = Gtk.Button(label=str(idx + 1))
            wb.add_css_class("ws-btn")
            wb.connect("clicked", lambda _b, i=idx: (switch_workspace(i), self._tick()))
            box.append(wb)
            self.ws_buttons.append(wb)

        self.left_win = win
        win.present()

    def _build_right(self) -> None:
        win = Gtk.ApplicationWindow(application=self)
        win.set_title("KikiOS Bar Right")
        win.set_decorated(False)
        win.set_resizable(False)
        win.add_css_class("kikios-pod")

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.set_margin_top(4)
        box.set_margin_bottom(4)
        box.set_margin_start(8)
        box.set_margin_end(8)
        win.set_child(box)

        games_btn = Gtk.Button(label="SharkPlay")
        games_btn.add_css_class("subtle-btn")
        games_btn.connect("clicked", lambda _b: _spawn(["kiki-game-assistant"]))
        box.append(games_btn)

        win_btn = Gtk.Button(label="Windows")
        win_btn.add_css_class("subtle-btn")
        win_btn.connect("clicked", lambda _b: _spawn(["kikishell-overview"]))
        box.append(win_btn)

        self.clock_label = Gtk.Label(label="--:--")
        box.append(self.clock_label)

        power_btn = Gtk.Button(label="Power")
        power_btn.add_css_class("danger-btn")
        power_btn.connect("clicked", lambda _b: _spawn(["wlogout"]))
        box.append(power_btn)

        self.right_win = win
        win.present()

    def _tick(self) -> bool:
        if self.clock_label:
            self.clock_label.set_text(time.strftime("%H:%M"))
        active_ws = current_workspace()
        for idx, btn in enumerate(self.ws_buttons):
            if idx == active_ws:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")
        width = get_screen_width()
        if width != self._last_width:
            self._last_width = width
            pin_window_x11("KikiOS Bar Left", 12, 10)
            pin_window_x11("KikiOS Bar Right", max(260, width - 290), 10)
        return True


class CommandPaletteApp(Gtk.Application):
    """Clean Midnight Indigo Spotlight-style launcher (Alt+Space / Super+Space)."""

    def __init__(self) -> None:
        super().__init__(application_id="id.kikios.KikiShellHub")
        self.apps: list[dict[str, str]] = []
        self.visible_apps: list[dict[str, str]] = []
        self.listbox = None
        self.search = None

    def do_activate(self) -> None:
        install_css()
        self.apps = discover_desktop_apps()

        win = Gtk.ApplicationWindow(application=self)
        win.set_title("KikiOS Launcher")
        win.set_decorated(False)
        win.set_default_size(600, 480)
        win.add_css_class("kikios-palette")

        key_ctl = Gtk.EventControllerKey()
        key_ctl.connect("key-pressed", self._on_key_pressed)
        win.add_controller(key_ctl)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_margin_top(16)
        root.set_margin_bottom(14)
        root.set_margin_start(16)
        root.set_margin_end(16)
        win.set_child(root)

        self.search = Gtk.Entry()
        self.search.add_css_class("palette-search")
        self.search.set_placeholder_text("Search applications, settings, or games...")
        self.search.connect("changed", lambda _e: self._populate())
        self.search.connect("activate", lambda _e: self._launch_first())
        root.append(self.search)

        games = load_sharkplay_games()
        if games:
            g_label = Gtk.Label(label="SharkPlay Library")
            g_label.add_css_class("section-label")
            g_label.set_xalign(0)
            root.append(g_label)

            g_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            for game in games[:4]:
                gb = Gtk.Button(label=Path(game["path"]).stem)
                gb.add_css_class("subtle-btn")
                gb.connect("clicked", lambda _b: (_spawn(["kiki-game-assistant"]), self.quit()))
                g_row.append(gb)
            root.append(g_row)

        quick = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        quick_actions = [("Files", ["thunar"]), ("Terminal", ["foot"])]
        browser = next((name for name in ("x-www-browser", "firefox-esr", "chromium", "brave-browser") if shutil.which(name)), None)
        if browser:
            quick_actions.append(("Browser", [browser]))
        if shutil.which("kiki-game-assistant"):
            quick_actions.append(("SharkPlay", ["kiki-game-assistant"]))
        for label, cmd in quick_actions:
            if not shutil.which(cmd[0]):
                continue
            qb = Gtk.Button(label=label)
            qb.add_css_class("subtle-btn")
            qb.set_hexpand(True)
            qb.connect("clicked", lambda _b, c=cmd: (_spawn(c), self.quit()))
            quick.append(qb)
        root.append(quick)

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        self.listbox = Gtk.ListBox()
        self.listbox.add_css_class("palette-list")
        self.listbox.connect("row-activated", self._on_row_activated)
        scroll.set_child(self.listbox)
        root.append(scroll)

        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        hint = Gtk.Label(label="Enter to open  ·  Esc to close")
        hint.add_css_class("muted-small")
        hint.set_xalign(0)
        hint.set_hexpand(True)
        footer.append(hint)

        power_btn = Gtk.Button(label="Menu Power")
        power_btn.add_css_class("danger-btn")
        power_btn.connect("clicked", lambda _b: (_spawn(["wlogout", "-b", "5", "-c", "16", "-r", "16"]), self.quit()))
        footer.append(power_btn)
        root.append(footer)

        self._populate()
        win.present()
        self.search.grab_focus()

    def _on_key_pressed(self, _ctl, keyval: int, _keycode: int, _state) -> bool:
        if keyval == Gdk.KEY_Escape:
            self.quit()
            return True
        if keyval == Gdk.KEY_Down and self.search and self.search.has_focus():
            first_row = self.listbox.get_row_at_index(0)
            if first_row is not None:
                self.listbox.select_row(first_row)
                first_row.grab_focus()
                return True
        return False

    def _populate(self) -> None:
        while (child := self.listbox.get_first_child()) is not None:
            self.listbox.remove(child)
        query = (self.search.get_text() if self.search else "").strip().casefold()
        self.visible_apps = []
        for app in self.apps:
            blob = f"{app['name']} {app['comment']} {app['categories']}".casefold()
            if query and query not in blob:
                continue
            self.visible_apps.append(app)
            if len(self.visible_apps) > 60:
                break

            row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            icon_name = app["icon"]
            if icon_name.startswith("/") and Path(icon_name).is_file():
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(icon_name, 24, 24, True)
                    icon = Gtk.Image.new_from_paintable(Gdk.Texture.new_for_pixbuf(pixbuf))
                except Exception:
                    icon = Gtk.Image.new_from_icon_name("application-x-executable")
            else:
                icon = Gtk.Image.new_from_icon_name(icon_name or "application-x-executable")
            icon.set_pixel_size(24)
            row_box.append(icon)

            text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            text_box.set_hexpand(True)
            title = Gtk.Label(label=app["name"])
            title.set_xalign(0)
            text_box.append(title)
            if app["comment"]:
                sub = Gtk.Label(label=app["comment"])
                sub.set_xalign(0)
                sub.add_css_class("muted-small")
                sub.set_ellipsize(3)
                text_box.append(sub)
            row_box.append(text_box)

            row = Gtk.ListBoxRow()
            row.set_child(row_box)
            self.listbox.append(row)

    def _launch_first(self) -> None:
        if self.visible_apps:
            launch_app_entry(self.visible_apps[0])
            self.quit()

    def _on_row_activated(self, _lb, row: Gtk.ListBoxRow) -> None:
        idx = row.get_index()
        if 0 <= idx < len(self.visible_apps):
            launch_app_entry(self.visible_apps[idx])
            self.quit()


class WindowOverviewApp(Gtk.Application):
    """Simple clean window switcher list."""

    def __init__(self) -> None:
        super().__init__(application_id="id.kikios.KikiShellOverview")
        self.lb = None
        self.header = None
        self.windows: list[tuple[str, str, str]] = []

    def do_activate(self) -> None:
        install_css()
        win = Gtk.ApplicationWindow(application=self)
        win.set_title("KikiOS Windows")
        win.set_decorated(False)
        win.set_default_size(520, 360)
        win.add_css_class("kikios-palette")

        key_ctl = Gtk.EventControllerKey()
        key_ctl.connect("key-pressed", lambda _c, kv, _kc, _st: (self.quit(), True)[1] if kv == Gdk.KEY_Escape else False)
        win.add_controller(key_ctl)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(16)
        box.set_margin_bottom(14)
        box.set_margin_start(16)
        box.set_margin_end(16)
        win.set_child(box)

        self.header = Gtk.Label(label="Open Windows")
        self.header.add_css_class("section-label")
        self.header.set_xalign(0)
        box.append(self.header)

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        self.lb = Gtk.ListBox()
        self.lb.add_css_class("palette-list")
        self.lb.connect("row-activated", self._on_activate)
        scroll.set_child(self.lb)
        box.append(scroll)

        close_btn = Gtk.Button(label="Close")
        close_btn.add_css_class("subtle-btn")
        close_btn.connect("clicked", lambda _b: self.quit())
        box.append(close_btn)

        self._reload()
        win.present()

    def _reload(self) -> None:
        while (child := self.lb.get_first_child()) is not None:
            self.lb.remove(child)
        self.windows = list_open_windows()
        self.header.set_text(f"Open Windows ({len(self.windows)})")
        for win_id, ws, title in self.windows:
            row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            lbl = Gtk.Label(label=f"Workspace {int(ws) + 1}  —  {title}")
            lbl.set_xalign(0)
            lbl.set_hexpand(True)
            lbl.set_ellipsize(3)
            row_box.append(lbl)

            kill_btn = Gtk.Button(label="Close")
            kill_btn.add_css_class("danger-btn")
            kill_btn.connect("clicked", lambda _b, wid=win_id: self._close_window(wid))
            row_box.append(kill_btn)

            row = Gtk.ListBoxRow()
            row.set_child(row_box)
            self.lb.append(row)

        if not self.windows:
            empty = Gtk.Label(label="No open windows.")
            empty.add_css_class("muted-small")
            row = Gtk.ListBoxRow()
            row.set_selectable(False)
            row.set_child(empty)
            self.lb.append(row)

    def _close_window(self, win_id: str) -> None:
        _run_quiet(["wmctrl", "-i", "-c", win_id])
        GLib.timeout_add(180, lambda: (self._reload(), False)[1])

    def _on_activate(self, _lb, row: Gtk.ListBoxRow) -> None:
        idx = row.get_index()
        if 0 <= idx < len(self.windows):
            _run_quiet(["wmctrl", "-i", "-a", self.windows[idx][0]])
            self.quit()


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "--hub"
    if mode in ("--hud", "--overview"):
        print("KikiShell HUD/Overview are not used in the native Wayland session; use Waybar and Labwc window switching.")
        return 0
    return CommandPaletteApp().run([])


if __name__ == "__main__":
    raise SystemExit(main())
