#!/usr/bin/env python3
"""KikiOS Store: lightweight GTK4 hub for installing curated Debian packages."""
from __future__ import annotations

import shlex
import shutil
import subprocess
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gtk

APP_ID = "id.kikios.Store"
LOGO_PATH = Path("/usr/share/pixmaps/kikios-logo.png")

CATALOG: list[dict[str, str]] = [
    {"pkg": "firefox-esr", "name": "Firefox ESR", "cat": "Internet", "icon": "firefox-esr", "desc": "Browser web cepat, aman, dan stabil untuk harian."},
    {"pkg": "thunderbird", "name": "Thunderbird", "cat": "Internet", "icon": "thunderbird", "desc": "Aplikasi email, kalender, dan kontak desktop."},
    {"pkg": "qbittorrent", "name": "qBittorrent", "cat": "Internet", "icon": "qbittorrent", "desc": "Klien torrent ringan tanpa iklan."},
    {"pkg": "vlc", "name": "VLC Media Player", "cat": "Multimedia", "icon": "vlc", "desc": "Pemutar video dan audio untuk hampir semua format."},
    {"pkg": "mpv", "name": "MPV Player", "cat": "Multimedia", "icon": "mpv", "desc": "Pemutar media minimalis dan sangat ringan."},
    {"pkg": "obs-studio", "name": "OBS Studio", "cat": "Multimedia", "icon": "com.obsproject.Studio", "desc": "Rekam layar dan live streaming profesional."},
    {"pkg": "audacity", "name": "Audacity", "cat": "Multimedia", "icon": "audacity", "desc": "Editor dan perekam audio multi-track."},
    {"pkg": "gimp", "name": "GIMP", "cat": "Kreatif", "icon": "gimp", "desc": "Editor gambar dan manipulasi foto lengkap."},
    {"pkg": "inkscape", "name": "Inkscape", "cat": "Kreatif", "icon": "inkscape", "desc": "Editor grafis vektor (SVG) untuk desain & logo."},
    {"pkg": "blender", "name": "Blender", "cat": "Kreatif", "icon": "blender", "desc": "Suite pemodelan 3D, animasi, dan rendering."},
    {"pkg": "libreoffice", "name": "LibreOffice", "cat": "Kantor", "icon": "libreoffice-startcenter", "desc": "Paket dokumen, spreadsheet, dan presentasi lengkap."},
    {"pkg": "steam-installer", "name": "Steam Installer", "cat": "Gaming", "icon": "steam", "desc": "Pemasang Steam resmi (butuh repo contrib + koneksi internet)."},
    {"pkg": "lutris", "name": "Lutris", "cat": "Gaming", "icon": "lutris", "desc": "Manajer game Linux, Wine, dan emulator."},
    {"pkg": "mangohud", "name": "MangoHud", "cat": "Gaming", "icon": "applications-games", "desc": "Overlay FPS, suhu, dan performa untuk game."},
    {"pkg": "git", "name": "Git", "cat": "Dev", "icon": "utilities-terminal", "desc": "Sistem kontrol versi untuk pengembangan perangkat lunak."},
    {"pkg": "neovim", "name": "Neovim", "cat": "Dev", "icon": "nvim", "desc": "Editor teks terminal modern dan cepat."},
    {"pkg": "python3-pip", "name": "Python pip", "cat": "Dev", "icon": "applications-development", "desc": "Manajer paket Python 3."},
    {"pkg": "tmux", "name": "tmux", "cat": "Dev", "icon": "utilities-terminal", "desc": "Multiplexer terminal untuk multitasking CLI."},
    {"pkg": "btop", "name": "btop", "cat": "Utilitas", "icon": "utilities-system-monitor", "desc": "Monitor sistem terminal visual yang sangat ringan."},
    {"pkg": "bleachbit", "name": "BleachBit", "cat": "Utilitas", "icon": "bleachbit", "desc": "Pembersih cache dan file sementara."},
    {"pkg": "timeshift", "name": "Timeshift", "cat": "Utilitas", "icon": "timeshift", "desc": "Backup snapshot sistem untuk keamanan rollback."},
    {"pkg": "synaptic", "name": "Synaptic", "cat": "Utilitas", "icon": "synaptic", "desc": "Manajer paket APT grafis klasik Debian."},
]

