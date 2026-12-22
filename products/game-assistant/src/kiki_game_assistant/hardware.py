"""Best-effort, read-only hardware and gaming runtime checks."""
from __future__ import annotations

import platform
import re
import shutil
import subprocess
from pathlib import Path


def _run(command: list[str], timeout: int = 4, filters: tuple[str, ...] = ()) -> str:
    if not command or not shutil.which(command[0]):
        return "Not installed"
    try:
        result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return "Could not query"
    output = (result.stdout or result.stderr).strip()
    if result.returncode != 0 and not output:
        return "Could not query"
    if not output:
        return "No information"
    lines = output.splitlines()
    if filters:
        selected = [line.strip() for line in lines if any(key.lower() in line.lower() for key in filters)]
        if selected:
            return " | ".join(selected[:4])[:400]
    return " | ".join(line.strip() for line in lines[:4])[:400]


def _memory() -> str:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return f"{int(line.split()[1]) / 1024 / 1024:.1f} GiB"
    except (OSError, ValueError, IndexError):
        pass
    return "Unknown"


def _cpu() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith(("model name", "hardware")):
                return line.split(":", 1)[-1].strip()[:180]
    except OSError:
        pass
    return platform.processor() or "Unknown"


def _gpu_devices() -> list[str]:
    output = _run(["lspci", "-nn"], timeout=5)
    if output in {"Not installed", "Could not query", "No information"}:
        return []
    try:
        result = subprocess.run(
            ["lspci", "-nn"], check=False, capture_output=True, text=True, timeout=5
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    devices = [
        line.strip()[:240] for line in result.stdout.splitlines()
        if re.search(r"\b(VGA compatible controller|3D controller|Display controller)\b", line, re.I)
    ]
    return devices[:8]


def collect_hardware_snapshot() -> dict[str, object]:
    """Return structured, read-only capabilities for the planner and UI."""
    gpu_devices = _gpu_devices()
    opengl = _run(["glxinfo", "-B"], timeout=6,
                  filters=("OpenGL vendor", "OpenGL renderer", "OpenGL version"))
    vulkan = _run(["vulkaninfo", "--summary"], timeout=8,
                  filters=("deviceName", "apiVersion", "driverName"))
    wine = shutil.which("wine") or shutil.which("wine64")
    gamemode = shutil.which("gamemoderun")
    mangohud = shutil.which("mangohud")
    lutris = shutil.which("lutris")
    vulkan_available = vulkan not in {
        "Not installed", "Could not query", "No information"
    } and "deviceName" in vulkan
    return {
        "operating_system": f"{platform.system()} {platform.release()}",
        "architecture": platform.machine(),
        "processor": _cpu(),
        "memory": _memory(),
        "gpu_devices": gpu_devices,
        "opengl": opengl,
        "vulkan": vulkan,
        "vulkan_available": vulkan_available,
        "wine_available": bool(wine),
        "wine_path": wine or "",
        "lutris_available": bool(lutris),
        "gamemode_available": bool(gamemode),
        "mangohud_available": bool(mangohud),
        "display": {
            "Operating system": f"{platform.system()} {platform.release()}",
            "Architecture": platform.machine(),
            "Processor": _cpu(),
            "Memory": _memory(),
            "GPU devices": " | ".join(gpu_devices) if gpu_devices else "Not detected",
            "OpenGL": opengl,
            "Vulkan": vulkan,
            "Wine": _run([wine, "--version"]) if wine else "Not installed",
            "Lutris": _run([lutris, "--version"]) if lutris else "Not installed",
            "GameMode": "Available" if gamemode else "Not installed",
            "MangoHud": "Available" if mangohud else "Not installed",
        },
    }


def collect_hardware() -> dict[str, str]:
    """Backward-compatible display-only hardware summary."""
    return collect_hardware_snapshot()["display"]


def format_diagnostics_report(snapshot: dict[str, object] | None = None) -> str:
    """Format a copyable plain-text hardware and gaming-tool report."""
    data = snapshot if snapshot is not None else collect_hardware_snapshot()
    display = data.get("display", {})
    lines = ["KikiOS SharkPlay — System Diagnostics Report", "=" * 46]
    if isinstance(display, dict):
        for key, value in display.items():
            lines.append(f"{key}: {value}")
    else:
        lines.append(f"Operating system: {data.get('operating_system', 'Unknown')}")
        lines.append(f"Architecture: {data.get('architecture', 'Unknown')}")
        lines.append(f"Processor: {data.get('processor', 'Unknown')}")
        lines.append(f"Memory: {data.get('memory', 'Unknown')}")
    return "\n".join(lines)
