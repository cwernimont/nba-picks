# Some old closing lines were never betting lines
For some games before 2024 ESPN kept no market line, only numberFire's or TeamRankings' own projection. Our game log saves it as the close (`book` says whose it is), and most studies
graded bets against it. Nobody could have bet those numbers. Found on the college desk (ncaab-picks#88).

**How many:** 457 of about 10,200 NBA closes from 2016 to 2023: 395 in 2019, the rest in 2017, 2018 and one in 2022.

**Fixed in one place:** `lab/backtest.py` `market_lines` blanks them for every study that reads its table, and `close_ok` in the warehouse is 0 for them. The game log keeps the numbers.

**What changed in the published replay** (`quant/betting/shadow_replay.json`). It had also not been rebuilt since the new ratings went live on 2026-12-23, so the model rules move for that reason, not this one:

| Rule | Before | Now | Why |
|---|---|---|---|
| ats-skid-dog | 49.4% of 430, -5.7% | 49.0% of 397, -6.6% | site lines |
| both-b2b-over | 54.6% of 319, +4.3% | 53.1% of 305, +1.5% | site lines |
| playoff-under | 53.1% of 506, +1.4% | 53.0% of 505, +1.2% | site lines |
| edge-total-open | 53.8% of 279, +2.6% | 55.9% of 261, +6.8% | new ratings |
| edge-luck-total-open | 55.4% of 316, +5.7% | 56.2% of 308, +7.2% | new ratings |
| edge-spread-open | 50.1% of 445, -4.4% | 49.0% of 461, -6.5% | new ratings |

- **No rule changes status.** `ats-skid-dog` and `playoff-under` are still blocked by their history.
- What the total rules' line moves are worth also rose with the new ratings: `edge-total-open` from -2.8% to +1.1% [-0.5%, +2.6%], `edge-luck-total-open` from -2.1% to +1.2% [-0.2%, +2.7%].
  Neither range clears zero, so neither is a candidate.
- The 19 schedule rules in `2026-12-22-spots.md`, run again without these lines: still none passes.
- `both-b2b-over` was the best-looking closing rule here, and a third of its profit came from numbers nobody offered.

**Verdict:** promoted (plumbing).

**Followed up 2026-12-28 (#63).** Which lines to trust is now written once, in `lab/lines.py`, and every study and `lab/backtest.py` read it. Five studies had skipped the site-line check. Rerun without those lines, no verdict changes:

| Study | What changes |
|---|---|
| `market_memory` | the close test moves by under a point; still dead (corrected there) |
| `rating_weights` | gap share on 2019-23 totals: -0.12 to +0.01 becomes -0.10 to +0.03, still nothing (corrected there) |
| `team_history` | the same check on 5,873 games instead of 6,269 moves by 0.01 at most |
| `early_unders`, `referees` | nothing |

Eleven studies that already checked were rerun too, with the same results. **`moneylines` and `parlay_picks`** were rerun on 2026-12-28 once their prices could be fetched again (#65): both print the same before and after the change.
One spot in `parlay_picks` was still unchecked, the totals behind "favorite with a low total"; checked, that explore row goes from -5.3% on 910 legs to -5.4% on 908.
