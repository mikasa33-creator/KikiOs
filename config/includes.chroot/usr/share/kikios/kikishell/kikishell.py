#!/usr/bin/env python3
"""KikiShell — Original 'Abyssal HUD' desktop shell for KikiOS.

Instead of a Windows bottom taskbar, macOS dock, or Ubuntu left rail,
KikiShell leaves every screen edge open and places two small floating
Sonar Corner Pods in the top corners, paired with a centered Command Hub
(apps + SharkPlay games + workspaces + system controls) and a live Window
Overview.

Modes:
  --hud       Start the top-left Fin Pod & top-right Depth Capsule.
  --hub       Open the centered Abyssal Command Hub.
  --overview  Open the Sonar Window Overview.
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
from gi.repository import Gdk, GLib, Gtk

ABYSSAL_CSS = """
window {
    background-color: #041017;
    color: #eafbff;
    font-family: "Noto Sans", sans-serif;
}
window.kikishell-pod {
    background-color: rgba(4, 16, 23, 0.92);
    border: 1px solid rgba(50, 230, 242, 0.50);
    border-radius: 6px;
}
window.kikishell-hub {
    background-color: rgba(4, 16, 23, 0.96);
    border: 1px solid #32e6f2;
    border-radius: 6px;
}
button.fin-trigger {
    background-color: #32e6f2;
    color: #041017;
    font-weight: 800;
    border-radius: 4px;
    padding: 4px 10px;
    min-height: 26px;
}
button.fin-trigger:hover {
    background-color: #7df2f9;
}
button.radar-ws {
    background-color: rgba(14, 42, 56, 0.72);
    color: #8db9c4;
    border: 1px solid rgba(50, 230, 242, 0.18);
    border-radius: 4px;
    padding: 3px 8px;
    min-height: 24px;
    font-family: monospace;
    font-size: 11px;
}
button.radar-ws.active {
    background-color: rgba(50, 230, 242, 0.22);
    color: #55eaf2;
    border: 1px solid #32e6f2;
    font-weight: 700;
}
button.depth-btn {
    background-color: transparent;
    color: #eafbff;
    border: none;
    padding: 3px 8px;
    font-family: monospace;
    font-size: 12px;
}
button.depth-btn:hover {
    background-color: rgba(50, 230, 242, 0.16);
    border-radius: 4px;
}
button.hub-chip {
    background-color: #0b2431;
    color: #eafbff;
    border: 1px solid rgba(50, 230, 242, 0.28);
    border-radius: 4px;
    padding: 6px 10px;
}
button.hub-chip:hover {
    border-color: #32e6f2;
    background-color: rgba(50, 230, 242, 0.18);
}
button.hub-danger {
    background-color: rgba(255, 90, 101, 0.16);
    color: #ff8b93;
    border: 1px solid rgba(255, 90, 101, 0.45);
    border-radius: 4px;
    padding: 6px 10px;
}
button.hub-danger:hover {
    background-color: rgba(255, 90, 101, 0.30);
}
label.kicker {
    color: #55eaf2;
    font-family: monospace;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1px;
}
entry.hub-search {
    background-color: #081e29;
    color: #eafbff;
    border: 1px solid #32e6f2;
    border-radius: 4px;
    padding: 8px 10px;
    font-size: 14px;
}
listbox.hub-list {
    background-color: transparent;
}
listbox.hub-list row {
    padding: 7px 10px;
    border-radius: 4px;
    border: 1px solid transparent;
}
listbox.hub-list row:hover,
listbox.hub-list row:selected {
    background-color: rgba(50, 230, 242, 0.18);
    border-color: rgba(50, 230, 242, 0.45);
}
"""

WORKSPACE_COUNT = 4
FIELD_CODES_RE = re.compile(r"\s+%[fFuUdDnNickvm]")


def install_css() -> None:
    provider = Gtk.CssProvider()
    provider.load_from_data(ABYSSAL_CSS.encode("utf-8"))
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
    """Position and pin a floating pod window via wmctrl on X11."""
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
    """Return list of (win_id, workspace_idx, title)."""
    out = _run_quiet(["wmctrl", "-l"])
    items: list[tuple[str, str, str]] = []
    skip_titles = {"KikiOS Fin Pod", "KikiOS Depth Capsule", "KikiOS Control Drawer", "Desktop"}
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) < 4:
            continue
        win_id, ws, _host, title = parts
        if title.strip() in skip_titles or ws == "-1":
            continue
        items.append((win_id, ws, title.strip()))
    return items


def read_memory_pct() -> int:
    total = available = 0
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                total = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                available = int(line.split()[1])
    except (OSError, ValueError, IndexError):
        return 0
    if total <= 0:
        return 0
    return max(0, min(100, round(((total - available) / total) * 100)))


def _read_cpu_times() -> tuple[int, int]:
    try:
        line = Path("/proc/stat").read_text(encoding="utf-8").splitlines()[0]
        values = [int(v) for v in line.split()[1:8]]
        idle = values[3] + (values[4] if len(values) > 4 else 0)
        return idle, sum(values)
    except (OSError, ValueError, IndexError):
        return 0, 0


def discover_desktop_apps() -> list[dict[str, str]]:
    """Parse standard .desktop launchers for the Abyssal Command Hub."""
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


def toggle_conky() -> None:
    if _run_quiet(["pgrep", "-x", "conky"]).strip():
        _run_quiet(["pkill", "-x", "conky"])
    elif shutil.which("kiki-monitor"):
        _spawn(["kiki-monitor"])


def launch_app_entry(entry: dict[str, str]) -> None:
    try:
        argv = shlex.split(entry["exec"])
    except ValueError:
        return
    if not argv:
        return
    if entry.get("terminal") == "true" and shutil.which("xfce4-terminal"):
        argv = ["xfce4-terminal", "-e", entry["exec"]]
    _spawn(argv)


class AbyssalHudApp(Gtk.Application):
    """Top-left Fin Pod & top-right Depth Capsule."""

    def __init__(self) -> None:
        super().__init__(application_id="id.kikios.KikiShellHud")
        self.fin_win = None
        self.depth_win = None
        self.drawer_win = None
        self.ws_buttons: list[Gtk.Button] = []
        self.depth_label = None
        self._last_cpu = _read_cpu_times()

    def do_activate(self) -> None:
        if self.fin_win:
            self.fin_win.present()
            self.depth_win.present()
            return
        install_css()
        self._build_fin_pod()
        self._build_depth_pod()
        self._refresh_stats()
        GLib.timeout_add(1500, self._refresh_stats)
        GLib.timeout_add(350, self._reposition_pods)

    def _build_fin_pod(self) -> None:
        win = Gtk.ApplicationWindow(application=self)
        win.set_title("KikiOS Fin Pod")
        win.set_decorated(False)
        win.set_resizable(False)
        win.add_css_class("kikishell-pod")

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.set_margin_top(6)
        box.set_margin_bottom(6)
        box.set_margin_start(8)
        box.set_margin_end(8)
        win.set_child(box)

        fin_btn = Gtk.Button(label="◆ KIKI")
        fin_btn.add_css_class("fin-trigger")
        fin_btn.set_tooltip_text("Open Abyssal Command Hub")
        fin_btn.connect("clicked", lambda _b: _spawn(["kikishell-hub"]))
        box.append(fin_btn)

        self.ws_buttons = []
        for idx in range(WORKSPACE_COUNT):
            ws_btn = Gtk.Button(label=f"{idx + 1}")
            ws_btn.add_css_class("radar-ws")
            ws_btn.set_tooltip_text(f"Switch to Sonar Sector {idx + 1}")
            ws_btn.connect("clicked", lambda _b, i=idx: self._on_switch_ws(i))
            box.append(ws_btn)
            self.ws_buttons.append(ws_btn)

        sp_btn = Gtk.Button(label="▶")
        sp_btn.add_css_class("radar-ws")
        sp_btn.set_tooltip_text("Launch SharkPlay")
        sp_btn.connect("clicked", lambda _b: _spawn(["kiki-game-assistant"]))
        box.append(sp_btn)

        self.fin_win = win
        win.present()

    def _build_depth_pod(self) -> None:
        win = Gtk.ApplicationWindow(application=self)
        win.set_title("KikiOS Depth Capsule")
        win.set_decorated(False)
        win.set_resizable(False)
        win.add_css_class("kikishell-pod")

        btn = Gtk.Button()
        btn.add_css_class("depth-btn")
        btn.set_tooltip_text("Toggle Abyssal Control Drawer")
        self.depth_label = Gtk.Label(label="CPU --%  |  RAM --%  |  --:--")
        btn.set_child(self.depth_label)
        btn.connect("clicked", lambda _b: self._toggle_drawer())
        win.set_child(btn)

        self.depth_win = win
        win.present()

    def _toggle_drawer(self) -> None:
        if self.drawer_win and self.drawer_win.get_visible():
            self.drawer_win.close()
            self.drawer_win = None
            return
        win = Gtk.Window(title="KikiOS Control Drawer")
        win.set_decorated(False)
        win.set_resizable(False)
        win.add_css_class("kikishell-hub")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(12)
        box.set_margin_end(12)
        win.set_child(box)

        kicker = Gtk.Label(label="ABYSSAL CONTROL DECK")
        kicker.add_css_class("kicker")
        kicker.set_xalign(0)
        box.append(kicker)

        actions = [
            ("Command Hub", lambda: _spawn(["kikishell-hub"])),
            ("Window Overview", lambda: _spawn(["kikishell-overview"])),
            ("SharkPlay Gaming", lambda: _spawn(["kiki-game-assistant"])),
            ("Toggle KikiMonitor HUD", toggle_conky),
            ("Terminal", lambda: _spawn(["xfce4-terminal"])),
            ("Files (Thunar)", lambda: _spawn(["thunar"])),
            ("Browser (Brave)", lambda: _spawn(["x-www-browser"])),
            ("About KikiOS", lambda: _spawn(["kikios-about-system"])),
        ]
        for label, cb in actions:
            b = Gtk.Button(label=label)
            b.add_css_class("hub-chip")
            b.connect("clicked", lambda _btn, fn=cb: (fn(), win.close()))
            box.append(b)

        power_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for label, cmd in (
            ("Logout", ["xfce4-session-logout", "--logout"]),
            ("Reboot", ["systemctl", "reboot"]),
            ("Power", ["systemctl", "poweroff"]),
        ):
            pb = Gtk.Button(label=label)
            pb.add_css_class("hub-danger")
            pb.connect("clicked", lambda _btn, c=cmd: (win.close(), _spawn(c)))
            power_row.append(pb)
        box.append(power_row)

        self.drawer_win = win
        win.present()
        GLib.timeout_add(120, self._position_drawer)

    def _position_drawer(self) -> bool:
        if self.drawer_win and self.drawer_win.get_visible():
            width = get_screen_width()
            pin_window_x11("KikiOS Control Drawer", max(16, width - 252), 58)
        return False

    def _on_switch_ws(self, idx: int) -> None:
        switch_workspace(idx)
        self._refresh_stats()

    def _reposition_pods(self) -> bool:
        width = get_screen_width()
        pin_window_x11("KikiOS Fin Pod", 16, 14)
        pin_window_x11("KikiOS Depth Capsule", max(260, width - 285), 14)
        return False

    def _refresh_stats(self) -> bool:
        idle, total = _read_cpu_times()
        prev_idle, prev_total = self._last_cpu
        self._last_cpu = (idle, total)
        delta_total = total - prev_total
        delta_idle = idle - prev_idle
        cpu_pct = 0 if delta_total <= 0 else max(0, min(100, round((1 - delta_idle / delta_total) * 100)))
        mem_pct = read_memory_pct()
        clock = time.strftime("%H:%M")
        if self.depth_label:
            self.depth_label.set_text(f"CPU {cpu_pct:2d}%  |  RAM {mem_pct:2d}%  |  {clock}")

        active_ws = current_workspace()
        for idx, btn in enumerate(self.ws_buttons):
            if idx == active_ws:
                btn.add_css_class("active")
                btn.set_label(f"◈ {idx + 1}")
            else:
                btn.remove_css_class("active")
                btn.set_label(f"◇ {idx + 1}")
        return True


class AbyssalHubApp(Gtk.Application):
    """Centered Command Hub combining apps, SharkPlay library, and controls."""

    def __init__(self) -> None:
        super().__init__(application_id="id.kikios.KikiShellHub")
        self.win = None
        self.apps: list[dict[str, str]] = []
        self.visible_apps: list[dict[str, str]] = []
        self.listbox = None
        self.search = None

    def do_activate(self) -> None:
        install_css()
        self.apps = discover_desktop_apps()

        win = Gtk.ApplicationWindow(application=self)
        win.set_title("KikiOS Abyssal Hub")
        win.set_decorated(False)
        win.set_default_size(680, 520)
        win.add_css_class("kikishell-hub")

        key_ctl = Gtk.EventControllerKey()
        key_ctl.connect("key-pressed", self._on_key_pressed)
        win.add_controller(key_ctl)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        root.set_margin_top(18)
        root.set_margin_bottom(18)
        root.set_margin_start(18)
        root.set_margin_end(18)
        win.set_child(root)

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        kicker = Gtk.Label(label="◆ KIKIOS // ABYSSAL COMMAND HUB")
        kicker.add_css_class("kicker")
        kicker.set_xalign(0)
        kicker.set_hexpand(True)
        top.append(kicker)

        close_btn = Gtk.Button(label="ESC ×")
        close_btn.add_css_class("radar-ws")
        close_btn.connect("clicked", lambda _b: self.quit())
        top.append(close_btn)
        root.append(top)

        self.search = Gtk.Entry()
        self.search.add_css_class("hub-search")
        self.search.set_placeholder_text("Search apps, tools, or SharkPlay games...")
        self.search.connect("changed", lambda _e: self._populate())
        self.search.connect("activate", lambda _e: self._launch_first())
        root.append(self.search)

        games = load_sharkplay_games()
        if games:
            g_kicker = Gtk.Label(label="SHARKPLAY LIBRARY")
            g_kicker.add_css_class("kicker")
            g_kicker.set_xalign(0)
            root.append(g_kicker)
            g_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            for game in games[:4]:
                gb = Gtk.Button(label=f"▶ {Path(game['path']).stem}")
                gb.add_css_class("hub-chip")
                gb.connect("clicked", lambda _b: (_spawn(["kiki-game-assistant"]), self.quit()))
                g_row.append(gb)
            root.append(g_row)

        quick = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for label, cb in (
            ("Overview", lambda: _spawn(["kikishell-overview"])),
            ("SharkPlay", lambda: _spawn(["kiki-game-assistant"])),
            ("Terminal", lambda: _spawn(["xfce4-terminal"])),
            ("HUD On/Off", toggle_conky),
            ("About", lambda: _spawn(["kikios-about-system"])),
        ):
            qb = Gtk.Button(label=label)
            qb.add_css_class("hub-chip")
            qb.connect("clicked", lambda _b, fn=cb: (fn(), self.quit()))
            quick.append(qb)
        root.append(quick)

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        self.listbox = Gtk.ListBox()
        self.listbox.add_css_class("hub-list")
        self.listbox.connect("row-activated", self._on_row_activated)
        scroll.set_child(self.listbox)
        root.append(scroll)

        self._populate()
        self.win = win
        win.present()
        self.search.grab_focus()

    def _on_key_pressed(self, _ctl, keyval: int, _keycode: int, _state) -> bool:
        if keyval == Gdk.KEY_Escape:
            self.quit()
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
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            title = Gtk.Label(label=app["name"])
            title.set_xalign(0)
            box.append(title)
            if app["comment"]:
                sub = Gtk.Label(label=app["comment"])
                sub.set_xalign(0)
                sub.add_css_class("dim-label")
                box.append(sub)
            row = Gtk.ListBoxRow()
            row.set_child(box)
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


class AbyssalOverviewApp(Gtk.Application):
    """Simple cross-workspace window jump list."""

    def __init__(self) -> None:
        super().__init__(application_id="id.kikios.KikiShellOverview")

    def do_activate(self) -> None:
        install_css()
        windows = list_open_windows()
        win = Gtk.ApplicationWindow(application=self)
        win.set_title("KikiOS Sonar Overview")
        win.set_decorated(False)
        win.set_default_size(520, 380)
        win.add_css_class("kikishell-hub")

        key_ctl = Gtk.EventControllerKey()
        key_ctl.connect("key-pressed", lambda _c, kv, _kc, _st: (self.quit(), True)[1] if kv == Gdk.KEY_Escape else False)
        win.add_controller(key_ctl)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)
        win.set_child(box)

        kicker = Gtk.Label(label=f"◆ SONAR OVERVIEW  •  {len(windows)} OPEN WINDOW(S)")
        kicker.add_css_class("kicker")
        kicker.set_xalign(0)
        box.append(kicker)

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        lb = Gtk.ListBox()
        lb.add_css_class("hub-list")
        scroll.set_child(lb)
        box.append(scroll)

        for win_id, ws, title in windows:
            lbl = Gtk.Label(label=f"[Sector {int(ws) + 1}]  {title}")
            lbl.set_xalign(0)
            lbl.set_wrap(True)
            row = Gtk.ListBoxRow()
            row.set_child(lbl)
            lb.append(row)

        def on_activate(_lb, row: Gtk.ListBoxRow) -> None:
            idx = row.get_index()
            if 0 <= idx < len(windows):
                _run_quiet(["wmctrl", "-i", "-a", windows[idx][0]])
                self.quit()

        lb.connect("row-activated", on_activate)
        if not windows:
            empty = Gtk.Label(label="No active windows yet. Press ◆ KIKI or Alt+Space to open Command Hub.")
            empty.set_wrap(True)
            empty.add_css_class("dim-label")
            box.append(empty)

        close_btn = Gtk.Button(label="Close (ESC)")
        close_btn.add_css_class("radar-ws")
        close_btn.connect("clicked", lambda _b: self.quit())
        box.append(close_btn)
        win.present()


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "--hub"
    if mode == "--hud":
        return AbyssalHudApp().run([])
    if mode == "--overview":
        return AbyssalOverviewApp().run([])
    return AbyssalHubApp().run([])


if __name__ == "__main__":
    raise SystemExit(main())
