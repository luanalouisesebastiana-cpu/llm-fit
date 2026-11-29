"""Verdict engine: given a hardware snapshot and a model + quantization,
decide whether it runs, where it runs (GPU / hybrid / CPU) and how fast,
in honest ranges.

The pocket rule (also in the README):
  needed = GGUF file size + runtime overhead (~10% of the file + ~0.6 GB
           for context/KV cache and the runner itself)
  usable VRAM = total VRAM * 0.95
  usable RAM  = total RAM - max(2 GB, 20% of RAM)   (the OS needs to live)

Speed bands are estimates from model size + placement + CPU cores,
calibrated to typical llama.cpp / Ollama numbers on consumer hardware.
They are ranges, not benchmarks.
"""

GB = 1_000_000_000

VERDICT_RUNS_WELL = "roda bem"
VERDICT_TIGHT = "no limite"
VERDICT_SLOW = "arrastando"
VERDICT_NO = "não roda"

_VERDICT_RANK = {
    VERDICT_NO: 0,
    VERDICT_SLOW: 1,
    VERDICT_TIGHT: 2,
    VERDICT_RUNS_WELL: 3,
}


def usable_ram_bytes(total_ram_bytes):
    if not total_ram_bytes:
        return 0
    reserve = max(2 * GB, int(total_ram_bytes * 0.20))
    return max(0, total_ram_bytes - reserve)


def usable_vram_bytes(total_vram_bytes):
    if not total_vram_bytes:
        return 0
    return int(total_vram_bytes * 0.95)


def needed_bytes(size_gb):
    """Memory a model actually needs: file + ~10% + 0.6 GB runtime/KV."""
    size = size_gb * GB
    return int(size * 1.10 + 0.6 * GB)


def _gpu_speed_band(params_b):
    """tok/s range for full-GPU inference on a typical consumer GPU."""
    if params_b <= 2:
        return (70, 140)
    if params_b <= 4:
        return (55, 110)
    if params_b <= 10:
        return (35, 75)
    if params_b <= 15:
        return (22, 45)
    if params_b <= 35:
        return (11, 24)
    return (4, 10)


def _cpu_speed_band(params_b, cores):
    """tok/s range for CPU-only inference (llama.cpp, Q4-class quants)."""
    if params_b <= 2:
        base = (18, 40)
    elif params_b <= 4:
        base = (12, 28)
    elif params_b <= 10:
        base = (6, 14)
    elif params_b <= 15:
        base = (4, 9)
    elif params_b <= 35:
        base = (1.5, 4)
    else:
        base = (0.5, 1.5)
    # core scaling: reference point is 8 logical cores
    factor = 1.0
    if cores:
        if cores <= 4:
            factor = 0.7
        elif cores >= 16:
            factor = 1.3
        elif cores >= 12:
            factor = 1.15
    return (round(base[0] * factor, 1), round(base[1] * factor, 1))


def evaluate_model(model, quant, system):
    """Evaluate one model at one quantization against a system snapshot.

    `system` is a detect_system()-shaped dict. Returns a result dict.
    """
    size_gb = model["sizes_gb"][quant]
    need = needed_bytes(size_gb)
    ram_total = system.get("ram_bytes") or 0
    vram_total = system.get("best_vram_bytes") or 0
    ram_usable = usable_ram_bytes(ram_total)
    vram_usable = usable_vram_bytes(vram_total)
    cores = (system.get("cpu") or {}).get("logical_cores") or 8
    params_b = model["params_b"]

    placement = None
    speed = None
    headroom = None

    if vram_usable and need <= vram_usable:
        placement = "GPU"
        speed = _gpu_speed_band(params_b)
        headroom = (vram_usable - need) / vram_usable
    elif ram_usable and need <= ram_usable:
        # Hybrid when a real GPU exists but the model only partly fits:
        # some layers spill to RAM. Pure CPU when there is no usable VRAM.
        if vram_total >= 2 * GB and need > vram_usable:
            placement = "GPU+CPU (híbrido)"
            lo, hi = _cpu_speed_band(params_b, cores)
            glo, ghi = _gpu_speed_band(params_b)
            speed = (round((lo + glo) / 2, 1), round((hi + ghi) / 2, 1))
        else:
            placement = "CPU"
            speed = _cpu_speed_band(params_b, cores)
        headroom = (ram_usable - need) / ram_usable

    if placement is None:
        verdict = VERDICT_NO
        missing_gb = (need - max(ram_usable, vram_usable)) / GB
        reason = (
            "precisa de ~{:.1f} GB livres; faltam ~{:.1f} GB na melhor "
            "memória disponível".format(need / GB, missing_gb)
        )
    else:
        mid_speed = (speed[0] + speed[1]) / 2
        if mid_speed < 5:
            verdict = VERDICT_SLOW
        elif headroom is not None and headroom < 0.15:
            verdict = VERDICT_TIGHT
        elif placement == "CPU" and mid_speed < 10:
            verdict = VERDICT_TIGHT
        else:
            verdict = VERDICT_RUNS_WELL
        reason = "{} · ~{}–{} tok/s estimados".format(placement, speed[0], speed[1])

    return {
        "model": model["name"],
        "family": model["family"],
        "params_b": params_b,
        "quant": quant,
        "size_gb": size_gb,
        "needed_gb": round(need / GB, 2),
        "placement": placement,
        "speed_tok_s": list(speed) if speed else None,
        "verdict": verdict,
        "reason": reason,
        "ollama_run": "ollama run {}".format(model["ollama"]) if placement else None,
    }


def evaluate_system(system, models, quant="Q4_K_M"):
    """Evaluate the whole catalog at one quantization. Returns (results, best)."""
    results = [evaluate_model(m, quant, system) for m in models]
    runnable = [r for r in results if r["verdict"] != VERDICT_NO]
    best = None
    if runnable:
        def score(r):
            mid = (r["speed_tok_s"][0] + r["speed_tok_s"][1]) / 2
            return (_VERDICT_RANK[r["verdict"]], r["params_b"], mid)

        best = max(runnable, key=score)
    return results, best
