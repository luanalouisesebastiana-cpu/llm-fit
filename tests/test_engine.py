import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_fit import engine  # noqa: E402

GB = 1_000_000_000


def make_system(ram_gb, vram_gb, cores=8):
    return {
        "os": "TestOS",
        "os_release": "1",
        "python": "3.11",
        "ram_bytes": int(ram_gb * GB) if ram_gb else None,
        "cpu": {"name": "Test CPU", "physical_cores": cores // 2, "logical_cores": cores},
        "gpus": (
            [{"name": "Test GPU", "vram_bytes": int(vram_gb * GB), "source": "test"}]
            if vram_gb
            else []
        ),
        "best_vram_bytes": int(vram_gb * GB) if vram_gb else None,
    }


def model(params_b, size_q4):
    return {
        "name": "Fake {}B".format(params_b),
        "params_b": params_b,
        "ollama": "fake:{}b".format(params_b),
        "family": "Fake",
        "sizes_gb": {"Q4_K_M": size_q4, "Q5_K_M": size_q4 * 1.17, "Q8_0": size_q4 * 1.73},
    }


class TestWeakMachine(unittest.TestCase):
    """Notebook fraco: 8 GB RAM, sem GPU."""

    def setUp(self):
        self.system = make_system(ram_gb=8, vram_gb=0, cores=4)

    def test_small_model_runs_on_cpu(self):
        r = engine.evaluate_model(model(3.21, 2.02), "Q4_K_M", self.system)
        self.assertEqual(r["placement"], "CPU")
        self.assertIn(r["verdict"], (engine.VERDICT_RUNS_WELL, engine.VERDICT_TIGHT))
        self.assertEqual(r["ollama_run"], "ollama run fake:3.21b")

    def test_70b_does_not_run(self):
        r = engine.evaluate_model(model(70.55, 40.53), "Q4_K_M", self.system)
        self.assertEqual(r["verdict"], engine.VERDICT_NO)
        self.assertIsNone(r["placement"])
        self.assertIsNone(r["ollama_run"])

    def test_8b_does_not_fit_8gb_ram(self):
        # 4.92 GB file + overhead > usable RAM of an 8 GB machine (~6.4 GB - reserve)
        r = engine.evaluate_model(model(8.03, 4.92), "Q4_K_M", self.system)
        self.assertEqual(r["verdict"], engine.VERDICT_NO)


class TestEntryLevelPC(unittest.TestCase):
    """Máquina genérica intermediária (fixture sintética): 12 GB RAM, 2 GB VRAM."""

    def setUp(self):
        self.system = make_system(ram_gb=12, vram_gb=2, cores=8)

    def test_8b_runs_hybrid_or_cpu_not_gpu(self):
        r = engine.evaluate_model(model(8.03, 4.92), "Q4_K_M", self.system)
        self.assertNotEqual(r["verdict"], engine.VERDICT_NO)
        self.assertNotEqual(r["placement"], "GPU")  # 4 GB VRAM não cabe um 8B Q4

    def test_3b_runs_well_off_gpu(self):
        r = engine.evaluate_model(model(3.21, 2.02), "Q4_K_M", self.system)
        self.assertNotEqual(r["placement"], "GPU")  # 2 GB VRAM não comporta o 3B com folga
        self.assertEqual(r["verdict"], engine.VERDICT_RUNS_WELL)

    def test_27b_does_not_run(self):
        r = engine.evaluate_model(model(27.23, 16.24), "Q4_K_M", self.system)
        self.assertEqual(r["verdict"], engine.VERDICT_NO)


class TestStrongMachine(unittest.TestCase):
    """Workstation: 64 GB RAM, GPU 24 GB VRAM."""

    def setUp(self):
        self.system = make_system(ram_gb=64, vram_gb=24, cores=16)

    def test_32b_fits_gpu_but_tight_on_24gb(self):
        # Verdade do mundo real: 32B Q4_K_M (~19,9 GB) + overhead numa placa
        # de 24 GB cabe na GPU, mas sem folga -> "no limite", não "roda bem".
        r = engine.evaluate_model(model(32.76, 19.85), "Q4_K_M", self.system)
        self.assertEqual(r["placement"], "GPU")
        self.assertEqual(r["verdict"], engine.VERDICT_TIGHT)

    def test_70b_q4_runs_on_ram_hybrid(self):
        r = engine.evaluate_model(model(70.55, 40.53), "Q4_K_M", self.system)
        self.assertNotEqual(r["verdict"], engine.VERDICT_NO)
        self.assertIn("híbrido", r["placement"])

    def test_70b_q8_does_not_run(self):
        r = engine.evaluate_model(model(70.55, 74.98), "Q8_0", self.system)
        self.assertEqual(r["verdict"], engine.VERDICT_NO)

    def test_best_model_is_the_biggest_that_runs_well(self):
        from llm_fit.catalog import get_models

        results, best = engine.evaluate_system(
            self.system, get_models(), quant="Q4_K_M"
        )
        self.assertIsNotNone(best)
        self.assertEqual(best["verdict"], engine.VERDICT_RUNS_WELL)
        self.assertGreaterEqual(best["params_b"], 27)


class TestMemoryMath(unittest.TestCase):
    def test_usable_ram_reserves_for_os(self):
        self.assertEqual(engine.usable_ram_bytes(16 * GB), 16 * GB - int(16 * GB * 0.2))
        self.assertEqual(engine.usable_ram_bytes(8 * GB), 8 * GB - 2 * GB)

    def test_needed_includes_overhead(self):
        need = engine.needed_bytes(10.0)
        self.assertGreater(need, 10 * GB)
        self.assertAlmostEqual(need / GB, 11.6, places=1)


if __name__ == "__main__":
    unittest.main()
