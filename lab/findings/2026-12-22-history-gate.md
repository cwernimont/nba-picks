# 2026-12-22 · How much should past seasons count when a rule is judged?

**Question (owner):** do paper-traded rules account for our historical data highly enough?

**Before this change:** partly. The NBA replay already ran closing-line rules from 2019, but the
promotion bar read forward bets only, so a rule that lost for years faced the same bar as one that held.

**Data:** `quant/betting/shadow_replay.json` as published (2019-2023 consensus closes at -110, 2026-27
DraftKings) and `python -m lab.studies.promotion_bar` (simulation).

## 1. Rules with three or more seasons

| Rule | Record, every season | ROI (bets) | Seasons after it was found |
|---|---|---|---|
| `ats-skid-dog` | 210-215, 49.4% | -5.7% (430) | +9.8% (78) |
| `both-b2b-over` | 172-143, 54.6% | +4.3% (319) | none |
| `playoff-under` | 265-234, 53.1% | +1.4% (506) | -8.0% (85) |

- **`ats-skid-dog` fails** and is blocked: its good 2026-27 follows five seasons that lost overall.
- **`playoff-under` fails** too: +1.4% overall, but −8.0% on the 85 bets since it was found.
- `both-b2b-over` holds, but it was found on every season it has, so holding proves little.
  History can only block.
- The other nine rules bet openers or the morning line, which exist only for 2026-27: short history.

## 2. How big should the forward bar be?

The bar is read after every slate, so a rule passes the first time it is over the line. 20,000
simulated rules, up to 800 bets at -110. Cells: ROI bar alone / ROI and CLV bars together.

| True rule | 60 CLV, 200 ROI (now) | 120 CLV, 400 ROI |
|---|---|---|
| Coin flip, no CLV | 47% / 4% | 30% / 2% |
| Coin flip, small CLV (0.1 SD) | 47% / 33% | 30% / 24% |
| Break-even, small CLV | 83% / 69% | 74% / 63% |
| 55% winner | 98% / 98% | 98% / 98% |

- Doubling the counts cuts false passes by about a third and costs a real 55% rule nothing but time.
- The ROI bar is loose on its own: nearly half of coin flips clear it at some point. That matters
  most for closing-line rules, which have no CLV check.

## Verdict

- **Implemented** (`shadow.history`, `SHADOW_HISTORY_SEASONS`, `SHADOW_PROMOTE_SHORT`): 3+ replay
  seasons must be profitable together, and since the rule was found, or it can't be promoted; fewer means 120 CLV and 400 ROI bets.
- The since-found check was the owner's call (2026-12-22), made after seeing which rules it blocks.
- **Not done:** tightening the ROI bar for closing-line rules.

**Later (2026-12-23):** 457 of the old closes were other sites' projections and are now left out. New records are in `2026-12-23-site-lines.md`; the same rules are blocked.
