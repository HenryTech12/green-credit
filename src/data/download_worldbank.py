"""Download World Bank indicators (Global Findex, Enterprise Surveys, WDI) via API v2.

Indicator codes were verified against the API catalogue
(data/raw/worldbank/catalog_source{28,13}_indicators.json and /v2/indicator/<code>).
Africa's 54 countries plus SSF (Sub-Saharan Africa), MEA and WLD aggregates.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.data.fetch import fetch
from src.data.africa import AFRICA_ISO3

INDICATORS = {
    28: {  # Global Findex database
        "account.t.d": "Account (% age 15+)",
        "account.t.d.1": "Account, female (% age 15+)",
        "account.t.d.9": "Account, rural (% age 15+)",
        "mobileaccount.t.d": "Mobile money account (% age 15+)",
        "mobileaccount.t.d.1": "Mobile money account, female (% age 15+)",
        "mobileaccount.t.d.9": "Mobile money account, rural (% age 15+)",
        "fin22a": "Borrowed from a formal bank or similar financial institution (% age 15+)",
        "fin22a.22a1.22g.d": "Borrowed from a formal FI or using a mobile money account (% age 15+)",
        "borrow.any.t.d": "Borrowed any money (% age 15+)",
        "fin22e": "Borrowed to start or operate a business (% age 15+)",
        "g20.any": "Made or received a digital payment (% age 15+)",
        "g20.made": "Made a digital payment (% age 15+)",
    },
    13: {  # Enterprise Surveys (country-level public indicators only)
        "IC.FRM.FIN.FIN12": "Percent of firms using banks to finance investments",
        "IC.FRM.FIN.FIN14": "Percent of firms with a bank loan/line of credit",
        "IC.FRM.FIN.FIN16": "Percent of firms identifying access to finance as a major constraint",
        "IC.FRM.FIN.FIN21": "Percent of firms whose recent loan application was rejected",
        "IC.FRM.FIN.FIN10": "Value of collateral needed for a loan (% of the loan amount)",
        "IC.FRM.FIN.FIN11": "Proportion of loans requiring collateral (%)",
        "IC.FRM.OBS.OBST1": "Percent of firms choosing access to finance as their biggest obstacle",
        "IC.FRM.INFRA.IN12": "Percent of firms identifying electricity as a major constraint",
        "IC.FRM.INFRA.IN4_C": "If there were outages, average losses due to electrical outages (% of annual sales)",
        "IC.FRM.INFRA.IN9": "Percent of firms owning or sharing a generator",
        "IC.FRM.INFRA.IN14": "Proportion of products lost to breakage or spoilage during shipping to domestic markets (%)",
    },
    2: {  # World Development Indicators
        "EG.ELC.ACCS.ZS": "Access to electricity (% of population)",
        "EG.ELC.ACCS.RU.ZS": "Access to electricity, rural (% of rural population)",
        "EG.FEC.RNEW.ZS": "Renewable energy consumption (% of total final energy consumption)",
        "NY.GDP.MKTP.CN": "GDP (current LCU)",
        "SP.POP.TOTL": "Population, total",
        "FB.AST.NPER.ZS": "Bank nonperforming loans to total gross loans (%)",
        "FR.INR.LEND": "Lending interest rate (%)",
        "PA.NUS.FCRF": "Official exchange rate (LCU per US$, period average)",
        "FR.INR.DPST": "Deposit interest rate (%)",
        "FR.INR.LNDP": "Interest rate spread (lending rate minus deposit rate, %)",
    },
}
SOURCE_DIR = {28: "worldbank_findex", 13: "worldbank_enterprise_surveys", 2: "worldbank_wdi"}
COUNTRIES = ";".join(AFRICA_ISO3 + ["SSF", "MEA", "WLD"])
URL = "https://api.worldbank.org/v2/country/{c}/indicator/{i}?source={s}&format=json&per_page=20000"

if __name__ == "__main__":
    for src, inds in INDICATORS.items():
        for code in inds:
            p = fetch(URL.format(c=COUNTRIES, i=code, s=src), SOURCE_DIR[src], f"{code}.json")
            print(src, code, "ok" if p else "FAILED")
