# Does the market remember what it said?

**Hypothesis:** a closing line knows who plays; our box-score ratings don't. Rate every team from past closing lines alone. When a new opener disagrees with that number, it should get
corrected again. Expected to help the NBA more than college, because who plays drives NBA moves.

**Data:** `python -m lab.studies.market_memory`. Settings chosen by error against the next closing line, 2016-2023 (9,730 spreads, 7,285 totals): no opener and no result was used. Tested on
1,377 opening spreads and 1,335 opening totals of 2026-27, through 2026-12-22, evening-before information. Pre-registered in `lab/IDEAS.md`.

**Result, test A (main): the predicted-move study with the market number added, same games**

| Predicted worth above 0 | Bets | Expected [95%] | 2026 | 2027 | Correlation with the move, 2026 / 2027 |
|---|---|---|---|---|---|
| Spreads, without (close failed the fairness test) | 27 | +0.5% [-4.2%, +4.1%] | -0.1% | +1.1% | +0.177 / +0.210 |
| Spreads, with | 54 | -0.8% [-4.6%, +2.6%] | -5.3% [-10.0%, -1.1%] | +4.5% [-0.4%, +9.5%] | +0.128 / +0.198 |
| Totals, without | 191 | +2.2% [+0.7%, +3.7%] | +2.2% [+0.6%, +4.0%] | +2.1% [-1.5%, +5.7%] | +0.195 / +0.207 |
| Totals, with | 207 | +2.3% [+0.8%, +3.8%] | +2.6% [+0.9%, +4.4%] | +1.6% [-1.6%, +4.5%] | +0.187 / +0.229 |

- **Fails in both markets.** On spreads the new input makes the prediction worse in both seasons. The opener already holds what the closes said; what moves it is that day's news.
- **Test B, betting the close back toward the market number (or against it):** fails explore in both markets (best 53.3% on 227 spreads, p = 0.16). The holdout was not opened.

**Seen on the way, not a test:** the predicted-move totals look better than when that study ran on 2026-12-22 (-1.0% on 72 bets). Our total has changed twice since (league scoring, new rating weights), and
both changes were checked on these same seasons. It is an open `study` issue, to register properly.

**Verdict:** dead. The college desk's spreads passed the same test; that doesn't carry over.

**Corrected 2026-12-28.** The study read 457 closes that were other sites' projections ([why that is wrong](2026-12-23-site-lines.md)). Rerun without them, on 9,273 spreads and 6,852 totals: the settings and test A don't change. Test B's best
spread is now 51.1% of 2,675 (p = 0.12; betting back 6+ points off, 53.9% of 219), and still fails explore. **Still dead.**