ALLOWED_PACKAGES = {item["pkg"] for item in CATALOG}
CATEGORIES = ["Semua", "Internet", "Multimedia", "Kreatif", "Kantor", "Gaming", "Dev", "Utilitas"]

CSS = """
window.kiki-store {
    background-color: #0b1020;
    color: #edf4ff;
    font-family: "Inter", "Noto Sans", sans-serif;
}
.brand-title {
    color: #f4f9ff;
    font-size: 18px;
    font-weight: 800;
}
.muted {
    color: #8ca2bd;
    font-size: 11px;
}
entry.search-input {
    background-color: #131e36;
    color: #edf4ff;
    border: 1px solid rgba(125, 170, 210, 0.22);
    border-radius: 10px;
    padding: 8px 12px;
}
entry.search-input:focus {
    border-color: #38bdf8;
}
button.cat-btn {
    background-color: #121d34;
    color: #c5d4e9;
    border: 1px solid rgba(125, 170, 210, 0.16);
    border-radius: 9px;
    padding: 5px 11px;
    font-size: 11px;
    font-weight: 600;
}
button.cat-btn:hover {
    background-color: rgba(56, 189, 248, 0.14);
}
button.cat-btn.active {
    background-color: rgba(56, 189, 248, 0.24);
    border-color: #38bdf8;
    color: #ffffff;
}
.app-card {
    background-color: #121d34;
    border: 1px solid rgba(125, 170, 210, 0.15);
    border-radius: 13px;
    padding: 12px 14px;
}
.app-name {
    color: #f4f9ff;
    font-size: 14px;
    font-weight: 700;
}
.state-installed {
    color: #4ade80;
    font-size: 10px;
    font-weight: 700;
}
.state-missing {
    color: #8ca2bd;
    font-size: 10px;
    font-weight: 600;
}
button.install-btn {
    background-color: rgba(56, 189, 248, 0.18);
    color: #a9f3ff;
    border: 1px solid rgba(56, 189, 248, 0.34);
    border-radius: 9px;
    padding: 6px 12px;
    font-weight: 700;
    font-size: 12px;
}
button.install-btn:hover {
    background-color: rgba(56, 189, 248, 0.30);
}
button.remove-btn {
    background-color: rgba(248, 113, 113, 0.14);
    color: #fca5a5;
    border: 1px solid rgba(248, 113, 113, 0.28);
    border-radius: 9px;
    padding: 6px 12px;
    font-weight: 700;
    font-size: 12px;
}
button.remove-btn:hover {
    background-color: rgba(248, 113, 113, 0.28);
    color: #ffffff;
}
.status-bar {
    color: #86a1bf;
    background-color: #0e1729;
    border-top: 1px solid rgba(125, 170, 210, 0.12);
    padding: 7px 16px;
    font-size: 11px;
}
"""


def _is_installed(pkg: str) -> bool:
    if pkg not in ALLOWED_PACKAGES or not shutil.which("dpkg-query"):
        return False
    try:
        res = subprocess.run(
            ["dpkg-query", "-W", "-f=${db:Status-Status}\n", pkg],
            capture_output=True,
            text=True,
            timeout=2.0,
            check=False,
        )
        return res.returncode == 0 and res.stdout.strip() == "installed"
    except (OSError, subprocess.TimeoutExpired):
        return False


