# Data

All real data comes from official, publicly accessible APIs or official reports.
Nothing was filled, interpolated or imputed. Gaps are kept as missing and
listed below.

* `raw/<source>/`: downloads saved byte for byte, never edited.
* `raw/download_log.csv`: every request, failures included (UTC time, URL, HTTP status, bytes, SHA-256).
* `raw/SHA256SUMS`: checksums of every raw file (`cd data/raw && sha256sum -c SHA256SUMS`).
* `processed/`: tidy CSVs rebuilt from `raw/` by `python -m src.data.run_all`.
* `assumptions/impact_parameters.csv`: impact figures, each with citation, page/table, URL and local copy.
* Synthetic data (Phase 3) will be named `synthetic_*` and labelled **SYNTHETIC – illustrative only**.

Scope: the 54 African countries in `src/data/africa.py` (ISO3). All downloads were made on **2026-11-29**.

## Processed files

| File | Contents |
|---|---|
| `imf_fas_africa_long.csv` | All FAS observations for the 54 countries, one row per series and year. Rows with a `status` but no value are kept with `value` = NaN. |
| `imf_fas_africa_selected.csv` | The same, filtered to FA22, FA18, FA57, FA5, FA67, FA63, OUTL, LOANACC and FA21 |
| `worldbank_africa_long.csv` | Findex, Enterprise Surveys and WDI indicators, 54 countries plus SSF/MEA/WLD aggregates. API nulls kept as NaN. |
| `un_sdg_12_3_1_africa.csv` | SDG 12.3.1 food loss (regions only) and food waste (countries and regions) |
| `key_indicators_long.csv` | One fixed definition per indicator (see `src/data/build_indicators.py`), ready for charts. The `flag` column holds `series_break`, `suspect_value` or `possible_break`; values are never changed. |
| `latest_values.csv` | Latest value per country and indicator, with `stale` = True for FAS SME values before 2020 and Enterprise Survey years before 2015 |
| `imf_fas_missing_obs.csv` | Every FAS observation with no value: `status_only` (218) and `empty_obs` (15,464 placeholders with no value and no status) |
| `food_loss_regional_proxy.csv` | Each country with the **regional** SDG food loss % of its UN M49 sub-region, `proxy=True`. Not country data. |
| `headline_facts.csv` | The headline numbers used in the pitch, each with one definition, years and exclusions |
| `irena_africa_energy.csv` | IRENA electricity generation shares and off-grid capacity, 54 countries |
| `coverage_summary.csv` | Coverage per indicator: countries, years and the list of missing countries |

Every known data problem and how we handle it is listed in **`assumptions/known_data_issues.csv`**.

---

## 1. IMF Financial Access Survey (FAS)

