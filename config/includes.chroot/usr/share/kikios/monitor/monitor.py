#!/usr/bin/env python3
"""KikiOS Monitor: lightweight native GTK4 system & process monitor."""
from __future__ import annotations

import os
import shutil
import signal
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

APP_ID = "id.kikios.Monitor"
LOGO_PATH = Path("/usr/share/pixmaps/kikios-logo.png")
REFRESH_MS = 1500

CSS = """
window.kiki-monitor {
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
.card {
    background-color: #121d34;
    border: 1px solid rgba(125, 170, 210, 0.16);
    border-radius: 14px;
    padding: 14px;
}
.metric-title {
    color: #8ca2bd;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.6px;
}
.metric-value {
    color: #5ee7f5;
    font-size: 20px;
    font-weight: 800;
}
progressbar trough {
    background-color: #22324d;
    border-radius: 6px;
    min-height: 8px;
}
progressbar progress {
    background-color: #38bdf8;
    border-radius: 6px;
    min-height: 8px;
}
progressbar.warn progress {
    background-color: #f59e0b;
}
progressbar.high progress {
    background-color: #f87171;
}
button.action-btn {
    background-color: rgba(56, 189, 248, 0.16);
    color: #a9f3ff;
    border: 1px solid rgba(56, 189, 248, 0.30);
    border-radius: 9px;
    padding: 6px 12px;
    font-weight: 700;
    font-size: 12px;
}
button.action-btn:hover {
    background-color: rgba(56, 189, 248, 0.28);
}
button.danger-btn {
    background-color: rgba(248, 113, 113, 0.14);
    color: #fca5a5;
    border: 1px solid rgba(248, 113, 113, 0.30);
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}
button.danger-btn:hover {
    background-color: rgba(248, 113, 113, 0.28);
    color: #ffffff;
}
listbox.proc-list {
    background-color: #10192e;
    border: 1px solid rgba(125, 170, 210, 0.14);
    border-radius: 12px;
}
listbox.proc-list row {
    padding: 8px 12px;
    border-bottom: 1px solid rgba(125, 170, 210, 0.08);
}
listbox.proc-list row:last-child {
    border-bottom: none;
}
listbox.proc-list row:selected {
    background-color: rgba(56, 189, 248, 0.16);
}
.proc-name {
    color: #edf4ff;
    font-weight: 600;
    font-size: 12px;
}
.proc-meta {
    color: #8ca2bd;
    font-size: 11px;
}
.status-bar {
    color: #86a1bf;
    background-color: #0e1729;
    border-top: 1px solid rgba(125, 170, 210, 0.12);
    padding: 7px 16px;
    font-size: 11px;
}
"""


def _read_cpu_times() -> tuple[int, int]:
    try:
        parts = Path("/proc/stat").read_text(encoding="utf-8").splitlines()[0].split()
        vals = [int(v) for v in parts[1:9]]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        return sum(vals), idle
    except (OSError, ValueError, IndexError):
        return 0, 0


def _read_meminfo() -> dict[str, int]:
    info: dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            key, _, rest = line.partition(":")
            if key in {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}:
                info[key] = int(rest.strip().split()[0])
    except (OSError, ValueError, IndexError):
        pass
    return info


def _read_temperature() -> str:
    temps: list[float] = []
    for zone in Path("/sys/class/thermal").glob("thermal_zone*/temp"):
        try:
            raw = int(zone.read_text(encoding="utf-8").strip())
            if 5000 <= raw <= 130000:
                temps.append(raw / 1000.0)
        except (OSError, ValueError):
            continue
    return f"{max(temps):.0f} °C" if temps else "—"


def _read_uptime() -> str:
    try:
        seconds = int(float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0]))
    except (OSError, ValueError, IndexError):
        return "—"
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    mins = rem // 60
    if days > 0:
        return f"{days}h {hours}j {mins}m"
    if hours > 0:
        return f"{hours}j {mins}m"
    return f"{mins}m"


