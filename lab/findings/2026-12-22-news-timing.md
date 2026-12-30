# Was injury news public before the opener?

**Hypothesis:** who sits out explains most of the NBA line move we can explain ([who is out](2026-12-22-absences.md)). If that news was public when the
opener posted and the opener didn't hold it, it is a bet.

**Data:** `python -m lab.studies.news_timing`. The NBA's official injury reports, archived with their time: 874 of the 876 wanted, 2025-26 and 2026-27 to
2026-12-21. 1,402 spread and 1,361 totals games. Openers we have caught on time posted between 5:07 PM and 12:28 AM ET the evening before, so the 5 PM report
came first (reports before 2026 are stamped 5:30). Pre-registered in `lab/IDEAS.md` (#13).

**Result**

| Extra share of the open-to-close move explained by who was listed out | Spreads | Totals |
|---|---|---|
| at 5 PM the evening before | 2.4 points [1.3, 4.2] | 0.9 [0.3, 2.1] |
| at 11:30 PM the evening before | 4.0 [2.1, 6.2] | 3.9 [1.9, 6.5] |
| at 1 PM on game day | 8.3 [5.7, 11.7] | 4.3 [2.3, 7.0] |
| at 5 PM on game day | 15.7 [11.8, 19.5] | 7.1 [4.3, 10.5] |
| who really sat (oracle) | 29.0 [24.5, 33.4] | 7.2 [4.4, 11.1] |

| The bet: predicted worth above 0 | Bets | Expected [95%] | 2026 | 2027 |
|---|---|---|---|---|
| Spreads with the 5 PM report (**the test**) | 67 | +0.6% [-2.3%, +3.4%] | +0.0% | +2.0% [-4.1%, +6.4%] |
| Totals with the 5 PM report (**the test**) | 110 | +0.4% [-1.6%, +2.6%] | +0.3% | +0.7% [-6.0%, +8.5%] |
| Totals with the 11:30 PM report (shown only) | 198 | +1.7% [+0.1%, +3.2%] | +1.6% | +3.2% [-5.0%, +10.8%] |

1. **The bet fails.** The 5 PM report makes the model slightly better and nowhere near enough.
2. **The news comes on game day.** 5 PM the evening before holds 8% of the spread effect. 5 PM on game day holds 54%, so nearly half comes out after that.
   Only 40% of teams have even reported by 5 PM the evening before.
3. **Totals finish early:** everything that moves them is public by 5 PM on game day.
4. The report can be trusted: of thousands of listings, 3 to 16 per report hour were players listed out who then played.

**What this does not show:** whether DraftKings' line had already moved when each game-day report came out. ESPN keeps only the opener and the close for past games.
Our own quote history, every 10 to 15 minutes, does show it from here on.

**Verdict:** dead at the opener. Alive on game day, as a race against the line. The February test in `lab/IDEAS.md` now takes its times from the official report, which is
archived for good, so nothing new has to be collected.

**Rerun 2026-12-30 (#70)**, same definitions, games to 2026-12-29 (1,455 spreads, 1,412 totals), on the ratings and total rebuilt on 2026-12-23.
- The shares by report hour hold: spreads 2.5, 4.3, 8.6, 15.5 and 28.3 points, totals 1.6, 5.5, 6.3, 9.2 and 9.9.
- **The test still fails.** Totals with the 5 PM report: 242 bets, +1.8% [+0.4%, +3.2%] in all, but 2027 alone is +2.6% [-0.9%, +6.1%] and the bar asks for both
  seasons. Spreads: 80 bets, +1.2% [-1.2%, +3.6%].
- The better totals come from our rebuilt total, not the report: the same model without it is worth +1.7% [+0.1%, +3.1%] on 209. That model already has its forward test (#48).
- Totals with the 11:30 PM report (shown only) read +2.3% [+1.1%, +3.7%] on 311, above zero in both seasons. It is no pass: most openers are up before that
  report, these games had been read before, and the price is the opener's, not the one on the board at 11:30. The February test (#40) uses the quote on the board.
