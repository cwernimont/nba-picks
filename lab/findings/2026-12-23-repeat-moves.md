# Does DraftKings keep opening the same teams wrong?

**Hypothesis:** if a team's last few openers were all bet the same way, the next one is wrong the same way.

**Data:** `python -m lab.studies.repeat_moves`. DraftKings openers of 2026-27 through 2026-12-22, evening-before information. The new input is each team's average open-to-close move over its last 5 games,
added to the predicted-move model. Pre-registered in `lab/IDEAS.md`.

**Result**

| Predicted worth above 0 | Bets | Expected [95%] | 2026 | 2027 | Real | Correlation with the move, 2026 / 2027 |
|---|---|---|---|---|---|---|
| Spreads, baseline (close failed the fairness test) | 27 | +0.5% | -0.1% | +1.1% | +6.3% | +0.177 / +0.210 |
| Spreads, with recent moves | 53 | -0.7% [-3.9%, +2.4%] | -0.9% | -0.2% | -6.5% | +0.169 / +0.225 |
| Totals, baseline | 191 | +2.2% [+0.7%, +3.7%] | +2.2% | +2.1% [-1.5%, +5.7%] | +5.0% | +0.195 / +0.207 |
| Totals, with recent moves | 259 | +1.8% [+0.5%, +3.1%] | +1.9% | +1.5% [-0.7%, +3.7%] | +7.7% [-3.6%, +19.8%] | +0.237 / +0.243 |

- **Spreads fail everything.** Totals moves are easier to predict in both seasons, but 2027 doesn't clear zero and the input adds no units (+0.4 [-2.7, +3.3]).
- College passed this test in both markets (`cwernimont/ncaab-picks`). Here there are a quarter of the games to tell with.

**Verdict:** spreads dead. Totals keep watching: only fresh games can settle it, #48.
