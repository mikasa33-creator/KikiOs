#!/usr/bin/env python3
"""KikiOS Control Center: a small, on-demand GTK4 settings hub."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gtk

APP_ID = "id.kikios.ControlCenter"

CSS = """
window.kiki-window { background: #0b1020; color: #edf4ff; font-family: "Inter", "Noto Sans", sans-serif; }
.sidebar { background: #101a30; border-right: 1px solid rgba(120,190,220,.15); padding: 18px 12px; }
.brand-title { color: #f4f9ff; font-size: 18px; font-weight: 800; }
.brand-subtitle { color: #8ba5c3; font-size: 10px; letter-spacing: 1px; }
.nav-button { color: #c5d4e9; background: transparent; border: 1px solid transparent; border-radius: 10px; padding: 9px 12px; min-height: 34px; text-align: left; }
.nav-button:hover { background: rgba(77,190,220,.10); }
.nav-button.active { color: #f4fbff; background: rgba(44,190,220,.16); border-color: rgba(65,210,232,.28); }
.page-title { color: #f4f9ff; font-size: 25px; font-weight: 800; }
.page-subtitle { color: #8ca5c1; font-size: 12px; }
.section-title { color: #dff8ff; font-size: 14px; font-weight: 700; }
.card { background: #121d34; border: 1px solid rgba(125,170,210,.16); border-radius: 14px; padding: 15px; }
.card-title { color: #eef6ff; font-size: 13px; font-weight: 700; }
.muted { color: #8ca2bd; font-size: 11px; }
.metric-value { color: #5ee7f5; font-size: 16px; font-weight: 800; }
button.action-button { background: rgba(42,190,218,.15); color: #a9f3ff; border: 1px solid rgba(62,212,231,.28); border-radius: 9px; padding: 7px 12px; font-weight: 700; }
button.action-button:hover { background: rgba(42,190,218,.28); }
button.secondary-button { background: #1a2944; color: #dce9f8; border: 1px solid rgba(125,170,210,.18); border-radius: 9px; padding: 7px 12px; }
button.secondary-button:hover { background: #243957; }
.status-line { color: #86a1bf; background: #0e1729; border-top: 1px solid rgba(125,170,210,.12); padding: 8px 16px; font-size: 10px; }
scale trough { background: #263854; border-radius: 8px; min-height: 7px; }
scale highlight { background: #42d7e8; border-radius: 8px; }
scale slider { background: #e7fbff; border: 2px solid #42d7e8; min-width: 16px; min-height: 16px; }
"""

PAGES = [
    ("home", "Overview", "A quick view of your KikiOS desktop."),
    ("appearance", "Appearance", "Desktop layout and visual consistency."),
    ("display", "Display", "Screen and brightness controls."),
    ("audio", "Audio", "Sound devices and volume controls."),
    ("network", "Network", "Network connections and status."),
    ("devices", "Devices", "Frequently used desktop tools."),
    ("system", "System", "Hardware and session information."),
]


def quiet_output(argv: list[str], timeout: float = 2.0) -> str:
    try:
        result = subprocess.run(argv, check=False, capture_output=True, text=True, timeout=timeout)
        return result.stdout.strip() if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def pretty_os() -> str:
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return "KikiOS"


def cpu_name() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    except (OSError, IndexError):
        pass
    return platform.processor() or "Unknown CPU"


def memory_summary() -> str:
    values: dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            key, _, rest = line.partition(":")
            if key in {"MemTotal", "MemAvailable"}:
                values[key] = int(rest.strip().split()[0])
    except (OSError, ValueError, IndexError):
        return "Unavailable"
    if "MemTotal" not in values:
        return "Unavailable"
    total = values["MemTotal"] / 1024
    available = values.get("MemAvailable", 0) / 1024
    return f"{total:.0f} MiB total · {available:.0f} MiB available"


def brightness_percent() -> int | None:
    output = quiet_output(["brightnessctl", "-m"])
    if not output:
        return None
    fields = output.splitlines()[0].split(",")
    if len(fields) < 5:
        return None
    try:
        return max(0, min(100, int(fields[4].rstrip("%"))))
    except ValueError:
        return None


class ControlCenter(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(application_id=APP_ID)
        self.window: Gtk.ApplicationWindow | None = None
        self.stack: Gtk.Stack | None = None
        self.page_title: Gtk.Label | None = None
        self.page_subtitle: Gtk.Label | None = None
        self.status: Gtk.Label | None = None
        self.nav_buttons: dict[str, Gtk.Button] = {}

    def do_activate(self) -> None:
        if self.window is not None:
            self.window.present()
            return

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        window = Gtk.ApplicationWindow(application=self)
        window.set_title("KikiOS Control Center")
        window.set_default_size(920, 640)
        window.set_size_request(720, 500)
        window.add_css_class("kiki-window")

        root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        window.set_child(root)

        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        sidebar.set_size_request(190, -1)
        sidebar.add_css_class("sidebar")
        root.append(sidebar)

        brand = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        brand.set_margin_bottom(22)
        brand_name = Gtk.Label(label="KikiOS")
        brand_name.set_xalign(0)
        brand_name.add_css_class("brand-title")
        brand_note = Gtk.Label(label="TIGER SHARK CYAN")
        brand_note.set_xalign(0)
        brand_note.add_css_class("brand-subtitle")
        brand.append(brand_name)
        brand.append(brand_note)
        sidebar.append(brand)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_hexpand(True)
        root.append(content)

        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        header.set_margin_top(24)
        header.set_margin_bottom(18)
        header.set_margin_start(26)
        header.set_margin_end(26)
        self.page_title = Gtk.Label(label="Overview")
        self.page_title.set_xalign(0)
        self.page_title.add_css_class("page-title")
        self.page_subtitle = Gtk.Label(label=PAGES[0][2])
        self.page_subtitle.set_xalign(0)
        self.page_subtitle.add_css_class("page-subtitle")
        header.append(self.page_title)
        header.append(self.page_subtitle)
        content.append(header)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        scroll.set_hexpand(True)
        content.append(scroll)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(120)
        self.stack.set_margin_start(26)
        self.stack.set_margin_end(26)
        self.stack.set_margin_bottom(24)
        scroll.set_child(self.stack)

        for key, title, _subtitle in PAGES:
            button = Gtk.Button(label=title)
            button.add_css_class("nav-button")
            button.set_halign(Gtk.Align.FILL)
            button.connect("clicked", self._select_page, key)
            sidebar.append(button)
            self.nav_buttons[key] = button
            self.stack.add_named(self._build_page(key), key)

        spacer = Gtk.Box()
        spacer.set_vexpand(True)
        sidebar.append(spacer)

        power = Gtk.Button(label="Power menu")
        power.add_css_class("secondary-button")
        power.connect("clicked", lambda _button: self._launch(["wlogout", "-b", "5", "-c", "16", "-r", "16"]))
        sidebar.append(power)

        self.status = Gtk.Label(label="Wayland · Labwc · XWayland tersedia untuk aplikasi lama")
        self.status.set_xalign(0)
        self.status.add_css_class("status-line")
        content.append(self.status)

        self.window = window
        self._select_page(None, "home")
        window.present()

    def _select_page(self, _button: Gtk.Button | None, key: str) -> None:
        if self.stack is None:
            return
        self.stack.set_visible_child_name(key)
        page = next((item for item in PAGES if item[0] == key), PAGES[0])
        if self.page_title is not None:
            self.page_title.set_text(page[1])
        if self.page_subtitle is not None:
            self.page_subtitle.set_text(page[2])
        for name, button in self.nav_buttons.items():
            button.add_css_class("active") if name == key else button.remove_css_class("active")

    def _set_status(self, message: str) -> None:
        if self.status is not None:
            self.status.set_text(message)

    def _launch(self, argv: list[str]) -> None:
        if not argv:
            return
        executable = argv[0]
        available = (
            os.path.isfile(executable) and os.access(executable, os.X_OK)
            if os.path.isabs(executable) else shutil.which(executable) is not None
        )
        if not available:
            self._set_status(f"Tool tidak ditemukan: {executable}")
            return
        try:
            subprocess.Popen(
                argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True,
            )
            self._set_status(f"Dibuka: {executable}")
        except OSError as exc:
            self._set_status(f"Gagal membuka {executable}: {exc}")

    def _page(self) -> Gtk.Box:
        return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=13)

    def _card(
        self, parent: Gtk.Box, title: str, description: str,
        action_label: str | None = None, command: list[str] | None = None,
    ) -> None:
        card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        card.add_css_class("card")
        card.set_hexpand(True)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        body.set_hexpand(True)
        heading = Gtk.Label(label=title)
        heading.set_xalign(0)
        heading.add_css_class("card-title")
        detail = Gtk.Label(label=description)
        detail.set_xalign(0)
        detail.set_wrap(True)
        detail.set_max_width_chars(72)
        detail.add_css_class("muted")
        body.append(heading)
        body.append(detail)
        card.append(body)
        if action_label and command:
            button = Gtk.Button(label=action_label)
            button.add_css_class("action-button")
            button.set_valign(Gtk.Align.CENTER)
            button.connect("clicked", lambda _b, argv=command: self._launch(argv))
            card.append(button)
        parent.append(card)

    def _metric(self, parent: Gtk.Box, title: str, value: str) -> None:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card.add_css_class("card")
        heading = Gtk.Label(label=title)
        heading.set_xalign(0)
        heading.add_css_class("muted")
        value_label = Gtk.Label(label=value)
        value_label.set_xalign(0)
        value_label.set_wrap(True)
        value_label.add_css_class("metric-value")
        card.append(heading)
        card.append(value_label)
        parent.append(card)

    def _build_page(self, key: str) -> Gtk.Widget:
        page = self._page()
        if key == "home":
            intro = Gtk.Label(label="Welcome to your desktop.")
            intro.set_xalign(0)
            intro.add_css_class("section-title")
            page.append(intro)
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            self._metric(row, "DESKTOP SESSION", "Labwc · Wayland")
            self._metric(row, "DESKTOP LAYOUT", "Dock / Panel")
            self._metric(row, "LEGACY APP SUPPORT", "XWayland")
            page.append(row)
            self._card(page, "Personalize the desktop", "Switch between a floating dock layout and a compact panel layout.", "Choose layout", ["/usr/local/bin/kikios-layout-switch", "toggle"])
            self._card(page, "Sound settings", "Configure audio devices, output, input and profiles.", "Audio settings", ["pavucontrol"])
            self._card(page, "Gaming", "Open SharkPlay to manage and launch compatible games.", "Open SharkPlay", ["kiki-game-assistant"])
            self._card(page, "System information", "See the detected processor, memory, operating system and storage.", "View system", ["/usr/local/bin/kikios-about-system"])
        elif key == "appearance":
            self._card(page, "Dock layout", "Slim top bar, floating bottom dock and application task buttons.", "Use Dock", ["/usr/local/bin/kikios-layout-switch", "dock"])
            self._card(page, "Panel layout", "A single compact bottom panel with task switching.", "Use Panel", ["/usr/local/bin/kikios-layout-switch", "panel"])
            self._card(page, "Qt application theme", "Adjust the appearance of Qt 6 applications using qt6ct.", "Open Qt theme", ["qt6ct"])
            self._card(page, "GTK appearance", "GTK applications use the KikiOS Arc-Dark theme and shared icon set.", "About KikiOS", ["/usr/local/bin/kikios-about-system"])
        elif key == "display":
            self._card(page, "Screen brightness", "Adjust the hardware backlight when the device exposes a brightness control.")
            value = brightness_percent()
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            row.add_css_class("card")
            slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
            slider.set_hexpand(True)
            slider.set_draw_value(True)
            if value is None:
                slider.set_sensitive(False)
                slider.set_value(50)
            else:
                slider.set_value(value)
                slider.connect("value-changed", self._change_brightness)
            row.append(slider)
            page.append(row)
            self._card(page, "Display server", "KikiOS runs a native Wayland session on Labwc. Legacy X11 applications run through XWayland.", "About session", ["/usr/local/bin/kikios-about-system"])
        elif key == "audio":
            self._card(page, "Audio devices", "Choose output and input devices, adjust volume and configure audio profiles.", "Open audio", ["pavucontrol"])
            self._card(page, "Quick mute", "Toggle the default output mute state.", "Toggle mute", ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"])
        elif key == "network":
            state = quiet_output(["nmcli", "-t", "-f", "STATE", "general"]) or "status unavailable"
            self._card(page, "Network connections", "Manage Wi-Fi, wired connections, VPN profiles and saved networks.", "Open network", ["nm-connection-editor"])
            self._card(page, "Connection status", f"NetworkManager: {state}", "Open network", ["nm-connection-editor"])
        elif key == "devices":
            self._card(page, "File manager", "Browse files, removable drives and shared locations.", "Open files", ["thunar"])
            self._card(page, "Terminal", "Run command-line tools in the lightweight Foot terminal.", "Open terminal", ["foot"])
            self._card(page, "SharkPlay", "Launch the KikiOS game compatibility assistant.", "Open SharkPlay", ["kiki-game-assistant"])
            self._card(page, "Power options", "Log out, restart, suspend or shut down the live desktop.", "Power menu", ["wlogout", "-b", "5", "-c", "16", "-r", "16"])
        elif key == "system":
            self._metric(page, "OPERATING SYSTEM", pretty_os())
            self._metric(page, "PROCESSOR", cpu_name())
            self._metric(page, "MEMORY", memory_summary())
            self._metric(page, "KERNEL", platform.release())
            self._metric(page, "ARCHITECTURE", platform.machine())
            session = os.environ.get("XDG_SESSION_TYPE", "unknown").upper()
            desktop = os.environ.get("XDG_CURRENT_DESKTOP", "Labwc")
            self._metric(page, "SESSION", f"{session} · {desktop}")
            self._card(page, "About KikiOS", "Open the detailed KikiOS hardware and system summary.", "Open About", ["/usr/local/bin/kikios-about-system"])
        return page

    def _change_brightness(self, slider: Gtk.Scale) -> None:
        value = max(0, min(100, int(slider.get_value())))
        try:
            subprocess.Popen(
                ["brightnessctl", "set", f"{value}%"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True,
            )
            self._set_status(f"Brightness: {value}%")
        except OSError:
            self._set_status("Tidak dapat mengubah brightness.")


def main() -> int:
    return ControlCenter().run(None)


if __name__ == "__main__":
    raise SystemExit(main())
