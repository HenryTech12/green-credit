"""Download the IRENA Renewable Energy Statistics 2026 Excel extract.

The companion PDF (IRENA_DAT_RE_Statistics_2026.pdf) was supplied by the team and
copied unchanged into data/raw/irena/ (logged as a user upload).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.data.fetch import fetch, fetch_curl

URL = "https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2026/Jul/IRENA_Statistics_Extract_2026.xlsx"

if __name__ == "__main__":
    p = fetch(URL, "irena", "IRENA_Statistics_Extract_2026.xlsx") or fetch_curl(URL, "irena", "IRENA_Statistics_Extract_2026.xlsx", delay=1)
    print("ok" if p else "FAILED")
