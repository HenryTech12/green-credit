"""Download IMF Financial Access Survey (IMF.STA:FAS 9.0.0), one SDMX 2.1 request per country."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.data.fetch import fetch
from src.data.africa import AFRICA_ISO3

STRUCT = "https://api.imf.org/external/sdmx/2.1/dataflow/IMF.STA/FAS/9.0.0?references=all"
DATA = "https://api.imf.org/external/sdmx/2.1/data/IMF.STA,FAS,9.0.0/{iso}......"

if __name__ == "__main__":
    fetch(STRUCT, "imf_fas", "structure_FAS_9.0.0.xml")
    for iso in AFRICA_ISO3:
        p = fetch(DATA.format(iso=iso), "imf_fas", f"FAS_{iso}.xml")
        print(iso, "ok" if p else "FAILED/none", p.stat().st_size if p else "")
