# Submission checklist: Team Phantom, Green SME Credit

## Portal fields and rules
| Requirement | Where / status |
|---|---|
| Team name and all members on the title slide | Team Phantom: Fakorode Henry (Software engineer), Isaiah Oluwadamilare (Project manager), in `docs/pitch_deck_outline.md` slide 1 · **to do:** build the PDF |
| Pitch deck: one PDF, **≤ 12 slides** | Outline has exactly 12 slides (`docs/pitch_deck_outline.md`) · **to do:** design and export the PDF |
| Demo video **< 10 MB** (MP4/MOV/MKV) | Script and ffmpeg settings in `docs/demo_script.md` · **to do:** record and compress |
| Everything publicly accessible | GitHub repo: https://github.com/HenryTech12/green-credit (**public**) · live demo: https://henrytech12.github.io/green-credit/ (**live**: deployed by GitHub Actions on 2026-11-29; tested on desktop and phone) |
| README explaining deployment | `README.md` §4 (run), §5 (reproduce), §6 (deploy); `app/README.md` |
| No late submissions | Submit before the deadline; keep 1 hour spare for upload problems |

## Judging criteria → evidence
| Criterion (weight) | Where we cover it |
|---|---|
| **Problem relevance & understanding (20%)** | `notebooks/01_problem_eda.ipynb` (7 charts, 4 insights); README §1; official sources only with gaps documented (`data/README.md`, `known_data_issues.csv`); the root-cause analysis: only 38% of applicants profitable at average terms (D6) |
| **Innovation & creativity (20%)** | Credit from mobile money history for *resource-saving* equipment; asset as collateral; "measured asset" for solar dryers, where the portfolio builds the missing evidence; platform + partner-lender model (D5); green credit line scenario |
| **Technical implementation (20%)** | Working static app (3 views) on GitHub Pages; browser scoring identical to Python (1,800/1,800, CI-gated); explainable calibrated model with bootstrap confidence; reproducible pipeline with checksums and download log; both notebooks run top to bottom; axe-core 0 violations |
| **Impact & scalability (20%)** | `notebooks/02_impact.ipynb`: 1,000-SME Nigeria pilot with low/base/high food loss, CO₂, diesel, SME income and lender economics; every assumption sourced or labelled (`impact_parameters.csv`, `pilot_assumptions.csv`); scalability via FAS accounts and agents in 4 focus countries |
| **UX & product design (10%)** | Plain-language reasons; affordability check; source links behind every impact number; phone layout; dark mode; keyboard access; screenshots `docs/figures/app_*.png` |
| **Presentation & pitch (10%)** | 12-slide outline with one headline and one chart per slide; 75-second demo script |

## Final pre-submission checks
- [x] Repository is **public**; live demo URL loads (tested on desktop and phone width)
- [x] GitHub Actions run **Deploy app to GitHub Pages** is green (scoring parity test + deploy)
- [ ] PDF has 12 slides or fewer; title slide lists Team Phantom and both members
- [ ] Slides 6–9 carry "SYNTHETIC – illustrative only"
- [ ] Video < 10 MB (`ls -lh`), plays in a browser
- [ ] Open items acknowledged: Nigerian lending-licence check (D5); synthetic borrowers; regional-only food loss data
