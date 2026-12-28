# Parlays from picked legs: can we find NBA moneylines worth stacking?

**Hypothesis:** a parlay's expected return is its legs' multiplied together, so stacking pays only if the legs are worth more than their price. Five ways of picking such
legs, plus what stacking them did. Test B of the parlay study, registered in `lab/IDEAS.md`; the exact rules are at the top of the study and were written before any return was computed.

**Data:** `python -m lab.studies.parlay_picks` (`explore`, then no argument, then `after`). Closing moneylines: ESPN's consensus 2018-2023, DraftKings 2026 and 2027 to 2026-12-21, whose
openers are here too. The consensus is an average no one could bet at. Our win chance is refit for each season on earlier seasons only, so the two model rules start in 2020.
One side a game. "Worth" is expected profit at the closing chance with the cut taken out. Ranges are 95%, whole days resampled.

## Result: no rule passes

Each rule kept one setting, chosen on explore. A pass needed a holdout return above zero over its whole range, widened to 99.4% for 8 tests, and above zero at DraftKings alone.

| Rule and setting kept | Explore | Holdout, single legs | Widened | DraftKings alone |
|---|---|---|---|---|
| 1. Our win chance makes it worth 5%+ | -3.0% (1,455) | -5.0% [-10.8%, +0.8%], 2,557 legs, 631 days | [-12.9%, +3.2%] | **-14.2% [-23.4%, -4.5%]** (882) |
| 2. Favorites -150 to -500 we like by 2+ points | +2.7% (34) | +1.3% [-8.8%, +11.2%], 142 legs, 110 days | [-13.2%, +15.0%] | -7.4% (102) |
| 3. Consensus 2%+ longer than teamrankings | -10.8% (234) | -1.5% [-19.7%, +18.0%], 195 legs, 146 days | [-26.1%, +27.3%] | none: no second provider |
| 4. DraftKings openers we expect to shorten by 1+ point of chance | **-20.8%** (172) | +2.6% [-8.9%, +13.6%], 166 legs, 54 days | [-13.3%, +17.7%] | the same |
| 5. Playoff home favorites (best of four situations) | -2.4% (157) | -8.2% [-18.4%, +1.8%], 182 legs, 119 days | [-22.7%, +6.1%] | -17.5% (58) |
| Rule 1 at DraftKings' opener | | -7.7% [-17.6%, +2.6%], 813 legs, 221 days | [-21.3%, +7.3%] | the same |
| Rule 2 at the opener | | -6.3% [-20.7%, +8.0%], 87 legs, 70 days | [-26.8%, +12.9%] | the same |
| Rule 5 at the opener | | -12.3% [-31.5%, +6.0%], 56 legs, 38 days | [-39.1%, +13.3%] | the same |

**Only rule 1 has 300 holdout legs. The real returns of all the others are noise**, the two plus signs included. For those, trust the worth column below: it uses prices, not results.

| Rule | Won | The close said | Worth at the close | Return minus every side at the same prices |
|---|---|---|---|---|
| 1 | 33.7% | 32.9% | -9.2% | -1.4% [-5.1%, +2.5%] |
| 2 | 69.7% | 67.4% | -2.5% | +4.7% [-5.1%, +14.4%] |
| 3 | 44.6% | 43.2% | -6.3% | +1.5% [-16.6%, +20.3%] |
| 4 | 69.9% | 68.2% | -0.3% [-1.4%, +0.8%] | +4.5% [-5.3%, +14.1%] |
| 5 | 64.8% | 69.3% | -2.5% | -4.1% [-13.7%, +5.7%] |
| 1 at the opener | 35.9% | 36.2% | -8.3% [-9.6%, -6.9%] | -1.9% [-9.3%, +5.4%] |
| 2 at the opener | 65.5% | 69.9% | -0.2% [-1.9%, +1.4%] | -1.8% [-15.9%, +11.4%] |
| 5 at the opener | 62.5% | 70.8% | -1.8% [-4.0%, +0.1%] | -8.4% [-27.6%, +9.3%] |

No rule wins clearly more often than its price says, and none beats a blind bet at the same prices. They are price bands in disguise: rule 1 is mostly underdogs (median price +189).

**The other situations** (explore only): rested home favorite against a team on a back-to-back -3.0% (493 legs), rested home underdog in the same spot -9.3% (172), favorite with a low
total **-5.3% [-9.4%, -1.3%]** (910).

## Stacked

Holdout tickets. Real return with its range, and what the closing prices expected.

