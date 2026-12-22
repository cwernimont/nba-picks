# 3-point luck and the four factors in the NBA projection

**Hypothesis:** at the NCAAB desk DraftKings' opener already holds an efficiency number like ours
and misses the correction for 3-point luck and the four factors. The NBA edge model has neither
term. NBA evidence has to stand on its own (QUANT.md).

**Data:** `python -m lab.studies.luck_factors [bets]`. Protocol fixed before the first run: choose a
spec by leave-one-season-out error on 2019-23 *results*; check it on 2024-25 results, seasons with no
lines at all; only then bet 2026-27 openers, evening information, at the gaps the rules already use.

**Result**

| Change in mean absolute error vs the live model | 2019-23, left-out seasons (n=6,176) | 2024-25 (n=2,608) |
|---|---|---|
| Margin + luck | +0.004 | -0.005 |
| Margin + four factors | +0.009 | -0.011 |
| Margin + both | +0.012 | -0.021 |
| Margin + luck + altitude | +0.002 | +0.009 |
| **Total + luck** | **-0.011 ±0.040** | **-0.015 ±0.057** |
| Total + luck, 3PA/FT rates, tempo gap | -0.003 | +0.054 |

- **Margins: dead.** No spec beats the live model on the seasons it is chosen on.
- **Totals: the luck spec is chosen.** It is better on both samples, by less than the noise. The fit
  takes out 76% of the points a team's own 3P% has added and 85% of its opponents'.

DraftKings openers 2026-27, evening information, totals, gap 5+:

| Model | Record | ROI | CLV [95%] | 2026 / 2027 |
|---|---|---|---|---|
| Edge, refit on the same games | 163-133 (55.1%) | +5.1% | +0.37 [+0.05, +0.70] | +7.7% / +0.0% |
| **Edge + luck** | **175-141 (55.4%)** | **+5.7% ±10.6%** | **+0.62 [+0.31, +0.94]** | +7.4% / +2.0% |

Gap 4+ is +6.0% (n=479; 2027 -1.9%), 6+ is +11.3% (n=192; both seasons about +11%). When 1+ point of
the gap comes from the luck terms: 68-48 (58.6%), CLV +1.02 (n=116, thin). The spread specs all lost at
3+ (49-51%).

**Verdict:** keep watching. The line moves further toward the luck-adjusted total than toward ours,
the same shape as the NCAAB desk, but the ROI interval includes zero and 2027 is mixed. It joins the shadow
book as `edge-luck-total-open` on **watch**. The live projection is unchanged; `proj.luck_total`
carries the new number beside it.

**Hand-off:** none. Revisit when the rule has 60 forward bets with a close.