* **Dataflow:** `IMF.STA:FAS` version 9.0.0 (uses DSD `IMF.STA:DSD_FAS` 10.0.0). Dataset `UPDATE_DATE` 2026-11-28.
* **URLs:** structure `https://api.imf.org/external/sdmx/2.1/dataflow/IMF.STA/FAS/9.0.0?references=all`; data `https://api.imf.org/external/sdmx/2.1/data/IMF.STA,FAS,9.0.0/{ISO3}......`, one request per country.
* **Licence / terms:** the files carry no licence value (the `LICENSE` attribute is empty). Use falls under the IMF's general Copyright and Usage terms (https://www.imf.org/external/terms.htm). We did not re-check that page in this session. The dataset is marked `ACCESS_SHARING_LEVEL="PUBLIC_OPEN"`.
* **Citation:** International Monetary Fund (2026). *Financial Access Survey (FAS)*, dataflow IMF.STA:FAS 9.0.0. Retrieved 2026-11-29 from api.imf.org.
* **Codes checked against `CL_FAS_INDICATOR` (v4.1.0) in the structure file:** FA22 Branches excluding headquarters; FA18 ATMs; FA57 Registered mobile money agent outlets; FA5 Active mobile money agent outlets; FA67 Registered mobile money accounts; FA63 Active mobile money accounts; OUTL Outstanding loans; LOANACC Loan accounts; FA21 Borrowers. The SME counterparty code is **`SMES`** (CL_SECTOR "Small and medium enterprises (SMEs)"). Branches use sector `COMBANK` (commercial banks).
* **Dimensions:** COUNTRY.INDICATOR.SECTOR.COUNTERPARTY_SECTOR.SEX.TYPE_OF_TRANSFORMATION.FREQUENCY. Units (`TYPE_OF_TRANSFORMATION`): NUM, PHTADLT_NUM (per 100,000 adults), PTADLT_NUM (per 1,000 adults), PTKM2_NUM, POGDP (% of GDP), XDC (domestic currency), PONFC (% of non-financial corporation loan accounts or borrowers).
* **Scale (correction to the original brief):** SME loans in XDC carry `SCALE=6`, but **`OBS_VALUE` is already in full domestic-currency units, not millions.** Dividing the XDC value by WDI GDP (current LCU) reproduces FAS's own % of GDP series with no 10⁶ factor in 309 of 309 country-years. `build_indicators.py` re-checks this on every run and stops if it fails. Never multiply by 10^SCALE. The series is named `fas_sme_loans_combank_xdc`.
* **Coverage:** 52 of 54 countries have data, 2004–2025.
* **Missing data and known issues:**
  * **Eritrea (ERI) and Somalia (SOM): no series at all.** The responses contain zero series.
  * **STATUS-only observations:** 218 of the selected observations have a `STATUS` but no `OBS_VALUE` (e.g. `N/D`, `NA`, or notes such as `/temp removed 233682` and `849.24025 - Removed - Temp`). These are **missing**, and the numbers inside STATUS notes are never used. A further **15,464** observations are empty placeholders (a year with no value and no status). All are listed in `processed/imf_fas_missing_obs.csv`.
  * **Nigeria, registered agents (FA57 NUM):** 129,154 (2020) → 10,297,655 (2021) → 22,883,322 (2022). This is almost certainly a definition change. Flagged `series_break` in 2021, and excluded from headline facts and trend lines across 2020–2021.
  * **Kenya, agents 2025:** active (FA5) = registered (FA57) = 473,536. Up to 2024 they differ (e.g. 381,116 vs 395,366). The 2025 active figure is probably a copy of the registered one. Flagged `suspect_value`, so active-vs-registered comparisons use Kenya 2024.
  * **Nigeria, active agents (FA5):** reported only from 2021, entirely under the new definition (3.56M in 2021 → 17.8M in 2023, i.e. 13,368 per 100,000 adults). Flagged `suspect_value` for 2021–2023 and excluded from cross-country agent comparisons.
  * **Kenya, SME loans % of GDP:** the latest value is 2011 (0.06%), so it is stale. Several other countries' latest SME values are also old (CAF 2017, AGO 2018, SDN 2013).
  * SME lending series (OUTL, LOANACC, FA21 with `SMES`) cover only **27–30 countries**. Values before 2020 are marked `stale` in `latest_values.csv`. For SME loans % of GDP that is KEN 2011, SDN 2013, CAF 2017 and AGO 2018. Current-state charts use only 2020+ values (23 countries) and list the excluded ones.
  * **Automatic break check:** 222 observations change more than 5× from the previous reported year and are flagged `possible_break`. Most are early mobile-money rollout years. Some look like reporting problems, e.g. Congo's active agents (23,336 in 2019 → 52 in 2022) and active accounts (826,778 in 2021 → 15,471 in 2022), and Seychelles' active accounts in 2024. A drop from a positive value to exactly 0 is also flagged, e.g. Zimbabwe's active and registered agents, which are 0 in 2020–2023 after 59,219 active agents in 2019. Review a flagged country-year before using it.

## 2. World Bank Global Findex (source 28)

