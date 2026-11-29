"""Command-line entry point for llm-fit."""

import argparse
import json
import sys

from . import __version__
from .catalog import QUANTIZATIONS, get_models
from .detect import GB, detect_system
from .engine import evaluate_system
from .report import render_report


def build_parser():
    parser = argparse.ArgumentParser(
        prog="llm-fit",
        description=(
            "Detecta o hardware real da máquina e diz quais modelos de IA "
            "open-source rodam nela (GPU, CPU ou nem rodam)."
        ),
    )
    parser.add_argument("--json", action="store_true", help="saída em JSON")
    parser.add_argument(
        "--gui", action="store_true", help="abre a interface gráfica (Tkinter)"
    )
    parser.add_argument(
        "--quant",
        default="Q4_K_M",
        choices=list(QUANTIZATIONS),
        help="quantização avaliada (padrão: Q4_K_M)",
    )
    parser.add_argument(
        "--ram-gb",
        type=float,
        default=None,
        help="simula outro total de RAM (GB), sem mudar a detecção real",
    )
    parser.add_argument(
        "--vram-gb",
        type=float,
        default=None,
        help="simula outro total de VRAM (GB) — 'e se minha placa fosse outra?'",
    )
    parser.add_argument(
        "--no-color", action="store_true", help="desliga as cores ANSI"
    )
    parser.add_argument(
        "--version", action="version", version="llm-fit {}".format(__version__)
    )
    return parser


def apply_overrides(system, args):
    """Optional what-if simulation overrides on top of real detection."""
    if args.ram_gb is not None:
        system["ram_bytes"] = int(args.ram_gb * GB)
        system["simulated"] = True
    if args.vram_gb is not None:
        system["best_vram_bytes"] = int(args.vram_gb * GB)
        system["simulated"] = True
    return system


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.gui:
        from .gui import launch_gui

        launch_gui(quant=args.quant)
        return 0

    system = apply_overrides(detect_system(), args)
    results, best = evaluate_system(system, get_models(), quant=args.quant)

    if args.json:
        payload = {
            "llm_fit_version": __version__,
            "system": system,
            "quant": args.quant,
            "results": results,
            "best": best,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(render_report(system, results, best, args.quant, no_color=args.no_color))
    return 0


if __name__ == "__main__":
    sys.exit(main())