| Legs | Rule 1: real | Expected | Tickets | Rule 4: real | Expected | Tickets |
|---|---|---|---|---|---|---|
| 1 | -5.0% [-10.9%, +0.7%] | -9.2% | 2,557 | +2.6% [-9.0%, +13.3%] | -0.3% | 166 |
| 2 | -14.9% [-27.1%, -2.0%] | -17.6% | 1,116 | +6.4% [-15.5%, +30.3%] | -0.2% | 71 |
| 3 | -15.7% [-46.8%, +29.7%] | -25.2% | 632 | +8.5% [-33.9%, +56.2%] | -0.4% | 36 |
| 4 | -60.7% [-85.3%, -22.7%] | -32.0% | 392 | +9.5% [-62.7%, +90.6%] | +1.4% | 21 |
| 5 | -63.4% [-96.7%, -6.5%] | -38.3% | 261 | -2.4% [-94.9%, +135.3%] | -5.7% | 7 |
| 6 | -36.7% [-100%, +89.2%] | -43.5% | 182 | -70.6% [-100%, -11.9%] | -7.9% | 5 |

- Rules 2, 3 and 5 rarely have two legs on one night. Two legs: -26.8% (28 tickets), -27.5% (41), +0.6% (48). Three: -85.0% (4), -100% (8), -28.0% (15). Four: only rule 5, -26.1% (4). Six: never.
- Stacking multiplied the cut, as the arithmetic says, and made the swings far wider.

## Why it fails

- **The price already knows what our model knows.** With the closing price in hand, results put a weight of -0.14 [-0.36, +0.08] on our win chance (3,878 holdout games; 0 = it adds nothing).
  At DraftKings' opener it is -0.07 [-0.41, +0.27] (1,411 games). A model with no weight can't pick legs worth more than their price.
- **The best lead is rule 4, and it only gets back to zero.** In 2027 its openers were worth 2.4% [+1.3%, +3.5%] more than other openers at the same prices, but that leaves -0.3%. In 2026 it was worth
  -2.8% [-4.4%, -1.2%]. If every game were a coin at its closing chance, it would return +2.6% or more 32% of the time, and the 8 tests together show nothing
  unusual: luck gives a best one at least as far above its price as ours (rule 1, +1.4 standard errors) 44% of the time.
- **Those openers were mostly gone.** Of 25 opening spreads and totals we watched, 36% moved within an hour and none was there at the same price by 10:07 AM
  (`2026-12-22-honest-opener.md`). Rule 4 is a bet on the prices that move. So its -0.3% is a best case, and the other opener rows are too.

## Checks made after the first run

- Splitting the cut evenly between the sides, kinder to underdogs, leaves every rule worth less than zero with its whole range: about -4% for closing legs, and at the opener
  -1.8% [-2.9%, -0.7%] for rule 4 in 2027, -3.3% for rule 1, -1.9% for rule 2 and -3.5% for rule 5. The -9% of rule 1 leans on
  the method that takes more from longshots; its real return falls between the two.
- A second count of the back-to-back situation straight from the raw files gave 497 legs at -2.8%, against 493 at -3.0%. The 4 extra have prices no book would post (both sides add to less than 100%), which the study drops.

**Not covered:** moneyline openers were not watched live, so how long they last is taken from spreads and totals. 2026 lines start on 2025-11-24. 2027 has no playoffs yet. Our ratings' settings were
tuned partly on seasons used here, which could only flatter rules 1, 2 and 4.

**Verdict:** dead. No way of picking NBA legs we have beats the price, so no number of them is worth stacking.

**Hand-off:** none.

**Rerun 2026-12-28 (#65), games through 2026-12-27.** Still dead: every rule fails. Rules 3 and 5 match the tables above exactly. Rules 1, 2 and 4 read our ratings, whose weights changed after this was published, so they move:

| Rule | Holdout, single legs | DraftKings alone |
|---|---|---|
| 1 | -6.9% [-12.7%, -1.0%], 2,474 legs | -17.9% [-26.8%, -8.6%] |
| 2 | -6.0% [-17.2%, +5.0%], 153 legs | -10.9% [-26.2%, +3.6%] |
| 4 | -0.9% [-11.2%, +9.0%], 183 legs; worth -0.3% | the same |

The code as it was on the day of publication gives -5.1% for rule 1 on today's games, so the ratings explain the change, not the line checks. The two plus signs in the first table (rules 2 and 4) are gone.