* **URL:** `https://api.worldbank.org/v2/country/{54 ISO3;SSF;MEA;WLD}/indicator/{code}?source=28&format=json&per_page=20000`
* **Catalogue check:** `raw/worldbank/catalog_source28_indicators.json` (3,313 indicators; source last updated 2025-10-06).
* **Indicators:** `account.t.d` (Account, % age 15+), `.1` female, `.9` rural; `mobileaccount.t.d` (Mobile money account), `.1` female, `.9` rural; `fin22a` (Borrowed from a formal bank or similar FI); `fin22a.22a1.22g.d` (Borrowed from a formal FI or using a mobile money account); `borrow.any.t.d` (Borrowed any money); `fin22e` (Borrowed to start or operate a business); `g20.any` (Made or received a digital payment); `g20.made` (Made a digital payment).
* **Licence:** World Bank datasets are published under CC BY 4.0 per the World Bank Terms of Use for Datasets. We did not check each dataset's catalogue page in this session.
* **Citation:** Demirgüç-Kunt, A., Klapper, L., Singer, D., Ansar, S. *The Global Findex Database*. World Bank. Retrieved 2026-11-29 via the World Bank Indicators API.
* **Coverage:** survey waves 2011, 2014, 2017, 2021, 2024. Account ownership covers 48 countries; mobile money account 42. Rural splits exist **only for 2024**.
* **Note:** for this source the API leaves `countryiso3code` blank, so ISO3 is taken from `country.id`.

## 3. World Bank Enterprise Surveys, country-level indicators (source 13)

* **URL:** same API, `source=13`. Catalogue `raw/worldbank/catalog_source13_indicators.json` (115 indicators).
* **Indicators:** IC.FRM.FIN.FIN12 (% firms using banks to finance investments), FIN14 (% with a bank loan or line of credit), FIN16 (% identifying access to finance as a major constraint), FIN21 (% whose recent loan application was rejected), FIN10 (collateral value, % of loan), FIN11 (% of loans requiring collateral), IC.FRM.OBS.OBST1 (% choosing access to finance as their biggest obstacle), IC.FRM.INFRA.IN12 (electricity a major constraint), IN4_C (losses from outages, % of sales), IN9 (% owning or sharing a generator), IN14 (% of products lost to breakage or spoilage in domestic shipping).
* **Microdata were NOT downloaded** (they require registration).
* **Licence / citation:** as for Findex. World Bank, *Enterprise Surveys* (www.enterprisesurveys.org), via the WB Indicators API.
* **Coverage and gaps:** 35–47 countries. **The API source was last updated 2022-03-25 and the latest year is 2020.** Each country has one survey year, ranging from 2006 to 2020. Newer survey rounds (2021+) are on enterprisesurveys.org but not in this API. They were not fetched, because that host is not on the network allowlist. Every value keeps its own survey year. `latest_values.csv` marks survey years before 2015 as `stale`, and charts must show the survey year.

## 4. World Development Indicators, energy and context (source 2)

* Codes checked via `/v2/indicator/{code}`: `EG.ELC.ACCS.ZS` Access to electricity (% of population); `EG.ELC.ACCS.RU.ZS` rural; `EG.FEC.RNEW.ZS` Renewable energy consumption (% of total final energy consumption); `NY.GDP.MKTP.CN` GDP (current LCU); `SP.POP.TOTL` Population.
* **Licence:** CC BY 4.0 (World Bank Terms of Use for Datasets). **Citation:** World Bank, *World Development Indicators*, retrieved 2026-11-29.
* **Coverage:** all 54 countries. Electricity access to 2024. Renewable share **only to 2022**. GDP (LCU) stops early for Eritrea (2011) and South Sudan (2015). Rural electricity access stops in 2012 for Mauritania and Libya. **Chad's rural electricity access jumps from 0.4% (2023) to 100% (2024)** while total access is 13.4%. This is a source error, flagged `suspect_value`.

