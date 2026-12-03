"""Compatibility entry point for the original dataset preparation command."""
from pathlib import Path
import runpy


if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("prepare-dataset.py")), run_name="__main__")
