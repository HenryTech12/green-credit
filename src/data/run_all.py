"""Reproduce data/processed/ from data/raw/ (and optionally re-download).

    python -m src.data.run_all            # process existing raw files
    python -m src.data.run_all --download # re-download missing raw files first
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.data.fetch import write_checksums

DOWNLOAD = ["download_imf_fas", "download_worldbank", "download_un_sdg", "download_impact_sources", "download_irena"]
PROCESS = ["process_imf_fas", "process_worldbank", "process_un_sdg", "process_irena", "food_loss_proxy",
           "build_indicators", "headline_facts"]

if __name__ == "__main__":
    steps = (DOWNLOAD if "--download" in sys.argv else []) + PROCESS
    for s in steps:
        print(f"--> {s}")
        subprocess.run([sys.executable, str(ROOT / "src" / "data" / f"{s}.py")], check=True)
    if "--download" in sys.argv:
        print("wrote", write_checksums())