## 5. UN SDG Global Database, indicator 12.3.1 (custodian FAO; UNEP for food waste)

* **URL:** `https://unstats.un.org/sdgapi/v1/sdg/Series/Data?seriesCode={code}&pageSize=100000`. Release 2026.Q3.G.01.
* **Codes checked against `/v1/sdg/Series/List`:** `AG_FLS_PCT` Food loss percentage (%); `AG_FLS_INDEX` Global food loss index. **(The code `AG_FLS_IDX` was retired in July 2022, per the dataset footnote.)** `AG_FOOD_WST` Food waste (tonnes); `AG_FOOD_WST_PC` Food waste per capita (kg).
* **Licence / terms:** UN data are free to use with attribution (UN Statistics Division terms of use). We did not re-check the terms page in this session.
* **Citation:** United Nations Statistics Division, *SDG Global Database*, series AG_FLS_PCT / AG_FLS_INDEX / AG_FOOD_WST(_PC), release 2026.Q3.G.01, retrieved 2026-11-29.
* **Coverage and gaps:**
  * **Food loss (12.3.1a) is published for regions only. There are no country values for any African country.** Africa-related regions: Sub-Saharan Africa, Northern, Western, Eastern, Middle and Southern Africa, LDCs, World; 2015–2023. The aggregate "Africa" (M49 002) is not published for food loss.
  * Product-group breakdowns (cereals & pulses, fruits & vegetables, roots & tubers, animal products) exist **only for World**.
  * Regional values are almost flat from 2020 to 2023 (e.g. SSA 23.0%). All records have Observation Status `A` and Nature `N`.
  * **How we handle the missing country values:** `processed/food_loss_regional_proxy.csv` gives each country the published value of its UN M49 sub-region (membership from the official SDG GeoArea tree, `raw/un_sdg/catalog_geoarea_tree.json`) with `proxy=True`. Charts and the app must label it "regional value". It is never an estimate for the country.
  * Food waste (12.3.1b) has country values for all 54 countries (2018/2019–2022). This is household, retail and food-service waste, **not** post-harvest loss.
* Country mapping: M49 numeric codes are mapped to ISO3 with `pycountry`, and all 54 names were checked against the SDG area names.

## 5b. IRENA Renewable Energy Statistics 2026

* **Files:** `raw/irena/IRENA_Statistics_Extract_2026.xlsx`, downloaded from https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2026/Jul/IRENA_Statistics_Extract_2026.xlsx. `raw/irena/IRENA_DAT_RE_Statistics_2026.pdf` is the companion report, supplied by the team and copied unchanged (logged as a user upload). Landing page: https://www.irena.org/Publications/2026/Jul/Renewable-energy-statistics-2026
* **Licence:** © IRENA 2026. May be freely used, shared, copied, reproduced, printed and stored with attribution to IRENA and the notation "© IRENA 2026" (PDF p. ii). Third-party material may carry its own terms.
* **Citation:** IRENA (2026), *Renewable energy statistics 2026*, International Renewable Energy Agency, Abu Dhabi. ISBN 978-92-9260-758-6.
* **Processed:** `processed/irena_africa_energy.csv` (`src/data/process_irena.py`): electricity generation (total, renewable, oil-fired), renewable and oil shares of generation, off-grid solar PV capacity and off-grid renewable capacity.
* **Definitions:** generation totals exclude pumped-hydro storage, which re-uses energy rather than producing it. "Oil" is IRENA technology `Oil` (diesel and fuel-oil fired). Where a country reports generation but no renewable or oil rows, that share is 0. Whitespace was stripped from labels only (the source has both `Fossil fuels` and `Fossil fuels `).
* **Coverage:** all 54 countries, 2000–2025. **Generation runs to 2024 only.** 2025 has capacity only. Off-grid solar PV is reported for 53 countries in 2025.
* **Not covered:** pumping energy, diesel density and solar dryer figures. These are capacity and generation statistics, so those `NEEDS_SOURCE` items stay open.

