import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_fit import detect  # noqa: E402

GB = 1_000_000_000

MEMINFO_SAMPLE = """MemTotal:       16384000 kB
MemFree:         2048000 kB
MemAvailable:    8192000 kB
Buffers:          512000 kB
"""

CPUINFO_SAMPLE = """processor\t: 0
model name\t: Intel Core i5-10400 6-Core Processor
cpu cores\t: 6
processor\t: 1
model name\t: Intel Core i5-10400 6-Core Processor
cpu cores\t: 6
"""

NVIDIA_SMI_SAMPLE = "NVIDIA GeForce GTX 1650, 4096\nNVIDIA GeForce RTX 4070, 12282\n"

POWERSHELL_SAMPLE = "NVIDIA GeForce GTX 1650|4293918720\r\nIntel(R) UHD Graphics 630|1073741824\r\n"

LSPCI_SAMPLE = """00:02.0 VGA compatible controller: Intel Corporation UHD Graphics 630 (rev 02)
01:00.0 VGA compatible controller: NVIDIA Corporation TU117 [GeForce GTX 1650] (rev a2)
02:00.0 Ethernet controller: Realtek Semiconductor Co., Ltd. RTL8111/8168/8411 PCI Express Gigabit Ethernet Controller (rev 15)
"""


class TestMeminfoParsing(unittest.TestCase):
    def test_parses_total_ram(self):
        self.assertEqual(detect.parse_meminfo(MEMINFO_SAMPLE), 16384000 * 1024)

    def test_missing_returns_none(self):
        self.assertIsNone(detect.parse_meminfo("MemFree: 100 kB\n"))


class TestCpuinfoParsing(unittest.TestCase):
    def test_name_and_physical_cores(self):
        name, physical = detect.parse_cpuinfo(CPUINFO_SAMPLE)
        self.assertEqual(name, "Intel Core i5-10400 6-Core Processor")
        self.assertEqual(physical, 6)


class TestNvidiaSmiParsing(unittest.TestCase):
    def test_two_gpus_with_real_vram(self):
        gpus = detect.parse_nvidia_smi(NVIDIA_SMI_SAMPLE)
        self.assertEqual(len(gpus), 2)
        self.assertEqual(gpus[0]["name"], "NVIDIA GeForce GTX 1650")
        self.assertEqual(gpus[0]["vram_bytes"], 4096 * 1024 * 1024)
        self.assertEqual(gpus[1]["vram_bytes"], 12282 * 1024 * 1024)

    def test_empty_output(self):
        self.assertEqual(detect.parse_nvidia_smi(""), [])


class TestPowershellParsing(unittest.TestCase):
    def test_names_and_adapter_ram(self):
        gpus = detect.parse_powershell_video(POWERSHELL_SAMPLE)
        self.assertEqual(len(gpus), 2)
        self.assertEqual(gpus[0]["name"], "NVIDIA GeForce GTX 1650")
        self.assertEqual(gpus[0]["vram_bytes"], 4293918720)


class TestLspciParsing(unittest.TestCase):
    def test_finds_only_display_controllers(self):
        gpus = detect.parse_lspci(LSPCI_SAMPLE)
        self.assertEqual(len(gpus), 2)
        self.assertIn("GeForce GTX 1650", gpus[1]["name"])
        self.assertIsNone(gpus[1]["vram_bytes"])  # lspci não informa VRAM: honesto


class TestLiveDetectionOnThisMachine(unittest.TestCase):
    """A detecção real tem que funcionar na máquina que roda o teste."""

    def test_detect_system_shape(self):
        system = detect.detect_system()
        self.assertIn("ram_bytes", system)
        self.assertIn("cpu", system)
        self.assertIn("gpus", system)
        self.assertTrue(system["ram_bytes"] is None or system["ram_bytes"] > 0)
        self.assertTrue(system["cpu"]["logical_cores"] is None or system["cpu"]["logical_cores"] >= 1)


if __name__ == "__main__":
    unittest.main()
