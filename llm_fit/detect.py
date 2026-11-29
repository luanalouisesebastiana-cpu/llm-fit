"""Real hardware detection using only the Python standard library.

Every parser is a pure function (text in -> value out) so it can be unit
tested with simulated data on any OS. The probing functions are thin
wrappers that feed real system data into those parsers and never raise:
on failure they return None / empty and the caller reports honestly
("not identified") instead of inventing numbers.
"""

import os
import platform
import re
import subprocess
import sys

GB = 1_000_000_000


# --------------------------------------------------------------------------
# RAM
# --------------------------------------------------------------------------

def parse_meminfo(text):
    """Parse Linux /proc/meminfo content -> total RAM in bytes or None."""
    for line in text.splitlines():
        if line.startswith("MemTotal:"):
            parts = line.split()
            try:
                return int(parts[1]) * 1024  # value is in kB
            except (IndexError, ValueError):
                return None
    return None


def _ram_windows():
    import ctypes

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    stat = MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
        return int(stat.ullTotalPhys)
    return None


def _ram_linux():
    try:
        with open("/proc/meminfo", "r", encoding="utf-8", errors="replace") as fh:
            return parse_meminfo(fh.read())
    except OSError:
        return None


def _ram_macos():
    try:
        out = subprocess.run(
            ["sysctl", "-n", "hw.memsize"],
            capture_output=True, text=True, timeout=5,
        )
        return int(out.stdout.strip())
    except Exception:
        return None


def get_total_ram_bytes():
    """Total physical RAM in bytes, or None if it cannot be determined."""
    try:
        if sys.platform.startswith("win"):
            return _ram_windows()
        if sys.platform == "darwin":
            return _ram_macos()
        return _ram_linux()
    except Exception:
        return None


# --------------------------------------------------------------------------
# CPU
# --------------------------------------------------------------------------

def parse_cpuinfo(text):
    """Parse Linux /proc/cpuinfo -> (model name or None, physical cores or None)."""
    name = None
    physical = None
    cpu_cores_values = []
    for line in text.splitlines():
        if name is None and line.lower().startswith("model name"):
            name = line.split(":", 1)[1].strip()
        if line.lower().startswith("cpu cores"):
            try:
                cpu_cores_values.append(int(line.split(":", 1)[1].strip()))
            except ValueError:
                pass
    if cpu_cores_values:
        # one "cpu cores" entry per physical package in most dumps
        physical = cpu_cores_values[0]
    return name, physical


def _cpu_name_windows():
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
        )
        value, _ = winreg.QueryValueEx(key, "ProcessorNameString")
        winreg.CloseKey(key)
        return str(value).strip()
    except Exception:
        return None


def _cpu_name_macos():
    try:
        out = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"],
            capture_output=True, text=True, timeout=5,
        )
        name = out.stdout.strip()
        return name or None
    except Exception:
        return None


def get_cpu():
    """Return dict(name, physical_cores, logical_cores) with graceful fallbacks."""
    logical = os.cpu_count()
    name = None
    physical = None
    try:
        if sys.platform.startswith("win"):
            name = _cpu_name_windows()
        elif sys.platform == "darwin":
            name = _cpu_name_macos()
        else:
            try:
                with open("/proc/cpuinfo", "r", encoding="utf-8", errors="replace") as fh:
                    name, physical = parse_cpuinfo(fh.read())
            except OSError:
                pass
    except Exception:
        pass
    if not name:
        name = platform.processor() or platform.machine() or "CPU não identificada"
    return {
        "name": name,
        "physical_cores": physical,
        "logical_cores": logical,
    }


# --------------------------------------------------------------------------
# GPU
# --------------------------------------------------------------------------

def parse_nvidia_smi(text):
    """Parse `nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits`.

    Returns a list of {"name": str, "vram_bytes": int|None, "source": "nvidia-smi"}.
    """
    gpus = []
    for line in text.splitlines():
        line = line.strip()
        if not line or "," not in line:
            continue
        name, _, mem = line.rpartition(",")
        name = name.strip()
        vram = None
        try:
            vram = int(float(mem.strip())) * 1024 * 1024  # value is in MiB
        except ValueError:
            vram = None
        if name:
            gpus.append({"name": name, "vram_bytes": vram, "source": "nvidia-smi"})
    return gpus


def _gpus_nvidia():
    try:
        out = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True, text=True, timeout=8,
        )
        if out.returncode == 0:
            return parse_nvidia_smi(out.stdout)
    except Exception:
        pass
    return []


