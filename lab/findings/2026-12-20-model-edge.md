# Model edge (NBA): rest, back-to-backs and the playoffs

**Hypothesis:** in the NBA the schedule moves results in ways season ratings can't see. The
second night of a back-to-back costs the tired team points, and playoff games are slower and
lower-scoring. A model with those terms should beat the plain efficiency model. If the market
underprices them, the model's gap to the line should carry real information (the "gap share").

**Data:** walk-forward morning ratings as in 2026-12-20-ratings-baseline.md (HCA_EFF 0.005).
Fit on 2019-2023 results only, never on lines (6,247 games); graded on 2024-2027 (4,377 games).
Against the market: consensus closes 2019-2023 (no prices; -110 assumed) and DraftKings opens and
closes 2026-2027 at their prices. `python -m lab.studies.model_edge [fit]`.

**Result:**

The fit (`quant/model/edge.py` PARAMS):
- margin = 0.874 x efficiency margin + 2.19 x (away b2b - home b2b) + 0.13 x (home rest - away rest, capped at 3)
- total = 40.7 + 0.830 x efficiency total - 0.20 x (teams on a b2b) - 7.25 x playoffs

So a back-to-back is worth about 2.2 points of margin. A back-to-back barely moves the total.
Playoff games score about 7 points less than their regular-season ratings say. The raw
efficiency margin is about 13% too wide.

| | Margin MAE: efficiency → edge | Total MAE: efficiency → edge |
|---|---|---|
| Explore 2019-2023 | 10.734 → 10.693 | 15.159 → 14.939 |
| Holdout 2024-2027 | 11.240 → 11.230 | 14.873 → 14.801 |

Against the market (edge model; gap share with 95% interval, then the model side at gap tiers):

| Line | Spread gap share | Total gap share | Best tier |
|---|---|---|---|
| Consensus close 2019-23 | +0.04 [-0.05, +0.13] | -0.09 [-0.18, +0.01] | none above 50.2% |
| DraftKings close 2026-27 | -0.11 [-0.30, +0.07] | +0.02 [-0.17, +0.22] | none above 50.2% |
| DraftKings open 2026-27 | +0.03 [-0.18, +0.25] | **+0.21 [-0.04, +0.46]** | totals gap 4+: 54.9% (486), +4.9%; 6+: 56.0% (232), +6.9% |

Results around the line: SD 13.1 (spreads) and 18.4 (totals) at the 2019-2023 consensus close,
14.2 and 18.2 at the 2026-2027 DraftKings close. These set SPREAD_SIGMA 14 and TOTAL_SIGMA 18.

Guardrails: the edge model's gap to the 2026-27 close is under 6.2 points (spreads) and 8.2
(totals) in 90% of games. Above 7 points (spreads) and 10 (totals), the 2019-2023 close record is
47-51%, which is mostly missing news. MAX_RAW_EDGE is set to 7 / 10.

**Verdict:**
- Edge projection: promoted (PROJECTION = "edge"). It is better on both splits, mostly on totals.
- No edge at the close: MODEL_WEIGHT stays 0.05 and real picks stay paused.
- **Totals at the DraftKings open: keep watching.** This is the same shape as the NCAAB desk's
  finding (the edge is at the opener and gone by the close). Here it has one and a half
  seasons and an interval that still touches zero. The shadow book's `edge-total-open` tracks it
  (2026-12-20-shadow-book.md).

**Hand-off:** none yet; Betting tracks the lead in the shadow book.
