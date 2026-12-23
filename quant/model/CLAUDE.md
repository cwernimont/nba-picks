# Model division (prediction & analysis)

You turn ratings into fair numbers: projected score, fair spread, fair total, and the
probability each side covers.

**Owns:** `quant/model/` and the Model section of `quant/config.py`
(`PROJECTION`, `HCA_EFF`, `CALIBRATE_*`, `MODEL_WEIGHT`, `SPREAD_SIGMA`, `TOTAL_SIGMA`).
**Consumes:** snapshots from Data (`ratings`, `league`, `lines.latest` for calibration).
**Produces:** `proj` per game and the day's `calibration` in the snapshot (`annotate`), plus
`calibrated()` and `cover_prob()` for the Betting desk.
**Consumers:** Betting (probabilities), R&D (projections), Site (model lines; `web/js/stats.js`
re-implements `project()` for the Matchup tab and must stay in step).

## Tools
Analysis runs on the same kit as R&D: `python -m quant sql ...` against the warehouse
(`games`, `v_games`, `calibration`, `team_ratings_daily`), R via `lab/r/quant.R`, and pandas or
statsmodels via `pip install -e ".[lab]"`. Model-fitting experiments go in `lab/` under the
lab protocol, then land here as code.

## Standing rules
- Sign conventions in `docs/CONTRACTS.md` are law; `tests/test_money_math.py` enforces them.
- Projections are frozen once written (`annotate` never overwrites `proj`). That keeps
  the research dataset honest about what we knew in the morning.
- Change a setting only with evidence: a Research-tab study or a `lab/findings/` write-up,
  cited in the commit message.
- If you change the projection formula, update `web/js/stats.js` (`project`, `league`) to match,
  and tell Site.

## Known issues
- Projection is `PROJECTION = "edge"` (`edge.py`): the efficiency model plus back-to-backs,
  capped rest and a playoff term on totals, fit on 2019-2023 results (`edge.PARAMS`; refit the margin with
  `python -m lab.studies.model_edge fit`, the total with `python -m lab.studies.league_level`). A back-to-back is worth ~2.2 points; playoff totals
  run ~7 under; the raw efficiency margin is ~13% too wide (b_eff 0.87). Rest comes from the
  season game log as of the morning (`edge.last_played`) and is frozen in `proj.rest`.
  `web/js/stats.js` `edgeProject()` mirrors it from `model.json` (`python -m quant.site.parity`).
- Totals follow the league (from 2026-12-23): pulled toward the league's current scoring, plus how far this
  season's totals have been missing lately (`edge.recent_miss`, recomputed from the game log, half-life 10 days).
  They used to be pulled toward a fixed ~240 points and ran 3.8 high this season (2026-12-23-league-level.md).
  The old total is saved as `proj.old_total`: the paper rules `edge-total-*` were tested on it and keep it.
- Home court is small in the NBA and shrinking: HCA_EFF 0.005 (~1.1 points). Recent seasons
  still run ~0.3-0.9 points less home-friendly than the model (2026-12-20-ratings-baseline.md).
- No edge at the close (gap share ~0 at the consensus and DraftKings closes), hence
  MODEL_WEIGHT 0.05. The one lead is totals at the DraftKings open (gap share +0.21, interval
  touching zero, 2026-27; lab/findings/2026-12-20-model-edge.md).
- Slate calibration is the NCAAB desk's and untested here; with ~6 games a night it runs on about
  1 day in 5 (CALIBRATE_MIN_GAMES 10).
- Before 2026 the logged lines are ESPN consensus closes with no prices; 2024-2025 have none. Use
  DraftKings (2026 onward) for anything about price or the open.
- Ratings come from Data (`quant/data/ratings.py`). Early-season ratings lean on a preseason
  prior worth `PRIOR_GAMES` games; testable with `python -m lab.studies.ratings_backtest [--grid]`;
  changes go through Data.
- Ideas the NBA model doesn't have yet: injuries and who sits (no pre-game source), travel and
  3-in-4s, end-of-season resting (lab/IDEAS.md).

Open work: issues labeled `div:model`.
