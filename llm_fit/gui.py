"""Tkinter GUI for llm-fit.

All logic (detection + verdicts) lives in detect.py / engine.py and is
fully testable without a display. This module is only a thin view layer.
Tkinter is imported lazily inside launch_gui() so importing this module
never requires a display.
"""

from .catalog import get_models
from .detect import GB, detect_system
from .engine import evaluate_system


def _fmt_gb(nbytes):
    if not nbytes:
        return "não identificado"
    return "{:.1f} GB".format(nbytes / GB)


def launch_gui(quant="Q4_K_M"):
    import tkinter as tk
    from tkinter import ttk

    system = detect_system()
    results, best = evaluate_system(system, get_models(), quant=quant)

    root = tk.Tk()
    root.title("llm-fit — LLM Fit Checker")
    root.geometry("860x560")

    cpu = system.get("cpu") or {}
    gpu_txt = "não identificada"
    if system.get("gpus"):
        g = system["gpus"][0]
        gpu_txt = "{} · VRAM {}".format(g["name"], _fmt_gb(g.get("vram_bytes")))
    header = (
        "CPU: {} ({} núcleos)   RAM: {}   GPU: {}".format(
            cpu.get("name", "?"),
            cpu.get("logical_cores") or "?",
            _fmt_gb(system.get("ram_bytes")),
            gpu_txt,
        )
    )
    tk.Label(root, text=header, anchor="w", font=("TkDefaultFont", 10, "bold")).pack(
        fill="x", padx=10, pady=(10, 4)
    )

    if best:
        tk.Label(
            root,
            text="Melhor modelo pra sua máquina: {} — rode com: {}".format(
                best["model"], best["ollama_run"]
            ),
            anchor="w",
        ).pack(fill="x", padx=10, pady=(0, 8))

    frame = ttk.Frame(root)
    frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
    columns = ("modelo", "gguf", "veredito", "onde", "velocidade")
    tree = ttk.Treeview(frame, columns=columns, show="headings")
    for col, title, width in [
        ("modelo", "Modelo", 260),
        ("gguf", "GGUF (GB)", 90),
        ("veredito", "Veredito", 110),
        ("onde", "Onde roda", 170),
        ("velocidade", "Velocidade est.", 140),
    ]:
        tree.heading(col, text=title)
        tree.column(col, width=width)
    for r in results:
        tree.insert(
            "",
            "end",
            values=(
                r["model"],
                r["size_gb"],
                r["verdict"],
                r["placement"] or "—",
                (
                    "~{}–{} tok/s".format(r["speed_tok_s"][0], r["speed_tok_s"][1])
                    if r["speed_tok_s"]
                    else "—"
                ),
            ),
        )
    tree.pack(fill="both", expand=True)

    tk.Label(
        root,
        text="Velocidades são faixas estimadas, não benchmark. Quantização: {}".format(quant),
        anchor="w",
        fg="#666666",
    ).pack(fill="x", padx=10, pady=(0, 8))

    root.mainloop()
