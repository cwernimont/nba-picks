# Shadow book (NBA): the first paper-trading rules

**Hypothesis:** the NCAAB desk's leads (the model at the opener, big dogs, home dogs, ATS skids,
opener juice) and the NBA's own schedule spots (back-to-backs, playoffs) may beat NBA lines. None
is trusted until it wins forward at real prices (QUANT.md, "The road to real money"), so each
one is paper-traded from day one.

**Data:** `python -m lab.studies.shadow_replay` replays every rule on the game log.
- Open and first-look entries: DraftKings 2026-2027 only (no NBA openers before that).
- Pregame and close entries: consensus closes 2019-2023 (no prices; -110 assumed, no CLV), then
  DraftKings 2026-2027.
- Model rules use the edge model fit walk-forward: each season's numbers come from a fit on
  earlier seasons only.
- The published replay is `quant/betting/shadow_replay.json`.

**Result** (all replay seasons; the holdout is the seasons after a rule's explore seasons):

| Rule | Entry | Record | ROI | CLV [95%] | Read |
|---|---|---|---|---|---|
| edge-total-open (gap 5+) | DK open | 152-129 (54.1%) | +3.2% | +0.56 [+0.23, +0.90] | **candidate** |
| edge-spread-open (gap 3+) | DK open | 219-219 (50.0%) | -4.7% | +0.34 [+0.15, +0.53] | watch: the line moves our way but we don't win |
| edge-total-first | first look | 151-155 (49.3%) | -5.7% | -0.57 | the edge is gone by a later look |
| edge-spread-first | first look | 204-225 (47.6%) | -9.2% | -0.26 | same |
| b2b-fade-open | DK open | 38-34 (52.8%) | +0.6% | +0.53 [+0.15, +0.91] | watch, thin |
| both-b2b-under | pregame | 141-172 (45.0%) | -13.9% | - | **dead**: lost in 5 of 7 seasons, 45% overall |
| both-b2b-over (its mirror) | pregame | 172-141 (55.0%) | +5.0% | - | watch, forward-only (it is the same finding) |
| dog-10-open | DK open | 170-164 (50.9%) | -2.7% | -0.08 | watch |
| home-dog-open | DK open | 294-309 (48.8%) | -6.9% | -0.05 | watch |
| ats-skid-dog | pregame | 209-215 (49.3%) | -6.0% | - | watch: 47.4% explore, 57.7% holdout (78); inconsistent |
| playoff-under | pregame | 265-234 (53.1%) | +1.4% | - | watch: 2026 holdout 48.2% (85) |
| lopsided-open-juice | DK open | 11-12 | - | +1.17 | watch, 23 bets |

Two readings matter:
1. **Timing.** Every model rule wins its CLV at DraftKings' opener and loses it at a later look.
   That matches the NCAAB desk. The lines-only job records openers from the evening before
   (`quant/data/desk.py`, every 10-15 minutes); when NBA openers post has not been measured.
2. **The market overcorrects for tired totals.** The model says a double back-to-back takes
   about 0.4 points off the total. The market appears to take off more, and the over has won
   55% since 2019.

**Raw, not calibrated.** The live pipeline scales the model to the day's lines (slate
calibration; 1.24x on spreads on 2026-12-20). Replayed with that daily scale, calibration trims
margin MAE a little (11.41 → 11.37 at the DraftKings open, 2026-27) but shrinks the gaps the
rules bet on. With calibration, edge-total-open falls from 54.1% (281) to 52.6% (232). The rules
were found and graded raw, so the shadow book and LIVE_RULES use the raw projection
(`SHADOW_CALIBRATED = False`).

**Verdict:** keep watching. `edge-total-open` is a candidate: a walk-forward holdout it was
not chosen on, CLV clear of zero, and a gap set a priori from the NCAAB desk. It goes live only
when it clears SHADOW_PROMOTE on forward bets *and* the owner merges a PR adding it to
`LIVE_RULES`. Everything else stays on watch.

**Hand-off:** none; the rules are in `quant/betting/shadow.py`.
