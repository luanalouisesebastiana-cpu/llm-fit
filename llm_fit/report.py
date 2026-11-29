"""Plain-text terminal report. Standard library only; ANSI colors are
optional and auto-disabled when output is not a TTY or NO_COLOR is set."""

import os
import sys

from .engine import (
    VERDICT_NO,
    VERDICT_RUNS_WELL,
    VERDICT_SLOW,
    VERDICT_TIGHT,
)

GB = 1_000_000_000

_COLORS = {
    VERDICT_RUNS_WELL: "\033[32m",
    VERDICT_TIGHT: "\033[33m",
    VERDICT_SLOW: "\033[35m",
    VERDICT_NO: "\033[31m",
}
_RESET = "\033[0m"
_BOLD = "\033[1m"


def _use_color(no_color_flag):
    if no_color_flag:
        return False
    if os.environ.get("NO_COLOR"):
        return False
    return sys.stdout.isatty()


def _fmt_gb(nbytes):
    if not nbytes:
        return "não identificado"
    return "{:.1f} GB".format(nbytes / GB)


def _paint(text, verdict, color):
    if not color:
        return text
    return "{}{}{}".format(_COLORS.get(verdict, ""), text, _RESET)


def render_report(system, results, best, quant, no_color=False):
    color = _use_color(no_color)
    bold = _BOLD if color else ""
    reset = _RESET if color else ""
    lines = []
    lines.append("=" * 68)
    lines.append("{}llm-fit — LLM Fit Checker{}".format(bold, reset))
    lines.append("Sua máquina aguenta qual modelo de IA open-source?")
    lines.append("=" * 68)
    lines.append("")
    lines.append("HARDWARE DETECTADO")
    lines.append("  Sistema : {} {}".format(system.get("os", "?"), system.get("os_release", "")))
    cpu = system.get("cpu") or {}
    cores_txt = "{} núcleos lógicos".format(cpu.get("logical_cores") or "?")
    if cpu.get("physical_cores"):
        cores_txt += " ({} físicos)".format(cpu["physical_cores"])
    lines.append("  CPU     : {} · {}".format(cpu.get("name", "?"), cores_txt))
    lines.append("  RAM     : {}".format(_fmt_gb(system.get("ram_bytes"))))
    gpus = system.get("gpus") or []
    if gpus:
        for gpu in gpus:
            vram = _fmt_gb(gpu.get("vram_bytes"))
            lines.append("  GPU     : {} · VRAM {}".format(gpu["name"], vram))
    else:
        lines.append("  GPU     : não identificada (conta feita só com CPU/RAM)")
    lines.append("")
    lines.append("VEREDITOS (quantização {})".format(quant))
    lines.append(
        "  {:<28} {:>7}  {:<10} {:<22} {}".format(
            "MODELO", "GGUF", "VEREDITO", "ONDE RODA", "VELOCIDADE EST."
        )
    )
    lines.append("  " + "-" * 64)
    for r in results:
        verdict = _paint("{:<10}".format(r["verdict"]), r["verdict"], color)
        lines.append(
            "  {:<28} {:>6.1f}G  {} {:<22} {}".format(
                r["model"][:28],
                r["size_gb"],
                verdict,
                r["placement"] or "—",
                (
                    "~{}–{} tok/s".format(r["speed_tok_s"][0], r["speed_tok_s"][1])
                    if r["speed_tok_s"]
                    else "—"
                ),
            )
        )
    lines.append("")
    if best:
        lines.append("MELHOR MODELO PRA SUA MÁQUINA")
        lines.append(
            "  {} {} — {} ({})".format(
                bold, best["model"], best["verdict"], best["reason"]
            )
        )
        lines.append("  Rode com:  {}".format(best["ollama_run"]))
    else:
        lines.append("Nenhum modelo do catálogo roda nesta máquina com folga.")
    lines.append("")
    lines.append(
        "Nota: velocidades são faixas estimadas (llama.cpp/Ollama em hardware"
    )
    lines.append("de consumo), não benchmark. VRAM de GPU não-NVIDIA no Windows")
    lines.append("pode vir incompleta — confira com --json o campo 'source'.")
    return "\n".join(lines)
