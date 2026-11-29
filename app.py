"""Standalone launcher used by PyInstaller to build llm-fit.exe.

Not needed for the pip install (that uses the `llm-fit` console script);
it exists so PyInstaller has a plain script entry point.
"""

import sys

from llm_fit.cli import main

if __name__ == "__main__":
    sys.exit(main())
