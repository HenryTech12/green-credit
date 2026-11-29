# Demo script (75 seconds)

**Before recording:** open https://henrytech12.github.io/green-credit/ in a clean browser window (or click *Portfolio → Reset demo data*). Set the browser to 1280×800 and zoom to 110% so the text is readable in a small video.
Narrator: Isaiah Oluwadamilare · Screen: Fakorode Henry

| Time | On screen | Say |
|---|---|---|
| 0:00–0:08 | Landing page; point at the yellow banner | "This is Green SME Credit, by Team Phantom. Everything you'll see uses synthetic businesses; the impact numbers come from FAO, IRENA and the World Bank." |
| 0:08–0:25 | **Business owner** tab. Pick a demo business; the 12-month inflow chart appears. Click **Solar walk-in cold room** | "A small trader already uses mobile money. Twelve months of that history is the credit file. She chooses a solar cold room…" |
| 0:25–0:38 | Scroll to *Your loan* and *Projected impact*; hover the food-loss range bar | "…sees the loan and the monthly repayment, and that the cold room's storage fees cover the repayment 1.9 times. Each year it avoids 70 to 390 tonnes of food loss. Every number links to its source." |
| 0:38–0:42 | Click **Apply for this loan** → app switches to *Loan officer* | "She applies, and it goes to a loan officer at the partner lender." |
| 0:42–0:58 | Officer detail: point at the PD, its 90% range and the cut-off; read one reason. Click **Manual review** filter and open a case | "The model gives a default probability, a confidence range and plain-language reasons. When it's unsure, the case goes to manual review." |
| 0:58–1:08 | Choose **Decline** on an approve case → warning appears; pick a reason code; type a note; *Record decision*; then **Undo** | "A person decides every loan. Overriding the model needs a reason code and a note, and every action is logged, with undo." |
| 1:08–1:15 | **Portfolio & impact** tab | "The portfolio shows the loan book, expected loss, food and CO₂ impact, and decisions by group. Customers are already on mobile money; we lend to them for equipment that pays for itself." |

## Recording and compressing under 10 MB
1. Record at 1280×800 (OBS, QuickTime or the Windows Game Bar), ~75 s, no music.
2. Compress with ffmpeg (H.264, CRF 28, 1280 px wide, AAC 96 kbit/s mono):
   ```bash
   ffmpeg -i demo_raw.mov -vf "scale=1280:-2,fps=24" -c:v libx264 -preset slow -crf 28 \
          -c:a aac -b:a 96k -ac 1 -movflags +faststart demo.mp4
   ls -lh demo.mp4            # must be under 10 MB
   ```
3. If it's still over 10 MB, raise `-crf` to 30–32, or scale to `960:-2`. A 75-second screen recording usually lands at 3–6 MB with these settings.
4. Allowed formats: MP4, MOV or MKV. Name it `TeamPhantom_GreenSMECredit_demo.mp4`.
