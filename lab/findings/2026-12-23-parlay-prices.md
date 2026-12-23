# Parlays by price: is there a range worth stacking?

**Hypothesis:** some moneyline prices may be too long. If a leg in one price range pays, a parlay of several pays more; if it loses, the parlay loses more. Test A of
the parlay study, registered in `lab/IDEAS.md` before any result was seen.

**Data:** `python -m lab.studies.parlay_prices` (`check`, then no argument, `holdout`, `context`, `after`). Closing moneylines from ESPN's game summaries: 4,469 explore games
(2018-2021) and 4,142 holdout games (2022, 2023, 2026 and 2027 to 2026-12-21). DraftKings is 1,500 of the holdout. The rest is ESPN's consensus, an average no one could
bet at. Returns are the average of every ticket a day allows, one side a game. When both sides of a game fall in one band, a coin fixed by the game id keeps one.
Ranges are 95%, whole days resampled. "Expected" uses the closing price with the cut taken out.

## Result

**Explore picked two underdog bands** out of 12: +200 to +299 (+2.9%, 916 legs) and +500 or longer (+2.8%, 462 legs). Two others were ahead (+110 to +149 at +1.2%, +300 to +499 at +0.8%).
Luck alone puts 1.5 bands of 12 ahead on average, 0 to 4 in 95% of redraws. A best band of +2.9% or more turns up by luck 15% of the time.

**The holdout, single legs: both fail.**

| Band | Holdout | DraftKings alone | Expected |
|---|---|---|---|
| +200 to +299 | -0.0% [-10.5%, +10.5%], 864 legs | +6.3% [-11.3%, +25.1%], 307 legs | -9.1% |
| +500 or longer | -17.9% [-42.3%, +8.5%], 373 legs | **-45.9% [-72.3%, -15.2%]**, 182 legs | -25.4% |

A pass needed the whole holdout range above zero, and DraftKings above zero.

**Stacked** (tickets that share no leg; the return averages every ticket the day allows):

| Band | Legs | Explore | Holdout | Holdout tickets | Cashed |
|---|---|---|---|---|---|
| +200 to +299 | 2 | +1.0% | +10.4% [-22.7%, +46.1%] | 290 | 9.5% |
| | 3 | +8.0% | -5.2% [-89.5%, +110.8%] | 113 | 2.3% |
| | 4 | -81.4% | -100% | 37 | none |
| +500 or longer | 2 | +38.9% | +3.5% [-100%, +149.9%] | 107 | 1.6% |
| | 3 | -100% | -100% | 34 | none |

Every row in a band is the same effect compounded, not a new finding. Past three legs there are too few tickets to say anything (65 at most in any cell), and no band ever had
10 games on one day.

## Context, not a test

All 12 bands on the holdout, single legs (only the two above were picked in advance):

| Band | Legs | Return | Band | Legs | Return |
|---|---|---|---|---|---|
| -1000 or shorter | 205 | +0.4% | -109 to +109 | 498 | -2.2% |
| -999 to -500 | 452 | **-7.4%** | +110 to +149 | 1,007 | **-9.0%** |
| -499 to -300 | 732 | **-6.2%** | +150 to +199 | 789 | -3.9% |
| -299 to -200 | 909 | -1.9% | +200 to +299 | 864 | -0.0% |
| -199 to -150 | 847 | -2.4% | +300 to +499 | 604 | +4.5% |
| -149 to -110 | 994 | -4.2% | +500 or longer | 373 | -17.9% |

Bold: the whole range is below zero. No band's range is above it. Two bands are ahead; luck gives 1.4.

**The great-looking tickets are luck.** Of the 96 band and leg cells, 22 were ahead in explore and 21 in the holdout; luck gives 14 on average, 6 to 23 in 95% of redraws. The best were +804% (6 legs at
-149 to -110, seven tickets) and +726% (6 legs at -199 to -150, two tickets). Luck alone matches those 21% and 27% of the time, and the first
lost everything in the holdout (three tickets). Eleven cells were ahead in both halves, against 4 by luck, partly because long NBA underdogs win more often than the redraws assume (see Checks).
Not one of the 11 has a holdout range above zero.

**Stacking favorites is the clearest loser.** Favorites from -999 to -300 lost about 6% a leg in both halves (2,467 legs), more than three times what the closing price implied. Two of them lost 10% to 21%.

## Checks

- Prices sit on the right team: with a spread of 1.5 or more, the moneyline and the spread name different favorites (or the moneyline is dead even) in 5 of 8,611 games. (Old consensus spreads were fixed with the moneyline, so this
  proves less before 2026.) No ties, repeated games or impossible prices.
- The cut is 3.7% to 4.5% every season. 37 pairs adding to less than 100% were thrown out (2018-2020, all consensus). 395 games from December 2018 to February 2019 have no consensus
  moneyline, and DraftKings starts 2025-11-24.
- **Made after the first run:** taking more of the cut off the underdog, as registered, is too hard on NBA underdogs. All seasons together, +200 to +299 was said to win 26.9% and won 29.8%;
  an even split says 28.3%. Favorites at 75% to 90% won about 3 points less than said in explore and 4 in the holdout. So the "expected" column is too low for long underdogs and too high for big favorites.
  On DraftKings' 1,500 games alone neither way is clearly better. The real returns, and so the verdict, don't use it.
- **Made after the first run:** +200 to +499 over all eight seasons returned +1.9% [-4.2%, +8.3%] on 3,022 legs. With the cut split evenly, a best band this good turns up by luck 36% of the time.
  The fair reading is that these prices have cost little, not that they pay.

**Verdict:** dead. No price range made money that holds up, so no number of legs does either. The least bad NBA range is +200 to +499, about break-even and not shown to be better than that.
Stacking it only adds swings.

**Hand-off:** none.
