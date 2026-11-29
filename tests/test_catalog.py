import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_fit.catalog import QUANTIZATIONS, get_models  # noqa: E402


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.models = get_models()

    def test_catalog_size(self):
        self.assertGreaterEqual(len(self.models), 19)

    def test_every_model_has_all_quants(self):
        for m in self.models:
            for q in QUANTIZATIONS:
                self.assertIn(q, m["sizes_gb"], m["name"])
                self.assertGreater(m["sizes_gb"][q], 0, m["name"])

    def test_sizes_increase_with_quant_precision(self):
        for m in self.models:
            s = m["sizes_gb"]
            self.assertLess(s["Q4_K_M"], s["Q5_K_M"], m["name"])
            self.assertLess(s["Q5_K_M"], s["Q8_0"], m["name"])

    def test_size_matches_params_rule_of_thumb(self):
        # GGUF Q4_K_M fica em torno de 0.5-0.65 GB por bilhão de parâmetros
        for m in self.models:
            ratio = m["sizes_gb"]["Q4_K_M"] / m["params_b"]
            self.assertGreater(ratio, 0.45, m["name"])
            self.assertLess(ratio, 0.75, m["name"])

    def test_ollama_tags_present_and_unique(self):
        tags = [m["ollama"] for m in self.models]
        self.assertTrue(all(tags))
        self.assertEqual(len(tags), len(set(tags)))

    def test_known_anchor_sizes(self):
        by_name = {m["name"]: m for m in self.models}
        # Llama 3.1 8B Q4_K_M real ≈ 4.9 GB; Gemma 2 27B Q4_K_M real ≈ 16.2 GB
        self.assertAlmostEqual(by_name["Llama 3.1 8B"]["sizes_gb"]["Q4_K_M"], 4.92, delta=0.3)
        self.assertAlmostEqual(by_name["Gemma 2 27B"]["sizes_gb"]["Q4_K_M"], 16.24, delta=0.5)


if __name__ == "__main__":
    unittest.main()
