# Does the replay count openers posted weeks before the game?
**Hypothesis:** the replay bets DraftKings' opener with evening-before information. Some openers go up long before that, so those bets use hindsight and flatter the opener rules. Registered in `lab/IDEAS.md` before the run (#53).

**Data:** `python -m lab.studies.early_openers`. All 1,524 games with a DraftKings opener, 2025-11-24 to 2026-12-23. Early openers are named by the schedule, never by the move: 97 NBA Cup games (ESPN's tag), 5 on Christmas, 14 on opening nights.

**Result**

| Average size of the open-to-close move | Early | The rest |
|---|---|---|
| Spreads | 1.61 [1.35, 1.92] (108) | 1.37 [1.29, 1.44] (1,388) |
| Totals | 2.65 [2.26, 3.05] (105) | 2.32 [2.23, 2.43] (1,374) |

| Rule | Bets, all / without early | Expected return, all | Without early |
|---|---|---|---|
| edge-luck-total-open | 311 / 293 | +1.3% [-0.1%, +2.9%] | +1.2% [-0.2%, +2.7%] |
| edge-total-open | 266 / 250 | +1.2% [-0.2%, +2.7%] | +1.1% [-0.5%, +2.7%] |
| dog-10-open | 341 / 325 | -4.9% [-5.8%, -3.8%] | -4.9% [-6.0%, -3.8%] |
| b2b-fade-open | 75 / 75 | -1.8% [-3.6%, +0.3%] | the same |
| lopsided-open-juice | 23 / 22 | -2.3% [-6.0%, +2.0%] | -3.0% [-6.5%, +1.3%] |

- No watch rule's expected return changes by a point, and no range crosses zero. That was the bar for acting.
- The Cup nights that raised the question were this season's largest moves. Over both seasons the gap is a third of a point on totals, and the ranges overlap.
- `predicted-move-total-open` makes no replay bets by design. Its fit used these openers and stays frozen.

**What this does not show:** when any old opener was posted. The schedule is a guess at that. From 2026-12-25 each full run logs the quotes up to 7 days out (`data/early/`), and #54 reads them.

**Verdict:** the replay stands. Nothing changes.

**Hand-off:** none.