## 6. Impact parameters (`assumptions/impact_parameters.csv`)

Official reports were downloaded unchanged to `raw/impact_sources/`. Each figure was read from the PDF text and recorded with its page or table. Status values:
`VERIFIED` (read from the source), `DERIVED` (simple arithmetic on verified figures, formula in notes), `NEEDS_SOURCE` (no official figure found; **no value given**).

| Report | Licence | URL |
|---|---|---|
| FAO (2011) *Global food losses and food waste* | © FAO 2011 | https://www.fao.org/4/mb060e/mb060e.pdf |
| FAO (2019) *The State of Food and Agriculture 2019* | CC BY-NC-SA 3.0 IGO | https://openknowledge.fao.org/3/ca6030en/ca6030en.pdf |
| UNEP & FAO (2022) *Sustainable Food Cold Chains* | CC BY-NC-SA 3.0 IGO | https://openknowledge.fao.org/3/cc0923en/cc0923en.pdf |
| FAO/GACSA (2017) *Practice brief: Solar-powered irrigation systems* | © FAO | https://www.fao.org/fileadmin/user_upload/gacsa/docs/GACSA_Practice_brief_SolarIrrigation_v5.pdf |
| IPCC (2006) *Guidelines for National GHG Inventories*, Vol. 2, Ch. 1 and Ch. 2 | © IPCC/IGES, free public download | https://www.ipcc-nggip.iges.or.jp/public/2006gl/vol2.html |
| Matavel et al. (2021) *Passive solar dryers … in sub-Saharan Africa*, Discover Sustainability 2:40. Supplied by the team. | CC BY 4.0 | https://doi.org/10.1007/s43621-021-00049-4 |
| Venkatesh et al. (2025) *PCM/copper fin solar dryer*, Scientific Reports 15:31746. Supplied by the team. | CC BY-NC-ND 4.0 (cite only; no adapted figures) | https://doi.org/10.1038/s41598-025-01555-5 |
| IRENA (2016) *Solar pumping for irrigation: Improving livelihoods and sustainability*. Supplied by the team. | © IRENA 2016, free use with attribution | https://www.irena.org/publications/2016/Jun/Solar-Pumping-for-Irrigation-Improving-livelihoods-and-sustainability |

Caveats:
* ColdHubs figures (UNEP/FAO 2022, Box 29) are **company-reported** (personal communication) and cited in the report. They are not independently evaluated.
* Emission factors (FAO/GACSA Table 1) are global life-cycle values, not African grid factors.
* **Diesel CO₂:** per **kg** is derived from IPCC Table 1.2 (energy content) × Table 1.4 (CO₂ factor): 3.19 kg CO₂/kg (range 3.01–3.24). Converting to per **litre** still needs an official diesel density.
* **Solar dryers, evidence gap (sourced):** the 2021 systematic review finds only 18 peer-reviewed SSA studies of household passive dryers. They report thermal and moisture parameters, not loss reduction, and only 1 reports any cost. Loss reduction and cost are therefore left unquantified on purpose, and the review is cited to explain why.
* **Solar pumps (IRENA 2016):** system cost USD 1,600–8,400 (p.13). Diesel use, pumping energy and CO₂ per pump are **derived** by dividing national programme projections by pump numbers (p.17). India: 2,000 L diesel or 4,600 kWh and 5.2 t CO₂ per pump per year. Bangladesh: 9,000 L and 20 t CO₂ per larger community pump. These are projections, not measurements. IRENA also notes that smallholder pumps today are mostly **petrol**, not diesel (p.8).
* **NEEDS_SOURCE:** solar dryer loss reduction, solar dryer cost, diesel CO₂ per litre (density). The last is not needed if CO₂ per pump is used directly.
* **Cold-room plan:** in impact scenarios, the company-reported ColdHubs figures are used only as the **high** case. The low case uses FAO 2011 official loss shares.

