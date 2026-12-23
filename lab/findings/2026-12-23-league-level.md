# Do our NBA totals follow the league's scoring?

**Hypothesis:** our totals run high this season because the formula (`40.7 + 0.83 x efficiency total`) pulls every game toward about
240 points whatever the league is scoring. Following the league should fix it. Pre-registered in `lab/IDEAS.md` (#22).

**Data:** `python -m lab.studies.league_level`. Chosen on 2019-2023 (6,253 games), graded once on 2024 to 2026-12-21 (4,397). No version sees a line.
The bias of each later season was already known when this was registered, so the test is also shown without this season, which raised the question.

**Chosen on 2019-2023:** pull toward the league's own rated scoring, plus the average miss of this season's earlier games (half-life 10 days,
shrunk as if 50 more games had missed by nothing). It beat the old total in all five seasons, by 5.4 in squared error. The recent misses do most of
the work (5.2 alone; the league center alone 1.2), and nearby settings score almost the same. Ten days was the shortest half-life tried.

**Test 1, the projection: passes.**

| Season | Games | Actual minus ours, old | new | Squared error, old | new | Change [95%] |
|---|---|---|---|---|---|---|
| 2024 | 1,319 | -2.2 | -1.5 | 346.2 | 333.2 | -13.0 [-19.3, -6.9] |
| 2025 | 1,321 | -0.5 | -0.5 | 334.8 | 334.8 | +0.1 [-1.8, +1.8] |
| 2026 | 1,322 | -0.4 | -0.9 | 355.9 | 354.1 | -1.8 [-5.3, +1.7] |
| 2027 so far | 435 | -3.8 | -2.1 | 344.8 | 336.1 | -8.7 [-15.0, -2.9] |
| **All** | 4,397 | -1.3 | -1.1 | 345.5 | 340.3 | **-5.3 [-7.5, -3.0]** |
| Without 2027 | 3,962 | -1.0 | -1.0 | 345.6 | 340.7 | -4.9 [-7.2, -2.6] |

- The average miss falls from 14.81 to 14.71 points. That is a small gain per game: it helps in seasons when scoring shifts and does nothing in the others.
- Just over half of this season's gap to the closing line is gone (our total minus the close: +3.0 before, +1.4 now), but it is still 2.1 high on average,
  because a correction from past games always trails.
- Leak check, after the fact: hiding one more day of results keeps most of the gain (-5.0), five days -3.7; shuffling the corrections between days makes it
  worse than the old total (+2.0).

**Test 2, the bet: fails.** DraftKings openers 2026-27, evening-before information, gap 5+:

| | Record | Line move | Expected ROI | 2026 | 2027 |
|---|---|---|---|---|---|
| Old total | 151-131 | +0.45 | -2.9% [-4.2%, -1.5%] | -2.5% | -3.5% |
| New total | 112-99 | +0.97 | -0.7% [-2.3%, +0.9%] | -1.1% | +0.5% |

The line moves toward the new total twice as far, and it takes fewer overs (169 decided instead of 237). That still doesn't pay for DraftKings' cut. Its unders did better
(27-15, +2.0% [-1.2%, +5.5%]), but that split was not registered and is 42 decided bets: a lead to watch, not a result.

**Verdict:** promoted to the live projection, not to a bet. No rule joins the paper book.

**What changed:** `quant/model/edge.py` (`PARAMS["total"]`, `recent_miss`). Games projected before the change keep their old number. The paper rules `edge-total-open` and
`edge-total-first` keep betting the old total (`proj.old_total`), so their records stay one rule. The ledger's `model_edge` on totals uses the new number from 2026-12-23.
