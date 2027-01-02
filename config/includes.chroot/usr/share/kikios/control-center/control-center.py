#!/usr/bin/env python3
"""KikiOS Control Center: clean, unified GTK4 settings hub for daily use."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

APP_ID = "id.kikios.ControlCenter"
LOGO_PATH = Path("/usr/share/pixmaps/kikios-logo.png")
CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
STATE_DIR = CONFIG_HOME / "kikios"
LAYOUT_FILE = STATE_DIR / "layout"
WALLPAPER_FILE = STATE_DIR / "wallpaper"
BG_DIR = Path("/usr/share/backgrounds/kikios")

CSS = """
window.kiki-window { background: #0b1020; color: #edf4ff; font-family: "Inter", "Noto Sans", sans-serif; }
.sidebar { background: #101a30; border-right: 1px solid rgba(120,190,220,.15); padding: 18px 12px; }
.brand-title { color: #f4f9ff; font-size: 17px; font-weight: 800; }
.brand-subtitle { color: #8ba5c3; font-size: 10px; letter-spacing: 0.8px; }
.nav-button { color: #c5d4e9; background: transparent; border: 1px solid transparent; border-radius: 10px; padding: 9px 12px; min-height: 34px; }
.nav-button:hover { background: rgba(77,190,220,.10); }
.nav-button.active { color: #f4fbff; background: rgba(44,190,220,.16); border-color: rgba(65,210,232,.28); }
.page-title { color: #f4f9ff; font-size: 24px; font-weight: 800; }
.page-subtitle { color: #8ca5c1; font-size: 12px; }
.section-title { color: #dff8ff; font-size: 14px; font-weight: 700; }
.card { background: #121d34; border: 1px solid rgba(125,170,210,.16); border-radius: 14px; padding: 14px; }
.card-title { color: #eef6ff; font-size: 13px; font-weight: 700; }
.muted { color: #8ca2bd; font-size: 11px; }
.metric-value { color: #5ee7f5; font-size: 15px; font-weight: 800; }
button.action-button { background: rgba(42,190,218,.15); color: #a9f3ff; border: 1px solid rgba(62,212,231,.28); border-radius: 9px; padding: 7px 12px; font-weight: 700; }
button.action-button:hover { background: rgba(42,190,218,.28); }
button.action-button.active { background: rgba(56,189,248,.28); border-color: #38bdf8; color: #ffffff; }
button.secondary-button { background: #1a2944; color: #dce9f8; border: 1px solid rgba(125,170,210,.18); border-radius: 9px; padding: 7px 12px; }
button.secondary-button:hover { background: #243957; }
.status-line { color: #86a1bf; background: #0e1729; border-top: 1px solid rgba(125,170,210,.12); padding: 8px 16px; font-size: 11px; }
scale trough { background: #263854; border-radius: 8px; min-height: 7px; }
scale highlight { background: #42d7e8; border-radius: 8px; }
scale slider { background: #e7fbff; border: 2px solid #42d7e8; min-width: 16px; min-height: 16px; }
"""

PAGES = [
    ("home", "Ringkasan", "Akses cepat ke pengaturan utama desktop KikiOS."),
    ("appearance", "Tampilan", "Layout desktop, wallpaper, dan tema aplikasi."),
    ("display", "Layar", "Kecerahan layar dan sesi grafis."),
    ("audio", "Audio", "Perangkat suara, volume, dan mute."),
    ("network", "Jaringan", "Status dan pengaturan Wi-Fi / LAN."),
    ("devices", "Alat & Sistem", "Aplikasi utilitas harian dan menu daya."),
    ("system", "Tentang", "Informasi perangkat keras dan sistem."),
]


def read_text(path: Path, default: str) -> str:
    try:
        value = path.read_text(encoding="utf-8").strip()
        return value or default
    except OSError:
        return default


def quiet_output(argv: list[str], timeout: float = 2.0) -> str:
    if not argv or not shutil.which(argv[0]):
        return ""
    try:
        result = subprocess.run(argv, check=False, capture_output=True, text=True, timeout=timeout)
        return result.stdout.strip() if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def scaled_logo(path: Path, size: int) -> Gtk.Image | None:
    if not path.is_file():
        return None
    try:
        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), size, size, True)
        image = Gtk.Image.new_from_paintable(Gdk.Texture.new_for_pixbuf(pixbuf))
        image.set_pixel_size(size)
        return image
    except Exception:
        return None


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
    return platform.processor() or "CPU tidak diketahui"


def memory_summary() -> str:
    values: dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            key, _, rest = line.partition(":")
            if key in {"MemTotal", "MemAvailable"}:
                values[key] = int(rest.strip().split()[0])
    except (OSError, ValueError, IndexError):
        return "Tidak tersedia"
    if "MemTotal" not in values:
        return "Tidak tersedia"
    total = values["MemTotal"] / 1024
    available = values.get("MemAvailable", 0) / 1024
    return f"{total:.0f} MiB total · {available:.0f} MiB tersedia"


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
        self.layout_buttons: dict[str, Gtk.Button] = {}
        self.wallpaper_buttons: dict[str, Gtk.Button] = {}
        self.perf_buttons: list[Gtk.Button] = []
        self._brightness_timer: int | None = None
        self._pending_brightness: int | None = None
        self._nightlight_timer: int | None = None
        self._pending_nightlight: int | None = None

    def do_activate(self) -> None:
        if self.window is not None:
            self.window.present()
            return

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

        window = Gtk.ApplicationWindow(application=self)
        window.set_title("KikiOS Control Center")
        window.set_default_size(900, 620)
        window.set_size_request(700, 480)
        window.add_css_class("kiki-window")

        root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        window.set_child(root)

        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        sidebar.set_size_request(196, -1)
        sidebar.add_css_class("sidebar")
        root.append(sidebar)

        brand = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        brand.set_margin_bottom(20)
        brand.set_margin_start(4)
        logo = scaled_logo(LOGO_PATH, 34)
        if logo is not None:
            brand.append(logo)
        brand_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        brand_name = Gtk.Label(label="KikiOS")
        brand_name.set_xalign(0)
        brand_name.add_css_class("brand-title")
        brand_note = Gtk.Label(label="CONTROL CENTER")
        brand_note.set_xalign(0)
        brand_note.add_css_class("brand-subtitle")
        brand_text.append(brand_name)
        brand_text.append(brand_note)
        brand.append(brand_text)
        sidebar.append(brand)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_hexpand(True)
        root.append(content)

        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        header.set_margin_top(22)
        header.set_margin_bottom(16)
        header.set_margin_start(24)
        header.set_margin_end(24)
        self.page_title = Gtk.Label(label=PAGES[0][1])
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
        self.stack.set_margin_start(24)
        self.stack.set_margin_end(24)
        self.stack.set_margin_bottom(22)
        scroll.set_child(self.stack)

        for key, title, _subtitle in PAGES:
            button = Gtk.Button()
            lbl = Gtk.Label(label=title)
            lbl.set_xalign(0)
            button.set_child(lbl)
            button.add_css_class("nav-button")
            button.set_halign(Gtk.Align.FILL)
            button.connect("clicked", self._select_page, key)
            sidebar.append(button)
            self.nav_buttons[key] = button
            self.stack.add_named(self._build_page(key), key)

        spacer = Gtk.Box()
        spacer.set_vexpand(True)
        sidebar.append(spacer)

        power = Gtk.Button(label="Menu Power")
        power.add_css_class("secondary-button")
        power.connect(
            "clicked",
            lambda _button: self._launch(["wlogout", "-b", "5", "-c", "16", "-r", "16"]),
        )
        sidebar.append(power)

        self.status = Gtk.Label(label="Siap digunakan · Wayland (Labwc)")
        self.status.set_xalign(0)
        self.status.add_css_class("status-line")
        content.append(self.status)

        self.window = window
        self._refresh_appearance_states()
        self._refresh_perf_buttons()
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

    def _refresh_appearance_states(self) -> None:
        layout = read_text(LAYOUT_FILE, "dock")
        for key, btn in self.layout_buttons.items():
            btn.add_css_class("active") if key == layout else btn.remove_css_class("active")
        wp_name = Path(read_text(WALLPAPER_FILE, str(BG_DIR / "kikios-default.png"))).name
        for key, btn in self.wallpaper_buttons.items():
            btn.add_css_class("active") if f"kikios-{key}.png" == wp_name else btn.remove_css_class("active")

    def _set_layout(self, mode: str) -> None:
        self._launch(["/usr/local/bin/kikios-layout-switch", mode])
        try:
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            LAYOUT_FILE.write_text(f"{mode}\n", encoding="utf-8")
        except OSError:
            pass
        self._refresh_appearance_states()
        self._set_status(f"Layout diubah ke Mode {mode.title()}.")

    def _set_wallpaper(self, preset: str) -> None:
        target = BG_DIR / f"kikios-{preset}.png"
        self._launch(["/usr/local/bin/kikios-wallpaper", "set", preset])
        try:
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            WALLPAPER_FILE.write_text(f"{target}\n", encoding="utf-8")
        except OSError:
            pass
        self._refresh_appearance_states()
        self._set_status(f"Wallpaper diubah ke {preset.title()}.")

    def _perf_mode_on(self) -> bool:
        return quiet_output(["/usr/local/bin/kikios-performance-mode", "status"]) == "on"

    def _refresh_perf_buttons(self, force_state: bool | None = None) -> None:
        active = self._perf_mode_on() if force_state is None else force_state
        for btn in self.perf_buttons:
            btn.set_label("Aktif · Performance" if active else "Aktifkan")
            if active:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")

    def _toggle_perf_mode(self, _button: Gtk.Button) -> None:
        helper = Path("/usr/local/bin/kikios-performance-mode")
        if not helper.is_file():
            self._set_status("Helper kikios-performance-mode tidak ditemukan.")
            return
        self._set_status("Mengubah Game / Performance Mode...")

        def worker() -> None:
            try:
                res = subprocess.run(
                    [str(helper), "toggle"],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=6.0,
                )
                msg = (res.stdout or "").strip().splitlines()[0] if (res.stdout or "").strip() else "Game/Performance Mode diperbarui."
            except (OSError, subprocess.TimeoutExpired) as exc:
                msg = f"Gagal mengubah Performance Mode: {exc}"
            active = self._perf_mode_on()

            def finish() -> bool:
                self._refresh_perf_buttons(active)
                self._set_status(msg)
                return False

            GLib.idle_add(finish)

        threading.Thread(target=worker, daemon=True).start()

    def _build_perf_mode_card(self, parent: Gtk.Box) -> None:
        card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        card.add_css_class("card")
        card.set_hexpand(True)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        body.set_hexpand(True)
        heading = Gtk.Label(label="Game / Performance Mode (Super+Shift+G)")
        heading.set_xalign(0)
        heading.add_css_class("card-title")
        detail = Gtk.Label(
            label="Ubah power profile ke performance, matikan transparansi & bayangan sementara, dan hentikan proses latar non-esensial."
        )
        detail.set_xalign(0)
        detail.set_wrap(True)
        detail.set_max_width_chars(70)
        detail.add_css_class("muted")
        body.append(heading)
        body.append(detail)
        card.append(body)
        toggle_btn = Gtk.Button(label="Aktifkan")
        toggle_btn.add_css_class("action-button")
        toggle_btn.set_valign(Gtk.Align.CENTER)
        toggle_btn.connect("clicked", self._toggle_perf_mode)
        self.perf_buttons.append(toggle_btn)
        card.append(toggle_btn)
        parent.append(card)

    def _launch(self, argv: list[str]) -> None:
        if not argv:
            return
        executable = argv[0]
        available = (
            os.path.isfile(executable) and os.access(executable, os.X_OK)
            if os.path.isabs(executable)
            else shutil.which(executable) is not None
        )
        if not available:
            self._set_status(f"Tool tidak ditemukan: {executable}")
            return
        try:
            subprocess.Popen(
                argv,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            self._set_status(f"Membuka: {Path(executable).name}")
        except OSError as exc:
            self._set_status(f"Gagal membuka {executable}: {exc}")

    def _page(self) -> Gtk.Box:
        return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)

    def _card(
        self,
        parent: Gtk.Box,
        title: str,
        description: str,
        action_label: str | None = None,
        command: list[str] | None = None,
    ) -> None:
        card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        card.add_css_class("card")
        card.set_hexpand(True)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        body.set_hexpand(True)
        heading = Gtk.Label(label=title)
        heading.set_xalign(0)
        heading.add_css_class("card-title")
        detail = Gtk.Label(label=description)
        detail.set_xalign(0)
        detail.set_wrap(True)
        detail.set_max_width_chars(70)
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
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        card.add_css_class("card")
        card.set_hexpand(True)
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
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            row.set_homogeneous(True)
            self._metric(row, "SESI DESKTOP", "Labwc · Wayland")
            self._metric(row, "LAYOUT", read_text(LAYOUT_FILE, "dock").title())
            self._metric(row, "APLIKASI LAMA", "XWayland")
            page.append(row)
            self._build_perf_mode_card(page)
            self._card(
                page,
                "Personalisasi desktop",
                "Ganti antara Mode Dock dan Mode Panel, atau pilih wallpaper KikiOS.",
                "Ganti layout",
                ["/usr/local/bin/kikios-layout-switch", "toggle"],
            )
            self._card(
                page,
                "Pengaturan audio",
                "Atur perangkat output, input, volume, dan profil suara.",
                "Buka audio",
                ["pavucontrol"],
            )
            self._card(
                page,
                "SharkPlay Gaming",
                "Kelola dan jalankan koleksi game lewat SharkPlay.",
                "Buka SharkPlay",
                ["kiki-game-assistant"],
            )
            self._card(
                page,
                "Informasi sistem",
                "Lihat detail OS, prosesor, RAM, grafis, dan penyimpanan.",
                "Tentang KikiOS",
                ["/usr/local/bin/kikios-about-system"],
            )
        elif key == "appearance":
            layout_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            layout_card.add_css_class("card")
            l_title = Gtk.Label(label="Layout Desktop (Super+L)")
            l_title.set_xalign(0)
            l_title.add_css_class("card-title")
            layout_card.append(l_title)
            l_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            l_row.set_homogeneous(True)
            for mode, label in (
                ("dock", "Mode Dock (Top bar + Dock bawah)"),
                ("panel", "Mode Panel (Panel bawah tunggal)"),
            ):
                btn = Gtk.Button(label=label)
                btn.add_css_class("action-button")
                btn.connect("clicked", lambda _b, m=mode: self._set_layout(m))
                self.layout_buttons[mode] = btn
                l_row.append(btn)
            layout_card.append(l_row)
            page.append(layout_card)

            wp_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            wp_card.add_css_class("card")
            w_title = Gtk.Label(label="Wallpaper KikiOS")
            w_title.set_xalign(0)
            w_title.add_css_class("card-title")
            wp_card.append(w_title)
            w_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            w_row.set_homogeneous(True)
            for preset, label in (("default", "Default"), ("gaming", "Gaming"), ("minimal", "Minimal")):
                btn = Gtk.Button(label=label)
                btn.add_css_class("action-button")
                btn.connect("clicked", lambda _b, p=preset: self._set_wallpaper(p))
                self.wallpaper_buttons[preset] = btn
                w_row.append(btn)
            wp_card.append(w_row)
            page.append(wp_card)

            self._card(
                page,
                "Tema aplikasi Qt6",
                "Sesuaikan tampilan aplikasi Qt 6 menggunakan qt6ct.",
                "Buka qt6ct",
                ["qt6ct"],
            )
        elif key == "display":
            self._card(
                page,
                "Kecerahan layar",
                "Geser slider untuk mengatur backlight layar (jika perangkat mendukung).",
            )
            value = brightness_percent()
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            row.add_css_class("card")
            slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
            slider.set_hexpand(True)
            slider.set_draw_value(True)
            if value is None:
                slider.set_sensitive(False)
                slider.set_value(50)
                note = Gtk.Label(label="Kontrol backlight tidak terdeteksi di perangkat ini.")
                note.add_css_class("muted")
                row.append(slider)
                row.append(note)
            else:
                slider.set_value(value)
                slider.connect("value-changed", self._change_brightness)
                row.append(slider)
            page.append(row)
            # Night Light (wlsunset)
            nl_raw = quiet_output(["/usr/local/bin/kikios-nightlight", "status"]) or "off 4000"
            nl_parts = nl_raw.split()
            nl_on = nl_parts[0] == "on" if nl_parts else False
            try:
                nl_temp = max(2500, min(6400, int(nl_parts[1]))) if len(nl_parts) > 1 else 4000
            except ValueError:
                nl_temp = 4000

            nl_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            nl_card.add_css_class("card")
            nl_head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            nl_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            nl_text.set_hexpand(True)
            nl_title = Gtk.Label(label="Night Light (Filter Cahaya Biru)")
            nl_title.set_xalign(0)
            nl_title.add_css_class("card-title")
            nl_desc = Gtk.Label(label="Hangatkan warna layar di malam hari memakai wlsunset yang super ringan.")
            nl_desc.set_xalign(0)
            nl_desc.set_wrap(True)
            nl_desc.add_css_class("muted")
            nl_text.append(nl_title)
            nl_text.append(nl_desc)
            nl_head.append(nl_text)

            nl_toggle = Gtk.Button(label="Aktif" if nl_on else "Nonaktif")
            nl_toggle.add_css_class("action-button")
            if nl_on:
                nl_toggle.add_css_class("active")
            nl_toggle.set_valign(Gtk.Align.CENTER)
            nl_head.append(nl_toggle)
            nl_card.append(nl_head)

            nl_slider_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            nl_label = Gtk.Label(label=f"{nl_temp}K")
            nl_label.add_css_class("muted")
            nl_slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 2500, 6400, 100)
            nl_slider.set_hexpand(True)
            nl_slider.set_draw_value(False)
            nl_slider.set_value(nl_temp)

            def on_nl_toggle(_btn) -> None:
                if self._nightlight_timer is not None:
                    GLib.source_remove(self._nightlight_timer)
                    self._nightlight_timer = None
                self._pending_nightlight = None
                self._launch(["/usr/local/bin/kikios-nightlight", "toggle"])
                new_state = not nl_toggle.has_css_class("active")
                nl_toggle.set_label("Aktif" if new_state else "Nonaktif")
                if new_state:
                    nl_toggle.add_css_class("active")
                else:
                    nl_toggle.remove_css_class("active")
                self._set_status("Night Light diaktifkan." if new_state else "Night Light dimatikan.")

            def on_nl_slide(scale: Gtk.Scale) -> None:
                temp = max(2500, min(6400, int(scale.get_value())))
                nl_label.set_text(f"{temp}K")
                nl_toggle.set_label("Aktif")
                nl_toggle.add_css_class("active")
                self._pending_nightlight = temp
                if self._nightlight_timer is not None:
                    GLib.source_remove(self._nightlight_timer)
                self._nightlight_timer = GLib.timeout_add(160, self._apply_pending_nightlight)

            nl_toggle.connect("clicked", on_nl_toggle)
            nl_slider.connect("value-changed", on_nl_slide)
            nl_slider_row.append(nl_slider)
            nl_slider_row.append(nl_label)
            nl_card.append(nl_slider_row)
            page.append(nl_card)

            # External Monitor & Refresh Rate (wlr-randr)
            disp_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
            disp_card.add_css_class("card")
            disp_body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            disp_body.set_hexpand(True)
            disp_title = Gtk.Label(label="Monitor Eksternal & Refresh Rate")
            disp_title.set_xalign(0)
            disp_title.add_css_class("card-title")
            disp_detail = Gtk.Label(
                label=quiet_output(["/usr/local/bin/kikios-display-auto", "status"])
                or "Jalankan di sesi Wayland untuk mendeteksi monitor eksternal."
            )
            disp_detail.set_xalign(0)
            disp_detail.set_wrap(True)
            disp_detail.add_css_class("muted")
            disp_body.append(disp_title)
            disp_body.append(disp_detail)
            disp_card.append(disp_body)

            def apply_best_display(_btn) -> None:
                out = quiet_output(["/usr/local/bin/kikios-display-auto", "apply"], timeout=4.0)
                status_text = quiet_output(["/usr/local/bin/kikios-display-auto", "status"])
                if status_text:
                    disp_detail.set_text(status_text)
                self._set_status(out.splitlines()[0] if out else "Monitor sudah dicek via wlr-randr.")

            disp_btn = Gtk.Button(label="Atur Optimal")
            disp_btn.add_css_class("action-button")
            disp_btn.set_valign(Gtk.Align.CENTER)
            disp_btn.connect("clicked", apply_best_display)
            disp_card.append(disp_btn)
            page.append(disp_card)

            self._card(
                page,
                "Server grafis",
                "KikiOS berjalan di Wayland (Labwc) dengan XWayland untuk aplikasi X11 lama.",
                "Tentang KikiOS",
                ["/usr/local/bin/kikios-about-system"],
            )
        elif key == "audio":
            self._card(
                page,
                "Perangkat audio",
                "Pilih speaker, mikrofon, volume aplikasi, dan profil suara.",
                "Buka audio",
                ["pavucontrol"],
            )
            self._card(
                page,
                "Bisukan / aktifkan suara",
                "Toggle status mute untuk output audio default.",
                "Toggle mute",
                ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"],
            )
        elif key == "network":
            def read_net_status() -> str:
                state = quiet_output(["nmcli", "-t", "-f", "STATE", "general"]) or "tidak tersedia"
                radio = quiet_output(["nmcli", "radio", "wifi"]) or "tidak diketahui"
                raw_devices = quiet_output(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device"])
                device_lines = []
                for line in raw_devices.splitlines():
                    parts = line.split(":", 3)
                    if len(parts) < 3 or parts[1] == "loopback":
                        continue
                    conn = parts[3] if len(parts) > 3 and parts[3] else "belum terhubung"
                    device_lines.append(f"{parts[0]} ({parts[1]}) — {parts[2]} · {conn}")
                devices_text = "\n".join(device_lines) if device_lines else "Belum ada perangkat jaringan terdeteksi."
                return f"Status: {state}  ·  Radio Wi-Fi: {radio}\n{devices_text}"

            self._card(
                page,
                "Pilih Jaringan Wi-Fi",
                "Tampilkan daftar Wi-Fi sekitar, masukkan sandi, dan sambungkan langsung (nmtui).",
                "Pilih Wi-Fi",
                ["foot", "-T", "KikiOS Wi-Fi", "-e", "nmtui"],
            )

            status_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
            status_card.add_css_class("card")
            status_body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            status_body.set_hexpand(True)
            status_title = Gtk.Label(label="Status NetworkManager & Perangkat")
            status_title.set_xalign(0)
            status_title.add_css_class("card-title")
            status_detail = Gtk.Label(label=read_net_status())
            status_detail.set_xalign(0)
            status_detail.set_wrap(True)
            status_detail.set_max_width_chars(68)
            status_detail.add_css_class("muted")
            status_body.append(status_title)
            status_body.append(status_detail)
            status_card.append(status_body)

            def rescan_wifi(_btn) -> None:
                cmds = []
                if shutil.which("rfkill"):
                    cmds.append(["rfkill", "unblock", "wifi"])
                if shutil.which("nmcli"):
                    cmds.append(["nmcli", "radio", "wifi", "on"])
                    cmds.append(["nmcli", "device", "wifi", "rescan"])
                for cmd in cmds:
                    try:
                        subprocess.run(
                            cmd,
                            check=False,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            timeout=3.0,
                        )
                    except (OSError, subprocess.TimeoutExpired):
                        pass
                status_detail.set_text(read_net_status())
                self._set_status("Radio Wi-Fi diaktifkan dan perangkat jaringan dipindai ulang.")

            rescan_btn = Gtk.Button(label="Scan ulang")
            rescan_btn.add_css_class("action-button")
            rescan_btn.set_valign(Gtk.Align.CENTER)
            rescan_btn.connect("clicked", rescan_wifi)
            status_card.append(rescan_btn)
            page.append(status_card)

            self._card(
                page,
                "Diagnostik USB Wi-Fi",
                "Periksa perangkat USB (lsusb), interface Wi-Fi (iw), rfkill, dan status adapter jika dongle belum terdeteksi.",
                "Cek USB Wi-Fi",
                [
                    "foot",
                    "-T",
                    "Diagnostik USB Wi-Fi",
                    "-e",
                    "sh",
                    "-c",
                    "echo '=== USB (lsusb) ==='; lsusb 2>/dev/null || echo 'lsusb tidak tersedia'; "
                    "echo; echo '=== RFKILL ==='; rfkill list 2>/dev/null || echo 'rfkill tidak tersedia'; "
                    "echo; echo '=== WIRELESS (iw dev) ==='; iw dev 2>/dev/null || echo 'iw tidak tersedia'; "
                    "echo; echo '=== NETWORKMANAGER ==='; nmcli device status 2>/dev/null || echo 'nmcli tidak tersedia'; "
                    "printf '\\nTekan Enter untuk menutup...'; read _",
                ],
            )
            self._card(
                page,
                "Editor Jaringan Lanjutan",
                "Kelola profil tersimpan, LAN, VPN, dan IP statis lewat NetworkManager.",
                "Editor jaringan",
                ["nm-connection-editor"],
            )
        elif key == "devices":
            self._card(
                page,
                "KikiOS App Store",
                "Pasang dan kelola aplikasi harian resmi Debian 13 (browser, media, kreatif, dev).",
                "Buka Store",
                ["/usr/local/bin/kikios-store"],
            )
            self._card(
                page,
                "KikiOS Monitor",
                "Pantau CPU, RAM, ZRAM, disk, suhu, jaringan, dan proses aktif secara langsung.",
                "Buka Monitor",
                ["/usr/local/bin/kikios-monitor"],
            )
            self._build_perf_mode_card(page)
            self._card(
                page,
                "Game Boost (Bersihkan Proses Latar)",
                "Hentikan daemon latar belakang non-esensial saja secara aman tanpa mengubah mode tampilan.",
                "Jalankan Boost",
                ["/usr/local/bin/kikios-game-boost", "run"],
            )
            self._card(
                page,
                "File Manager",
                "Jelajahi file, folder, dan penyimpanan eksternal.",
                "Buka Thunar",
                ["thunar"],
            )
            self._card(
                page,
                "Terminal",
                "Buka terminal Foot yang ringan dan cepat.",
                "Buka Foot",
                ["foot"],
            )
            self._card(
                page,
                "Screenshot Area",
                "Tangkap area layar tertentu dan salin otomatis ke clipboard.",
                "Ambil screenshot",
                ["/usr/local/bin/kikios-screenshot", "region"],
            )
            self._card(
                page,
                "Cek GPU & Vulkan",
                "Periksa status OpenGL, Vulkan, dan driver grafis di terminal.",
                "Cek GPU",
                [
                    "foot",
                    "-e",
                    "sh",
                    "-c",
                    "kiki-gpu-setup status; printf '\\nTekan Enter untuk menutup...'; read _",
                ],
            )
            self._card(
                page,
                "Menu Daya",
                "Kunci layar, keluar sesi, tidur, restart, atau matikan komputer.",
                "Menu Power",
                ["wlogout", "-b", "5", "-c", "16", "-r", "16"],
            )
        elif key == "system":
            self._metric(page, "SISTEM OPERASI", pretty_os())
            self._metric(page, "PROSESOR", cpu_name())
            self._metric(page, "MEMORI", memory_summary())
            self._metric(page, "KERNEL", platform.release())
            self._metric(page, "ARSITEKTUR", platform.machine())
            session = os.environ.get("XDG_SESSION_TYPE", "wayland").upper()
            desktop = os.environ.get("XDG_CURRENT_DESKTOP", "Labwc")
            self._metric(page, "SESI", f"{session} · {desktop}")
            self._card(
                page,
                "Tentang KikiOS",
                "Buka ringkasan lengkap spesifikasi dan perangkat keras.",
                "Buka About",
                ["/usr/local/bin/kikios-about-system"],
            )
        return page

    def _apply_pending_brightness(self) -> bool:
        self._brightness_timer = None
        if self._pending_brightness is None:
            return False
        value = self._pending_brightness
        self._pending_brightness = None
        try:
            subprocess.Popen(
                ["brightnessctl", "set", f"{value}%"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            self._set_status(f"Kecerahan layar: {value}%")
        except OSError:
            self._set_status("Tidak dapat mengubah kecerahan layar.")
        return False

    def _change_brightness(self, slider: Gtk.Scale) -> None:
        self._pending_brightness = max(0, min(100, int(slider.get_value())))
        if self._brightness_timer is not None:
            GLib.source_remove(self._brightness_timer)
        self._brightness_timer = GLib.timeout_add(120, self._apply_pending_brightness)

    def _apply_pending_nightlight(self) -> bool:
        self._nightlight_timer = None
        if self._pending_nightlight is None:
            return False
        temp = self._pending_nightlight
        self._pending_nightlight = None
        try:
            subprocess.Popen(
                ["/usr/local/bin/kikios-nightlight", "set", str(temp)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            self._set_status(f"Night Light: {temp}K")
        except OSError:
            self._set_status("Tidak dapat mengatur Night Light.")
        return False


def main() -> int:
    return ControlCenter().run(None)


if __name__ == "__main__":
    raise SystemExit(main())