def _installed_set() -> set[str]:
    if not shutil.which("dpkg-query"):
        return set()
    try:
        res = subprocess.run(
            ["dpkg-query", "-W", "-f=${Package}\t${db:Status-Status}\n", *sorted(ALLOWED_PACKAGES)],
            capture_output=True,
            text=True,
            timeout=4.0,
            check=False,
        )
        found: set[str] = set()
        for line in res.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) == 2 and parts[1].strip() == "installed":
                found.add(parts[0].strip())
        return found
    except (OSError, subprocess.TimeoutExpired):
        return {pkg for pkg in ALLOWED_PACKAGES if _is_installed(pkg)}


def _scaled_logo(size: int) -> Gtk.Image | None:
    if not LOGO_PATH.is_file():
        return None
    try:
        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(LOGO_PATH), size, size, True)
        img = Gtk.Image.new_from_paintable(Gdk.Texture.new_for_pixbuf(pixbuf))
        img.set_pixel_size(size)
        return img
    except Exception:
        return None


class StoreApp(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(application_id=APP_ID)
        self.window = None
        self.active_cat = "Semua"
        self.installed: set[str] = set()
        self.cat_buttons: dict[str, Gtk.Button] = {}
        self.search: Gtk.Entry | None = None
        self.list_box: Gtk.Box | None = None
        self.status: Gtk.Label | None = None

    def _install_css(self) -> None:
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

    def do_activate(self) -> None:
        if self.window is not None:
            self.window.present()
            return
        self._install_css()
        self.installed = _installed_set()

        win = Gtk.ApplicationWindow(application=self)
        win.set_title("KikiOS App Store")
        win.set_default_size(840, 640)
        win.add_css_class("kiki-store")
        self.window = win

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        win.set_child(outer)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        body.set_margin_top(16)
        body.set_margin_bottom(14)
        body.set_margin_start(18)
        body.set_margin_end(18)
        body.set_vexpand(True)
        outer.append(body)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        logo = _scaled_logo(30)
        if logo is not None:
            header.append(logo)
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title_box.set_hexpand(True)
        title = Gtk.Label(label="KikiOS App Store")
        title.set_xalign(0)
        title.add_css_class("brand-title")
        sub = Gtk.Label(label="Pasang aplikasi harian resmi Debian 13 (membutuhkan internet).")
        sub.set_xalign(0)
        sub.add_css_class("muted")
        title_box.append(title)
        title_box.append(sub)
        header.append(title_box)

        refresh_btn = Gtk.Button(label="Refresh")
        refresh_btn.add_css_class("cat-btn")
        refresh_btn.set_valign(Gtk.Align.CENTER)
        refresh_btn.connect("clicked", lambda _b: self._refresh_status())
        header.append(refresh_btn)

        upgrade_btn = Gtk.Button(label="Update Sistem")
        upgrade_btn.add_css_class("install-btn")
        upgrade_btn.set_valign(Gtk.Align.CENTER)
        upgrade_btn.connect("clicked", lambda _b: self._run_apt_terminal(
            "Update Sistem KikiOS",
            "sudo apt update && sudo apt upgrade",
        ))
        header.append(upgrade_btn)
        body.append(header)

        self.search = Gtk.Entry()
        self.search.add_css_class("search-input")
        self.search.set_placeholder_text("Cari aplikasi (contoh: Firefox, VLC, GIMP, Git)...")
        self.search.connect("changed", lambda _e: self._render())
        body.append(self.search)

        cats = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for cat in CATEGORIES:
            btn = Gtk.Button(label=cat)
            btn.add_css_class("cat-btn")
            if cat == self.active_cat:
                btn.add_css_class("active")
            btn.connect("clicked", lambda _b, c=cat: self._select_cat(c))
            cats.append(btn)
            self.cat_buttons[cat] = btn
        body.append(cats)

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        scroll.set_child(self.list_box)
        body.append(scroll)

        self.status = Gtk.Label(label=f"{len(CATALOG)} aplikasi kurasi · {len(self.installed)} terpasang.")
        self.status.set_xalign(0)
        self.status.add_css_class("status-bar")
        outer.append(self.status)

        self._render()
        win.present()

    def _set_status(self, text: str) -> None:
        if self.status is not None:
            self.status.set_text(text)

    def _select_cat(self, cat: str) -> None:
        self.active_cat = cat
        for name, btn in self.cat_buttons.items():
            if name == cat:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")
        self._render()

    def _refresh_status(self) -> None:
        self.installed = _installed_set()
        self._render()
        self._set_status(f"Status diperbarui · {len(self.installed)} dari {len(CATALOG)} aplikasi terpasang.")

    def _run_apt_terminal(self, title: str, shell_cmd: str) -> None:
        if not shutil.which("foot"):
            self._set_status("Terminal foot tidak ditemukan.")
            return
        full_cmd = f"{shell_cmd}; echo; printf 'Selesai. Tekan Enter untuk menutup...'; read _"
        try:
            subprocess.Popen(
                ["foot", "-T", title, "-e", "sh", "-c", full_cmd],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            self._set_status(f"Membuka terminal: {title}. Klik Refresh setelah selesai.")
        except OSError as exc:
            self._set_status(f"Gagal membuka terminal: {exc}")

    def _install_pkg(self, pkg: str) -> None:
        if pkg not in ALLOWED_PACKAGES:
            self._set_status("Paket tidak ada di katalog.")
            return
        quoted = shlex.quote(pkg)
        self._run_apt_terminal(f"Pasang {pkg}", f"sudo apt update && sudo apt install -y {quoted}")

    def _remove_pkg(self, pkg: str) -> None:
        if pkg not in ALLOWED_PACKAGES:
            self._set_status("Paket tidak ada di katalog.")
            return
        quoted = shlex.quote(pkg)
        self._run_apt_terminal(f"Hapus {pkg}", f"sudo apt remove -y {quoted}")

    def _render(self) -> None:
        if self.list_box is None:
            return
        while (child := self.list_box.get_first_child()) is not None:
            self.list_box.remove(child)

        query = (self.search.get_text() if self.search else "").strip().casefold()
        shown = 0
        for item in CATALOG:
            if self.active_cat != "Semua" and item["cat"] != self.active_cat:
                continue
            hay = f"{item['name']} {item['pkg']} {item['desc']} {item['cat']}".casefold()
            if query and query not in hay:
                continue
            shown += 1
            is_inst = item["pkg"] in self.installed

            card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            card.add_css_class("app-card")

            icon = Gtk.Image.new_from_icon_name(item["icon"])
            icon.set_pixel_size(32)
            icon.set_valign(Gtk.Align.CENTER)
            card.append(icon)

            info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            info.set_hexpand(True)

            top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            name_lbl = Gtk.Label(label=item["name"])
            name_lbl.set_xalign(0)
            name_lbl.add_css_class("app-name")
            badge = Gtk.Label(label="Terpasang" if is_inst else item["cat"])
            badge.add_css_class("state-installed" if is_inst else "state-missing")
            top.append(name_lbl)
            top.append(badge)
            info.append(top)

            desc_lbl = Gtk.Label(label=item["desc"])
            desc_lbl.set_xalign(0)
            desc_lbl.set_wrap(True)
            desc_lbl.add_css_class("muted")
            info.append(desc_lbl)
            card.append(info)

            btn = Gtk.Button(label="Hapus" if is_inst else "Pasang")
            btn.add_css_class("remove-btn" if is_inst else "install-btn")
            btn.set_valign(Gtk.Align.CENTER)
            if is_inst:
                btn.connect("clicked", lambda _b, p=item["pkg"]: self._remove_pkg(p))
            else:
                btn.connect("clicked", lambda _b, p=item["pkg"]: self._install_pkg(p))
            card.append(btn)

            self.list_box.append(card)

        if shown == 0:
            empty = Gtk.Label(label="Tidak ada aplikasi yang cocok dengan pencarian.")
            empty.add_css_class("muted")
            empty.set_margin_top(24)
            self.list_box.append(empty)


def main() -> int:
    return StoreApp().run(None)


if __name__ == "__main__":
    raise SystemExit(main())
