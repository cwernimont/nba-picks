# Ratings baseline: our tempo-free ratings on NBA games

**Hypothesis:** the NCAAB desk's ratings engine (opponent-adjusted offense, defense and pace
from box scores, a recency curve and a preseason prior) works for the NBA once possessions,
minutes and home court are set for the pro game. The settings worth tuning are the recency
curve, the prior's weight and regression, and home court.

**Data:** walk-forward morning ratings (each game rated only on games before its day,
`lab/backtest.py`). Explore 2019-2023 (6,247 games), holdout 2024-2027 (4,377 games; 1,485 with a
DraftKings close). 2016-2018 are left out because of the bad box scores (2026-12-20-history.md).
`python -m lab.studies.ratings_backtest [--grid]`.

**Result:** the grid crossed 4 recency curves, prior weights of 5, 10 and 15 games, prior
regression of 0.3, 0.4 and 0.5, and home court of 0.004, 0.006 and 0.008 (108 settings).

- Recency and the prior barely matter: every setting lands within 0.1 point of margin MAE.
  Best on explore: recency (30, 90, 0.5), prior 10 games, regress 0.4, at 10.737. A flat
  full-season curve (365, 366, 1) is 0.02 worse on margins and 0.08 worse on totals.
- **Home court is what matters.** The NCAAB desk's HCA_EFF 0.012 (about 3.4 points) leaves NBA
  projections 3.6 points too home-friendly on the holdout. The bias crosses zero between 0.004
  (+0.37 explore) and 0.006 (-0.54), so 0.005 (about 1.1 points) was chosen on explore:

| Setting | Explore margin MAE | Explore home bias | Holdout margin MAE | Holdout home bias |
|---|---|---|---|---|
| HCA 0.012 (NCAAB value) | - | - | 11.651 | -3.61 |
| HCA 0.006 | 10.737 | -0.54 | 11.259 | -0.81 |
| **HCA 0.005** | **10.734** | **-0.08** | **11.240** | **-0.34** |

- Per season with HCA 0.005, margin MAE is 10.2-11.5 and the winner is picked 62-69% of the time.
  Home edge has shrunk since 2019 (holdout bias still -0.3 to -0.9 in 2026-2027): watch it.
- The market is better: the close misses by 10.22 on explore against our 10.73, and by 11.09
  against 11.58 on 2026-2027 DraftKings games. A rating alone is not an edge.

**Verdict:** promoted. RECENCY, PRIOR_GAMES and PRIOR_REGRESS stay at the starting values (the
best tested); HCA_EFF 0.005. A separate tempo curve, (20, 60, 0.4), was 0.04 better on totals
and is untested on its own; it goes to lab/IDEAS.md.

**Hand-off:** none (Data owns these settings and the change is in `quant/config.py`).