def _windows_registry_vram():
    """Read HardwareInformation.qwMemorySize (real VRAM, 64-bit) from the
    video class registry keys. Returns {adapter-guid-subkey: bytes} best effort.
    AdapterRAM from WMI is a 32-bit field that caps at 4 GB, so we prefer
    this registry value whenever it is readable."""
    sizes = {}
    try:
        import winreg

        base = r"SYSTEM\CurrentControlSet\Control\Video"
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base)
        i = 0
        while True:
            try:
                guid = winreg.EnumKey(root, i)
            except OSError:
                break
            i += 1
            for sub in ("0000", "0001", "0002", "0003"):
                try:
                    key = winreg.OpenKey(root, guid + "\\" + sub)
                    value, _ = winreg.QueryValueEx(
                        key, "HardwareInformation.qwMemorySize"
                    )
                    winreg.CloseKey(key)
                    if isinstance(value, int) and value > 0:
                        sizes[guid + "\\" + sub] = int(value)
                except OSError:
                    continue
        winreg.CloseKey(root)
    except Exception:
        pass
    return sizes


def parse_powershell_video(text):
    """Parse lines 'Name|AdapterRAM' from a PowerShell CIM query."""
    gpus = []
    for line in text.splitlines():
        line = line.strip()
        if not line or "|" not in line:
            continue
        name, _, ram = line.partition("|")
        name = name.strip()
        vram = None
        try:
            v = int(ram.strip())
            if v > 0:
                vram = v
        except ValueError:
            vram = None
        if name:
            gpus.append(
                {"name": name, "vram_bytes": vram, "source": "Win32_VideoController"}
            )
    return gpus


def _gpus_windows_generic():
    """Non-NVIDIA (or fallback) GPU detection on Windows via CIM + registry."""
    gpus = []
    try:
        out = subprocess.run(
            [
                "powershell", "-NoProfile", "-NonInteractive", "-Command",
                "Get-CimInstance Win32_VideoController | "
                "ForEach-Object { \"$($_.Name)|$($_.AdapterRAM)\" }",
            ],
            capture_output=True, text=True, timeout=20,
        )
        if out.returncode == 0:
            gpus = parse_powershell_video(out.stdout)
    except Exception:
        gpus = []
    # Prefer the registry's 64-bit VRAM when we have exactly one value and
    # the WMI number looks capped/absent.
    reg_sizes = _windows_registry_vram()
    if reg_sizes:
        best = max(reg_sizes.values())
        for gpu in gpus:
            if gpu["vram_bytes"] is None or gpu["vram_bytes"] >= 4 * GB - 1:
                if best > (gpu["vram_bytes"] or 0):
                    gpu["vram_bytes"] = best
                    gpu["source"] = "Win32_VideoController+registro"
    return gpus


_LSPCI_VGA_RE = re.compile(r"(VGA compatible controller|3D controller|Display controller):\s*(.+)")


def parse_lspci(text):
    """Parse `lspci` output -> list of GPU dicts (VRAM unknown -> None)."""
    gpus = []
    for line in text.splitlines():
        m = _LSPCI_VGA_RE.search(line)
        if m:
            name = m.group(2).strip()
            # strip trailing "(rev xx)"
            name = re.sub(r"\s*\(rev [0-9a-fA-F]+\)\s*$", "", name)
            gpus.append({"name": name, "vram_bytes": None, "source": "lspci"})
    return gpus


def _gpus_linux_generic():
    try:
        out = subprocess.run(
            ["lspci"], capture_output=True, text=True, timeout=8,
        )
        if out.returncode == 0:
            return parse_lspci(out.stdout)
    except Exception:
        pass
    return []


def get_gpus():
    """Detect GPUs. NVIDIA (via nvidia-smi, real VRAM) first on every OS;
    then the platform fallback. Empty list means: not identified."""
    nvidia = _gpus_nvidia()
    if nvidia:
        return nvidia
    try:
        if sys.platform.startswith("win"):
            return _gpus_windows_generic()
        if sys.platform == "darwin":
            return []  # Apple Silicon unified memory: RAM is the budget
        return _gpus_linux_generic()
    except Exception:
        return []


# --------------------------------------------------------------------------
# Aggregate
# --------------------------------------------------------------------------

def detect_system():
    """Full detection snapshot as a plain dict (JSON-friendly)."""
    ram = get_total_ram_bytes()
    cpu = get_cpu()
    gpus = get_gpus()
    best_vram = None
    for gpu in gpus:
        if gpu.get("vram_bytes"):
            if best_vram is None or gpu["vram_bytes"] > best_vram:
                best_vram = gpu["vram_bytes"]
    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "python": platform.python_version(),
        "ram_bytes": ram,
        "cpu": cpu,
        "gpus": gpus,
        "best_vram_bytes": best_vram,
    }
