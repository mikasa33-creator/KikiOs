"""Best-effort, read-only hardware and gaming runtime checks."""
from __future__ import annotations
import platform
import shutil
import subprocess
from pathlib import Path

def _run(command: list[str], timeout: int = 4, filters: tuple[str, ...] = ()) -> str:
    if not shutil.which(command[0]):
        return "Not installed"
    try:
        result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return "Could not query"
    output = (result.stdout or result.stderr).strip()
    if not output:
        return "No information"
    lines = output.splitlines()
    if filters:
        selected = [line.strip() for line in lines if any(key.lower() in line.lower() for key in filters)]
        if selected:
            return " | ".join(selected[:3])[:240]
    return lines[0][:180]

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

def collect_hardware() -> dict[str, str]:
    gpu = _run(["sh", "-c", "lspci | grep -Ei 'VGA|3D|Display' | head -n 1"])
    if gpu == "Not installed":
        gpu = "Install pciutils to identify the GPU"
    opengl = _run(["sh", "-c", "glxinfo -B 2>/dev/null"], filters=("OpenGL vendor", "OpenGL renderer", "OpenGL version"))
    vulkan = _run(["vulkaninfo", "--summary"], timeout=6, filters=("deviceName", "apiVersion", "driverName"))
    return {
        "Operating system": f"{platform.system()} {platform.release()}",
        "Architecture": platform.machine(),
        "Processor": _cpu(),
        "Memory": _memory(),
        "GPU": gpu,
        "OpenGL": opengl,
        "Vulkan": vulkan,
        "Wine": _run(["wine", "--version"]),
        "Lutris": _run(["lutris", "--version"]),
    }