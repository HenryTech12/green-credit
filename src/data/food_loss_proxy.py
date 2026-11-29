"""Attach the official regional SDG 12.3.1a food loss % to each African country.

The UN SDG database publishes food loss percentage (AG_FLS_PCT) for regions
only. This file does NOT create country estimates: each country row carries
the published value of its UN M49 sub-region (and Sub-Saharan Africa where
applicable), with proxy=True. Region membership comes from the official
SDG GeoArea tree (data/raw/un_sdg/catalog_geoarea_tree.json).
"""
import json
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.data.process_un_sdg import M49_TO_ISO3


def membership() -> pd.DataFrame:
    tree = json.loads((ROOT / "data/raw/un_sdg/catalog_geoarea_tree.json").read_text())
    sdg = next(t for t in tree if t["geoAreaName"] == "World (total) by SDG regions")
    rows = []

    def walk(node, path):
        if node["type"] == "Country":
            code = str(node["geoAreaCode"])
            if code in M49_TO_ISO3:
                rows.append({"iso3": M49_TO_ISO3[code], "country": node["geoAreaName"],
                             "sdg_region": path[0][1], "sdg_region_code": path[0][0],
                             "subregion": path[-1][1], "subregion_code": path[-1][0]})
            return
        for c in node.get("children") or []:
            walk(c, path + [(str(node["geoAreaCode"]), node["geoAreaName"])] if node is not sdg else path + [])

    for region in sdg["children"]:
        for c in region.get("children") or []:
            walk(c, [(str(region["geoAreaCode"]), region["geoAreaName"])])
    m = pd.DataFrame(rows).drop_duplicates("iso3")
    return m


def main():
    m = membership()
    missing = set(M49_TO_ISO3.values()) - set(m.iso3)
    assert not missing, f"countries not found in SDG region tree: {missing}"
    fl = pd.read_csv(ROOT / "data/processed/un_sdg_12_3_1_africa.csv")
    fl = fl[(fl.series == "AG_FLS_PCT") & (fl["product"] == "ALP")]
    fl["geo_code_m49"] = fl.geo_code_m49.astype(str)
    out = []
    for level, col in [("subregion", "subregion_code"), ("sdg_region", "sdg_region_code")]:
        j = m.merge(fl[["geo_code_m49", "geo_name", "year", "value"]], left_on=col, right_on="geo_code_m49", how="left")
        j["proxy_level"] = level
        out.append(j)
    df = pd.concat(out, ignore_index=True)
    df = df.rename(columns={"geo_name": "proxy_area", "value": "food_loss_pct_regional"})
    df["proxy"] = True
    df["note"] = "Regional value (UN M49 area), not country data. Source: UN SDG AG_FLS_PCT, all products."
    df = df[["iso3", "country", "proxy_level", "proxy_area", "geo_code_m49", "year",
             "food_loss_pct_regional", "proxy", "note"]].sort_values(["iso3", "proxy_level", "year"])
    df.to_csv(ROOT / "data/processed/food_loss_regional_proxy.csv", index=False)
    print(m.groupby(["sdg_region", "subregion"]).size().to_string())
    nodata = df[df.food_loss_pct_regional.isna()].groupby("proxy_level").iso3.nunique()
    print("countries whose proxy area has no published value:", nodata.to_dict())


if __name__ == "__main__":
    main()