**Access notes:** FAO's servers return HTTP 403 to the Python `requests` client but serve `curl` with its default User-Agent. Those PDFs were fetched with plain curl, respecting openknowledge.fao.org's robots.txt (PDF paths allowed, crawl-delay 10 s). The UNEP repository (wedocs.unep.org) serves a bot challenge page. We did **not** try to get past it; the same report was taken from FAO's repository instead. Other sites tried for the missing parameters: www.mdpi.com returns "Access Denied" to automated clients (not bypassed). cgspace.cgiar.org returned HTTP 429 (rate limit). link.springer.com redirects through a cookie service, idp.springer.com, which is not on the allowlist.

## 7. Coverage per key indicator (54 countries)

Generated from `processed/coverage_summary.csv`.

| Indicator | Definition | Countries with data (of 54) | Latest ≥ 2021 | Years | Missing countries |
|---|---|---|---|---|---|
| `fas_branches_combank_per100k` | Commercial bank branches excl. HQ per 100,000 adults | 52 | 48 | 2004–2025 | ERI SOM |
| `fas_branches_combank_num` | Commercial bank branches excl. HQ (number) | 52 | 48 | 2004–2025 | ERI SOM |
| `fas_atms_per100k` | ATMs per 100,000 adults | 52 | 48 | 2004–2025 | ERI SOM |
| `fas_mm_agents_registered_per100k` | Registered mobile money agent outlets per 100,000 adults | 42 | 38 | 2007–2025 | BDI COD CPV DJI DZA ERI GNQ LBR MAR SLE SOM STP |
| `fas_mm_agents_registered_num` | Registered mobile money agent outlets (number) | 42 | 38 | 2007–2025 | BDI COD CPV DJI DZA ERI GNQ LBR MAR SLE SOM STP |
| `fas_mm_agents_active_per100k` | Active mobile money agent outlets per 100,000 adults | 39 | 35 | 2009–2025 | BDI COD CPV DJI DZA EGY ERI ETH GNQ MAR MOZ SOM STP TUN TZA |
| `fas_mm_agents_active_num` | Active mobile money agent outlets (number) | 39 | 35 | 2009–2025 | BDI COD CPV DJI DZA EGY ERI ETH GNQ MAR MOZ SOM STP TUN TZA |
| `fas_mm_accounts_registered_per1k` | Registered mobile money accounts per 1,000 adults | 46 | 42 | 2007–2025 | BDI CPV DJI DZA ERI GNQ SOM STP |
| `fas_mm_accounts_registered_num` | Registered mobile money accounts (number) | 46 | 42 | 2007–2025 | BDI CPV DJI DZA ERI GNQ SOM STP |
| `fas_mm_accounts_active_per1k` | Active mobile money accounts per 1,000 adults | 42 | 38 | 2009–2025 | BDI DJI DZA ERI ETH GNQ KEN MAR MOZ SOM STP TUN |
| `fas_mm_accounts_active_num` | Active mobile money accounts (number) | 42 | 38 | 2009–2025 | BDI DJI DZA ERI ETH GNQ KEN MAR MOZ SOM STP TUN |
| `fas_sme_loans_combank_pct_gdp` | Outstanding SME loans, commercial banks (% of GDP) | 27 | 22 | 2004–2025 | BFA CIV CPV DJI DZA EGY ERI ETH GAB GHA GMB GNB LBR LBY LSO MLI MOZ MRT NER SLE SOM STP SWZ TZA UGA ZAF ZWE |
| `fas_sme_loans_combank_xdc` | Outstanding SME loans, commercial banks (domestic currency, full units; see FAS_SCALE_ATTR) | 27 | 22 | 2004–2025 | BFA CIV CPV DJI DZA EGY ERI ETH GAB GHA GMB GNB LBR LBY LSO MLI MOZ MRT NER SLE SOM STP SWZ TZA UGA ZAF ZWE |
| `fas_sme_loanacc_combank_num` | SME loan accounts, commercial banks (number) | 30 | 22 | 2004–2025 | BFA CIV CPV DJI DZA EGY ERI ETH GHA GMB GNB LBR MLI MOZ MRT NER NGA SDN SEN SLE SOM SWZ TUN ZAF |
| `fas_sme_loanacc_combank_pct_nfc` | SME loan accounts (% of non-financial corporation loan accounts), commercial banks | 27 | 20 | 2004–2025 | BFA CIV CPV DJI DZA EGY ERI ETH GHA GMB GNB KEN LBR MLI MOZ MRT NER NGA RWA SDN SEN SLE SOM SWZ TUN TZA ZAF |
| `fas_sme_borrowers_combank_num` | SME borrowers, commercial banks (number) | 29 | 22 | 2004–2025 | BFA CIV CPV DJI DZA EGY ERI ETH GHA GMB GNB KEN LBR MAR MLI MOZ MRT NER NGA SDN SEN SLE SOM SWZ ZAF |
| `fas_sme_borrowers_combank_pct_nfc` | SME borrowers (% of non-financial corporation borrowers), commercial banks | 27 | 20 | 2004–2025 | BFA CIV CPV DJI DZA EGY ERI ETH GHA GMB GNB KEN LBR MAR MLI MOZ MRT NER NGA RWA SDN SEN SLE SOM SWZ TZA ZAF |
| `IC.FRM.FIN.FIN10` | Value of collateral needed for a loan (% of the loan amount) | 43 | 0 | 2006–2020 | COM DZA ERI GAB GIN GNB GNQ LBY SOM STP SYC |
| `IC.FRM.FIN.FIN11` | Proportion of loans requiring collateral (%) | 46 | 0 | 2006–2020 | COM DZA GNB GNQ LBY SOM STP SYC |
| `IC.FRM.FIN.FIN12` | Percent of firms using banks to finance investments | 47 | 0 | 2006–2020 | COM DZA GNQ LBY SOM STP SYC |
| `IC.FRM.FIN.FIN14` | Percent of firms with a bank loan/line of credit | 47 | 0 | 2006–2020 | COM DZA GNQ LBY SOM STP SYC |
| `IC.FRM.FIN.FIN16` | Percent of firms identifying access to finance as a major constraint | 47 | 0 | 2006–2020 | COM DZA GNQ LBY SOM STP SYC |
| `IC.FRM.FIN.FIN21` | Percent of firms whose recent loan application was rejected | 35 | 0 | 2011–2020 | AGO BFA BWA COG COM CPV DZA ERI GAB GNB GNQ LBY MUS SOM SSD STP SYC TCD ZAF |
| `IC.FRM.INFRA.IN12` | Percent of firms identifying electricity as a major constraint | 47 | 0 | 2006–2020 | COM DZA GNQ LBY SOM STP SYC |
| `IC.FRM.INFRA.IN14` | Proportion of products lost to breakage or spoilage during shipping to domestic markets (%) | 42 | 0 | 2006–2020 | CAF COG COM CPV DZA ERI GAB GNQ LBY SOM STP SYC |
| `IC.FRM.INFRA.IN4_C` | If there were outages, average losses due to electrical outages (% of annual sales) | 47 | 0 | 2006–2020 | COM DZA GNQ LBY SOM STP SYC |
| `IC.FRM.INFRA.IN9` | Percent of firms owning or sharing a generator | 47 | 0 | 2006–2020 | COM DZA GNQ LBY SOM STP SYC |
| `IC.FRM.OBS.OBST1` | Percent of firms choosing access to finance as their biggest obstacle | 47 | 0 | 2006–2020 | COM DZA GNQ LBY SOM STP SYC |
| `account.t.d` | Account (% age 15+) | 48 | 41 | 2011–2024 | CPV ERI GNB GNQ STP SYC |
| `account.t.d.1` | Account, women (% age 15+) | 46 | 40 | 2011–2024 | BDI CPV ERI GNB GNQ SSD STP SYC |
| `account.t.d.9` | Account, rural (% age 15+) | 40 | 40 | 2024–2024 | AGO BDI CAF CPV DJI ERI GNB GNQ RWA SDN SOM SSD STP SYC |
| `borrow.any.t.d` | Borrowed any money (% age 15+) | 47 | 41 | 2014–2024 | CPV DJI ERI GNB GNQ STP SYC |
| `fin22a` | Borrowed from a formal bank or similar financial institution (% age 15+) | 47 | 41 | 2014–2024 | CPV DJI ERI GNB GNQ STP SYC |
| `fin22a.22a1.22g.d` | Borrowed any money from a formal bank or similar financial institution or using a mobile money account (% age 15+) | 47 | 41 | 2014–2024 | CPV DJI ERI GNB GNQ STP SYC |
| `fin22e` | Borrowed to start or operate a business (% age 15+) | 47 | 40 | 2014–2024 | CPV DJI ERI GNB GNQ STP SYC |
| `g20.any` | Made or received a digital payment (% age 15+) | 47 | 41 | 2014–2024 | CPV DJI ERI GNB GNQ STP SYC |
| `g20.made` | Made a digital payment (% age 15+) | 47 | 40 | 2014–2024 | CPV DJI ERI GNB GNQ STP SYC |
| `mobileaccount.t.d` | Mobile money account (% age 15+) | 42 | 39 | 2014–2024 | AGO CAF CPV DJI DZA ERI GNB GNQ LBY SDN STP SYC |
| `mobileaccount.t.d.1` | Mobile money account, women (% age 15+) | 36 | 34 | 2014–2024 | AGO BDI CAF CPV DJI DZA ERI ETH GNB GNQ LBY MAR NER SDN SSD STP SYC TUN |
| `mobileaccount.t.d.9` | Mobile money account, rural (% age 15+) | 33 | 33 | 2024–2024 | AGO BDI CAF CPV DJI DZA ERI ETH GNB GNQ LBY MAR MRT NER RWA SDN SOM SSD STP SYC TUN |
| `EG.ELC.ACCS.RU.ZS` | Access to electricity, rural (% of rural population) | 54 | 52 | 1990–2024 | — |
| `EG.ELC.ACCS.ZS` | Access to electricity (% of population) | 54 | 54 | 1990–2024 | — |
| `EG.FEC.RNEW.ZS` | Renewable energy consumption (% of total final energy consumption) | 54 | 54 | 1990–2022 | — |
| `NY.GDP.MKTP.CN` | GDP (current LCU) | 54 | 52 | 1960–2025 | — |
| `SP.POP.TOTL` | Population, total | 54 | 54 | 1960–2025 | — |

## 8. Headline facts (from `processed/headline_facts.csv`)

| Fact | Value | Years |
|---|---|---|
| Mobile money agent outlets, active (FA5), outnumber commercial bank branches (both per 100,000 adults, same year) | 36 of 38 countries; median ratio 226x | 2013-2025 (latest common year per country) |
| Mobile money agent outlets, registered (FA57), outnumber commercial bank branches (both per 100,000 adults, same year) | 39 of 42 countries; median ratio 317x | 2013-2025 (latest common year per country) |
| Countries whose latest outstanding SME loans from commercial banks are below 3% of GDP | 13 of 27 reporting countries | latest per country, 2011-2025 |
| Same, only countries whose latest value is 2020 or later | 10 of 23 countries; median 3.49% of GDP | 2020-2025 |
| Food loss after harvest up to (not incl.) retail, all products: Sub-Saharan Africa vs World | SSA 23.0% vs World 13.3% | 2023 |

Agent figures use one agent definition each, compare branches in the same country and year, and exclude **every** flagged observation (`series_break`, `suspect_value`, `possible_break`). The charts use the same rule.