def _read_net_bytes() -> tuple[int, int]:
    rx = 0
    tx = 0
    try:
        lines = Path("/proc/net/dev").read_text(encoding="utf-8").splitlines()[2:]
        for line in lines:
            iface, _, data = line.partition(":")
            if iface.strip() == "lo":
                continue
            fields = data.split()
            if len(fields) >= 9:
                rx += int(fields[0])
                tx += int(fields[8])
    except (OSError, ValueError):
        pass
    return rx, tx


def _fmt_rate(bytes_per_sec: float) -> str:
    if bytes_per_sec >= 1024 * 1024:
        return f"{bytes_per_sec / (1024 * 1024):.1f} MB/s"
    if bytes_per_sec >= 1024:
        return f"{bytes_per_sec / 1024:.1f} KB/s"
    return f"{bytes_per_sec:.0f} B/s"


def _fmt_mib(kib: int) -> str:
    if kib >= 1024 * 1024:
        return f"{kib / (1024 * 1024):.1f} GB"
    return f"{kib / 1024:.0f} MB"


def _list_top_processes(limit: int = 12) -> list[tuple[int, str, int]]:
    procs: list[tuple[int, str, int]] = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        rss_kib = 0
        try:
            for line in (entry / "status").read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.startswith("VmRSS:"):
                    rss_kib = int(line.split()[1])
                    break
            if rss_kib <= 0:
                continue
            name = (entry / "comm").read_text(encoding="utf-8", errors="ignore").strip() or "?"
            procs.append((rss_kib, name, pid))
        except (OSError, ValueError, IndexError):
            continue
    procs.sort(key=lambda item: item[0], reverse=True)
    return procs[:limit]


def _set_bar_level(bar: Gtk.ProgressBar, fraction: float) -> None:
    clamped = max(0.0, min(1.0, fraction))
    bar.set_fraction(clamped)
    bar.remove_css_class("warn")
    bar.remove_css_class("high")
    if clamped >= 0.85:
        bar.add_css_class("high")
    elif clamped >= 0.65:
        bar.add_css_class("warn")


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


