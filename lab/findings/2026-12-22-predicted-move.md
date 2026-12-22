# Betting the predicted line move

**Hypothesis:** no fixed opener rule's moves pay for DraftKings' cut ([what a line move is worth](2026-12-22-clv-value.md)). Predict each game's
move from what is known when the opener posts, value it at the real price, and bet only when that is positive.

**Data:** `python -m lab.studies.predicted_move`. NBA games of 2026 and 2027 to 2026-12-21, evening information, DraftKings
prices. Ridge regression refit every day on earlier days only, first bet after 400 games (late January 2026). Pre-registered
in `lab/IDEAS.md`.

**Result**

| Bets with predicted worth above 0 (the test) | Bets | Expected [95%] | 2026 | 2027 |
|---|---|---|---|---|
| Spreads (rough guide: the close failed the fairness test) | 35 of 937 | +0.8% [-4.0%, +4.8%] | +1.4% | +0.2% |
| Totals | 72 of 978 | -1.0% [-3.3%, +1.8%] | -0.9% | -1.3% |

The predicted and the real move barely agree: correlation +0.18 on spreads and +0.14 on totals, against +0.32 for both at the NCAAB desk.
The model almost never sees a move big enough to pay, and when it does it is no better than break-even.

**Verdict:** dead. NBA openers move on something our numbers don't hold. [Who is out](2026-12-22-absences.md) is most of it.
