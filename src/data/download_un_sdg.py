"""Download SDG 12.3.1 series from the UN SDG Global Database API.

Series codes verified against /v1/sdg/Series/List (release 2026.Q3.G.01):
AG_FLS_PCT (Food loss percentage), AG_FLS_INDEX (Global food loss index),
AG_FOOD_WST (Food waste, tonnes), AG_FOOD_WST_PC (Food waste per capita, kg).
All geographic areas are downloaded; Africa is filtered in processing.
"""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.data.fetch import fetch

SERIES = ["AG_FLS_PCT", "AG_FLS_INDEX", "AG_FOOD_WST", "AG_FOOD_WST_PC"]
URL = "https://unstats.un.org/sdgapi/v1/sdg/Series/Data?seriesCode={s}&pageSize=100000&page=1"

if __name__ == "__main__":
    fetch("https://unstats.un.org/sdgapi/v1/sdg/Series/List?allreleases=false", "un_sdg", "catalog_series_list.json")
    fetch("https://unstats.un.org/sdgapi/v1/sdg/GeoArea/List", "un_sdg", "catalog_geoarea_list.json")
    fetch("https://unstats.un.org/sdgapi/v1/sdg/GeoArea/Tree", "un_sdg", "catalog_geoarea_tree.json")
    for s in SERIES:
        p = fetch(URL.format(s=s), "un_sdg", f"{s}.json", timeout=300)
        if p:
            j = json.loads(p.read_text())
            print(s, "totalElements", j.get("totalElements"), "pages", j.get("totalPages"), "rows", len(j.get("data", [])))
        else:
            print(s, "FAILED")