class MonitorApp(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(application_id=APP_ID)
        self.window = None
        self.paused = False
        self._last_cpu = _read_cpu_times()
        self._last_net = _read_net_bytes()
        self._last_ts = time.monotonic()
        self._confirm_pid: int | None = None
        self._widgets: dict[str, Gtk.Widget] = {}

    def _install_css(self) -> None:
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

    def _make_metric_card(self, key: str, title: str, with_bar: bool = True) -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card.add_css_class("card")
        card.set_hexpand(True)

        lbl_title = Gtk.Label(label=title)
        lbl_title.set_xalign(0)
        lbl_title.add_css_class("metric-title")
        card.append(lbl_title)

        lbl_val = Gtk.Label(label="—")
        lbl_val.set_xalign(0)
        lbl_val.add_css_class("metric-value")
        card.append(lbl_val)
        self._widgets[f"{key}_val"] = lbl_val

        if with_bar:
            bar = Gtk.ProgressBar()
            card.append(bar)
            self._widgets[f"{key}_bar"] = bar

        lbl_sub = Gtk.Label(label="")
        lbl_sub.set_xalign(0)
        lbl_sub.set_wrap(True)
        lbl_sub.add_css_class("muted")
        card.append(lbl_sub)
        self._widgets[f"{key}_sub"] = lbl_sub
        return card

    def do_activate(self) -> None:
        if self.window is not None:
            self.window.present()
            return
        self._install_css()

        win = Gtk.ApplicationWindow(application=self)
        win.set_title("KikiOS Monitor")
        win.set_default_size(820, 620)
        win.add_css_class("kiki-monitor")
        self.window = win

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        win.set_child(outer)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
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
        title = Gtk.Label(label="KikiOS Monitor")
        title.set_xalign(0)
        title.add_css_class("brand-title")
        subtitle = Gtk.Label(label="Pemantauan CPU, RAM, ZRAM, disk, jaringan, dan proses secara langsung.")
        subtitle.set_xalign(0)
        subtitle.add_css_class("muted")
        title_box.append(title)
        title_box.append(subtitle)
        header.append(title_box)

        pause_btn = Gtk.Button(label="Jeda")
        pause_btn.add_css_class("action-btn")
        pause_btn.set_valign(Gtk.Align.CENTER)
        pause_btn.connect("clicked", self._toggle_pause)
        self._widgets["pause_btn"] = pause_btn
        header.append(pause_btn)
        body.append(header)

        grid_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        grid_top.set_homogeneous(True)
        grid_top.append(self._make_metric_card("cpu", "CPU"))
        grid_top.append(self._make_metric_card("ram", "MEMORI (RAM)"))
        grid_top.append(self._make_metric_card("swap", "SWAP / ZRAM"))
        body.append(grid_top)

        grid_mid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        grid_mid.set_homogeneous(True)
        grid_mid.append(self._make_metric_card("disk", "DISK SISTEM (/)"))
        grid_mid.append(self._make_metric_card("net", "JARINGAN", with_bar=False))
        grid_mid.append(self._make_metric_card("sys", "SUHU & UPTIME", with_bar=False))
        body.append(grid_mid)

        proc_header = Gtk.Label(label="PROSES MEMORI TERBESAR")
        proc_header.set_xalign(0)
        proc_header.add_css_class("metric-title")
        body.append(proc_header)

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        listbox = Gtk.ListBox()
        listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        listbox.add_css_class("proc-list")
        scroll.set_child(listbox)
        body.append(scroll)
        self._widgets["proc_list"] = listbox

        status = Gtk.Label(label="Memuat metrik sistem...")
        status.set_xalign(0)
        status.add_css_class("status-bar")
        outer.append(status)
        self._widgets["status"] = status

        self._refresh()
        GLib.timeout_add(REFRESH_MS, self._refresh)
        win.present()

    def _toggle_pause(self, btn: Gtk.Button) -> None:
        self.paused = not self.paused
        btn.set_label("Lanjut" if self.paused else "Jeda")
        self._set_status("Pembaruan dijeda." if self.paused else "Pembaruan aktif.")

    def _set_status(self, text: str) -> None:
        lbl = self._widgets.get("status")
        if isinstance(lbl, Gtk.Label):
            lbl.set_text(text)

    def _stop_process(self, pid: int, name: str) -> None:
        if pid <= 1 or pid == os.getpid():
            self._set_status("Proses sistem penting tidak dapat dihentikan.")
            return
        if self._confirm_pid != pid:
            self._confirm_pid = pid
            self._set_status(f"Klik 'Hentikan' sekali lagi untuk mengirim SIGTERM ke {name} (PID {pid}).")
            return
        self._confirm_pid = None
        try:
            os.kill(pid, signal.SIGTERM)
            self._set_status(f"Sinyal berhenti (SIGTERM) dikirim ke {name} (PID {pid}).")
        except PermissionError:
            self._set_status(f"Tidak punya izin menghentikan {name} (PID {pid}).")
        except ProcessLookupError:
            self._set_status(f"Proses {name} (PID {pid}) sudah selesai.")
        except OSError as exc:
            self._set_status(f"Gagal menghentikan {name}: {exc}")

    def _refresh(self) -> bool:
        if self.paused:
            return True

        now = time.monotonic()
        dt = max(0.1, now - self._last_ts)
        self._last_ts = now

        # CPU
        cur_cpu = _read_cpu_times()
        d_total = cur_cpu[0] - self._last_cpu[0]
        d_idle = cur_cpu[1] - self._last_cpu[1]
        self._last_cpu = cur_cpu
        cpu_pct = ((d_total - d_idle) / d_total) if d_total > 0 else 0.0
        cores = os.cpu_count() or 1
        try:
            load1 = os.getloadavg()[0]
            load_text = f"{cores} core · Load {load1:.2f}"
        except OSError:
            load_text = f"{cores} core"
        self._widgets["cpu_val"].set_text(f"{cpu_pct * 100:.1f}%")
        _set_bar_level(self._widgets["cpu_bar"], cpu_pct)
        self._widgets["cpu_sub"].set_text(load_text)

        # RAM & Swap
        mem = _read_meminfo()
        mem_total = mem.get("MemTotal", 0)
        mem_avail = mem.get("MemAvailable", 0)
        mem_used = max(0, mem_total - mem_avail)
        mem_pct = (mem_used / mem_total) if mem_total > 0 else 0.0
        self._widgets["ram_val"].set_text(f"{mem_pct * 100:.0f}%")
        _set_bar_level(self._widgets["ram_bar"], mem_pct)
        self._widgets["ram_sub"].set_text(f"{_fmt_mib(mem_used)} / {_fmt_mib(mem_total)}")

        swap_total = mem.get("SwapTotal", 0)
        swap_free = mem.get("SwapFree", 0)
        swap_used = max(0, swap_total - swap_free)
        if swap_total > 0:
            swap_pct = swap_used / swap_total
            self._widgets["swap_val"].set_text(f"{swap_pct * 100:.0f}%")
            _set_bar_level(self._widgets["swap_bar"], swap_pct)
            self._widgets["swap_sub"].set_text(f"{_fmt_mib(swap_used)} / {_fmt_mib(swap_total)}")
        else:
            self._widgets["swap_val"].set_text("Nonaktif")
            _set_bar_level(self._widgets["swap_bar"], 0.0)
            self._widgets["swap_sub"].set_text("Belum ada swap/ZRAM aktif")

        # Disk
        try:
            usage = shutil.disk_usage("/")
            disk_pct = usage.used / usage.total if usage.total > 0 else 0.0
            used_gb = usage.used / (1024 ** 3)
            total_gb = usage.total / (1024 ** 3)
            self._widgets["disk_val"].set_text(f"{disk_pct * 100:.0f}%")
            _set_bar_level(self._widgets["disk_bar"], disk_pct)
            self._widgets["disk_sub"].set_text(f"{used_gb:.1f} GB / {total_gb:.1f} GB")
        except OSError:
            self._widgets["disk_val"].set_text("—")
            self._widgets["disk_sub"].set_text("Tidak tersedia")

        # Network
        cur_net = _read_net_bytes()
        rx_rate = max(0.0, (cur_net[0] - self._last_net[0]) / dt)
        tx_rate = max(0.0, (cur_net[1] - self._last_net[1]) / dt)
        self._last_net = cur_net
        self._widgets["net_val"].set_text(f"↓ {_fmt_rate(rx_rate)}")
        self._widgets["net_sub"].set_text(f"↑ {_fmt_rate(tx_rate)} (non-loopback)")

        # Temp & Uptime
        self._widgets["sys_val"].set_text(_read_temperature())
        self._widgets["sys_sub"].set_text(f"Uptime: {_read_uptime()}")

        # Top processes
        listbox = self._widgets["proc_list"]
        while (child := listbox.get_first_child()) is not None:
            listbox.remove(child)
        for rss_kib, name, pid in _list_top_processes(12):
            row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            left.set_hexpand(True)
            name_lbl = Gtk.Label(label=name)
            name_lbl.set_xalign(0)
            name_lbl.add_css_class("proc-name")
            meta_lbl = Gtk.Label(label=f"PID {pid}  ·  RAM {_fmt_mib(rss_kib)}")
            meta_lbl.set_xalign(0)
            meta_lbl.add_css_class("proc-meta")
            left.append(name_lbl)
            left.append(meta_lbl)
            row_box.append(left)

            if pid > 1 and pid != os.getpid():
                stop_btn = Gtk.Button(label="Konfirmasi" if self._confirm_pid == pid else "Hentikan")
                stop_btn.add_css_class("danger-btn")
                stop_btn.set_valign(Gtk.Align.CENTER)
                stop_btn.connect("clicked", lambda _b, p=pid, n=name: self._stop_process(p, n))
                row_box.append(stop_btn)

            row = Gtk.ListBoxRow()
            row.set_child(row_box)
            listbox.append(row)

        if self._confirm_pid is None:
            self._set_status(f"Diperbarui setiap {REFRESH_MS / 1000:.1f} detik · Data langsung dari /proc & /sys")
        return True


def main() -> int:
    return MonitorApp().run(None)


if __name__ == "__main__":
    raise SystemExit(main())
