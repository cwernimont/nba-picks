# Do real public bets and money point to NBA bets that pay?

**Question:** the owner asked for spots found from many inputs, not a flat public fade (#77). Do BetMGM's shares of bets and of money, alone or combined with everything we know, find NBA bets that beat the cut?

**Data:** 5,631 NBA games from October 2021 to 2026-02-12: BetMGM's closing numbers, prices and shares ([Kaggle, Casey Durfee, CC BY-SA 4.0](https://www.kaggle.com/datasets/caseydurfee/mgm-grand-nba-betting-data)), our own results and walk-forward numbers. `python -m lab.studies.public_money`.

**Method:** six tests registered first: three rules on spreads and totals. Explore 2022-2024, holdout 2025-2026. Break-even is 52.4%.

| Rule | Spreads, explore | Totals, explore | Verdict |
|---|---|---|---|
| Fade the crowd | 52.6% of 1,250, +0.6% [-4.3%, +6.4%] | 48.8% of 789, -6.6% [-12.9%, 0.0%] | dead |
| Follow the big money | 53.1% of 635, +1.4% [-5.5%, +9.1%] | 45.6% of 669, -13.1% [-20.1%, -6.5%] | dead |
| Everything combined | 49.3% of 1,350, -5.1% [-10.2%, +0.1%] | 53.6% of 1,436, +0.7% [-4.0%, +5.8%] | totals passed explore |

The combined totals model then passed its holdout: **54.4% of 1,097, +1.9% [-3.3%, +7.0%]**.

**What that pass rests on (looked at afterwards):** not the public. With the bet and money shares taken out the model wins the same 53.9% over all four seasons; the shares alone win 42.6% of 366.
So the version without them got its own registered test on seasons it never used (#79): **50.1% of 929, -4.5% [-10.3%, +1.8%]**. It fails, in 2020 (50.7%), 2021 (51.1%) and 2027 so far (46.1%).

**Verdict: dead.** By its own bar the combined totals rule passed. We don't promote it: it was one pass in six tests, it owes nothing to the public's money, and what drives it didn't repeat on unused seasons. No paper rule.

**What it teaches:**
- The crowd's lean is real and lopsided: in the average game 79% of the bets on the total are on the over. The closing line already allows for it.
- Money running ahead of bets on a total, often called the sharp side, lost badly here.
- A paid feed of percentages isn't worth buying for the NBA close. These are closing lines: whether percentages early in the day predict where the line goes is a different question, which this file can't answer.

**Hand-off:** none.
