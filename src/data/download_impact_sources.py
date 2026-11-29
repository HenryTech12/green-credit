"""Download the official reports used for data/assumptions/impact_parameters.csv.

FAO servers refuse the python-requests client but serve curl, so these use the
system curl with its own default User-Agent (no spoofing), honouring the
openknowledge.fao.org robots.txt Crawl-delay of 10 s.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.data.fetch import fetch, fetch_curl

SOURCES = {
    "fao_2011_global_food_losses_mb060e.pdf": "https://www.fao.org/4/mb060e/mb060e.pdf",
    "fao_sofa_2019_ca6030en.pdf": "https://openknowledge.fao.org/3/ca6030en/ca6030en.pdf",
    "unep_fao_2022_sustainable_food_cold_chains_cc0923en.pdf": "https://openknowledge.fao.org/3/cc0923en/cc0923en.pdf",
    "fao_gacsa_practice_brief_solar_irrigation.pdf": "https://www.fao.org/fileadmin/user_upload/gacsa/docs/GACSA_Practice_brief_SolarIrrigation_v5.pdf",
    "ipcc_2006_V2_1_Ch1_Introduction.pdf": "https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/2_Volume2/V2_1_Ch1_Introduction.pdf",
    "ipcc_2006_V2_2_Ch2_Stationary_Combustion.pdf": "https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/2_Volume2/V2_2_Ch2_Stationary_Combustion.pdf",
}

if __name__ == "__main__":
    for name, url in SOURCES.items():
        p = fetch(url, "impact_sources", name) if ("mb060e" in url or "ipcc" in url) else fetch_curl(url, "impact_sources", name)
        print(name, "ok" if p else "FAILED")
