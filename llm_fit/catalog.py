"""Catalog of real open-source LLMs with real GGUF file sizes.

Sizes are the approximate on-disk sizes (GB, decimal) of the official /
community GGUF builds (llama.cpp quantization) for each quantization level.
They are the numbers that matter: an LLM "fits" if the file plus runtime
overhead fits in VRAM (GPU) or RAM (CPU).
"""

QUANTIZATIONS = ("Q4_K_M", "Q5_K_M", "Q8_0")

# bytes-per-parameter rule of thumb, for the README explanation:
#   Q4_K_M ~0.55, Q5_K_M ~0.66, Q8_0 ~1.02 (weights only, before overhead)

MODELS = [
    {
        "name": "Llama 3.2 1B",
        "params_b": 1.24,
        "ollama": "llama3.2:1b",
        "family": "Meta Llama",
        "sizes_gb": {"Q4_K_M": 0.81, "Q5_K_M": 0.92, "Q8_0": 1.32},
    },
    {
        "name": "Gemma 2 2B",
        "params_b": 2.61,
        "ollama": "gemma2:2b",
        "family": "Google Gemma",
        "sizes_gb": {"Q4_K_M": 1.71, "Q5_K_M": 1.98, "Q8_0": 2.78},
    },
    {
        "name": "Llama 3.2 3B",
        "params_b": 3.21,
        "ollama": "llama3.2:3b",
        "family": "Meta Llama",
        "sizes_gb": {"Q4_K_M": 2.02, "Q5_K_M": 2.32, "Q8_0": 3.42},
    },
    {
        "name": "Phi-3.5 Mini 3.8B",
        "params_b": 3.82,
        "ollama": "phi3.5:3.8b",
        "family": "Microsoft Phi",
        "sizes_gb": {"Q4_K_M": 2.39, "Q5_K_M": 2.75, "Q8_0": 4.15},
    },
    {
        "name": "Mistral 7B",
        "params_b": 7.25,
        "ollama": "mistral:7b",
        "family": "Mistral AI",
        "sizes_gb": {"Q4_K_M": 4.37, "Q5_K_M": 5.13, "Q8_0": 7.72},
    },
    {
        "name": "Qwen 2.5 7B",
        "params_b": 7.62,
        "ollama": "qwen2.5:7b",
        "family": "Alibaba Qwen",
        "sizes_gb": {"Q4_K_M": 4.68, "Q5_K_M": 5.44, "Q8_0": 8.10},
    },
    {
        "name": "DeepSeek-R1 7B (distill)",
        "params_b": 7.62,
        "ollama": "deepseek-r1:7b",
        "family": "DeepSeek",
        "sizes_gb": {"Q4_K_M": 4.68, "Q5_K_M": 5.44, "Q8_0": 8.10},
    },
    {
        "name": "Llama 3.1 8B",
        "params_b": 8.03,
        "ollama": "llama3.1:8b",
        "family": "Meta Llama",
        "sizes_gb": {"Q4_K_M": 4.92, "Q5_K_M": 5.73, "Q8_0": 8.54},
    },
    {
        "name": "Gemma 2 9B",
        "params_b": 9.24,
        "ollama": "gemma2:9b",
        "family": "Google Gemma",
        "sizes_gb": {"Q4_K_M": 5.79, "Q5_K_M": 6.70, "Q8_0": 10.18},
    },
    {
        "name": "Mistral Nemo 12B",
        "params_b": 12.25,
        "ollama": "mistral-nemo:12b",
        "family": "Mistral AI",
        "sizes_gb": {"Q4_K_M": 7.08, "Q5_K_M": 8.41, "Q8_0": 13.06},
    },
    {
        "name": "Qwen 2.5 14B",
        "params_b": 14.77,
        "ollama": "qwen2.5:14b",
        "family": "Alibaba Qwen",
        "sizes_gb": {"Q4_K_M": 8.99, "Q5_K_M": 10.51, "Q8_0": 15.70},
    },
    {
        "name": "DeepSeek-R1 14B (distill)",
        "params_b": 14.77,
        "ollama": "deepseek-r1:14b",
        "family": "DeepSeek",
        "sizes_gb": {"Q4_K_M": 8.99, "Q5_K_M": 10.51, "Q8_0": 15.70},
    },
    {
        "name": "Phi-4 14B",
        "params_b": 14.66,
        "ollama": "phi4:14b",
        "family": "Microsoft Phi",
        "sizes_gb": {"Q4_K_M": 9.11, "Q5_K_M": 10.62, "Q8_0": 15.83},
    },
    {
        "name": "Gemma 2 27B",
        "params_b": 27.23,
        "ollama": "gemma2:27b",
        "family": "Google Gemma",
        "sizes_gb": {"Q4_K_M": 16.24, "Q5_K_M": 19.11, "Q8_0": 29.47},
    },
    {
        "name": "Qwen 2.5 32B",
        "params_b": 32.76,
        "ollama": "qwen2.5:32b",
        "family": "Alibaba Qwen",
        "sizes_gb": {"Q4_K_M": 19.85, "Q5_K_M": 23.22, "Q8_0": 34.84},
    },
    {
        "name": "DeepSeek-R1 32B (distill)",
        "params_b": 32.76,
        "ollama": "deepseek-r1:32b",
        "family": "DeepSeek",
        "sizes_gb": {"Q4_K_M": 19.85, "Q5_K_M": 23.22, "Q8_0": 34.84},
    },
    {
        "name": "Mixtral 8x7B (MoE 46.7B)",
        "params_b": 46.70,
        "ollama": "mixtral:8x7b",
        "family": "Mistral AI",
        "sizes_gb": {"Q4_K_M": 26.44, "Q5_K_M": 31.24, "Q8_0": 49.32},
    },
    {
        "name": "Llama 3.1 70B",
        "params_b": 70.55,
        "ollama": "llama3.1:70b",
        "family": "Meta Llama",
        "sizes_gb": {"Q4_K_M": 40.53, "Q5_K_M": 47.41, "Q8_0": 74.98},
    },
    {
        "name": "DeepSeek-R1 70B (distill)",
        "params_b": 70.55,
        "ollama": "deepseek-r1:70b",
        "family": "DeepSeek",
        "sizes_gb": {"Q4_K_M": 40.53, "Q5_K_M": 47.41, "Q8_0": 74.98},
    },
    {
        "name": "Qwen 2.5 72B",
        "params_b": 72.71,
        "ollama": "qwen2.5:72b",
        "family": "Alibaba Qwen",
        "sizes_gb": {"Q4_K_M": 47.42, "Q5_K_M": 54.85, "Q8_0": 81.10},
    },
]


def get_models():
    """Return the catalog as a list of plain dicts (defensive copies)."""
    return [
        {**m, "sizes_gb": dict(m["sizes_gb"])} for m in MODELS
    ]
