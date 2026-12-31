# How long does an ordinary opening number last?
**Question:** some bets post minutes after their price was first seen. What do those minutes cost? (#112) A count, not a search for an edge: no bet, result or closing line was read.
Registered in `lab/IDEAS.md` before the run. `python -m lab.studies.number_life`, then `python -m lab.studies.feed_clock`.

**Data:** 78 opening spreads and totals first seen between 3 PM and 2 AM ET, on 6 evenings from 2026-12-23. Games with a higher-confidence bet left out: 0 (#94 reads those). 95% ranges, whole days resampled; 6 evenings make them rough.

**Result:** still at the same number, by minutes since we first saw it.

| Minutes | Spreads and totals | Spreads | Totals | Number and price |
|---|---|---|---|---|
| 5 | 100% | 100% | 100% | 100% |
| 10 | 98.7% [97%, 100%] | 100% | 97.4% | 94.9% |
| 15 | 91.0% [85%, 97%] | 92.3% | 89.7% | 76.9% |
| 30 | 89.7% [83%, 97%] | 92.3% | 87.2% | 67.9% |
| 60 | 84.6% [74%, 97%] | 87.2% | 82.1% | 61.5% |
| 120 | 70.5% [48%, 91%] | 82.1% | 59.0% | 37.2% |

**The first two rows are not real.** Exactly 100% at 5 minutes looked wrong, so the feed was checked, after the fact:
- **ESPN refreshes each game's DraftKings price about every 15 minutes.** 83% of 233 price changes came within a minute of a multiple of 15 minutes after the change before (20% if it refreshed all the time; college: 86%). Only 13 came sooner than 14 minutes.
- So "still there after 10 minutes" mostly means ESPN hasn't looked again. The first honest row is 15 minutes, one refresh.
- **DraftKings can move before we see anything.** The first number we saw was already not its opening number for 0 of 39 spreads and 4 of 39 totals, 5% together. Our bets are recorded at the number we saw, so the record is honest.

ESPN's separate odds service keeps its own copy. Reading both would save only 2.4 minutes, 1.3 on openers, so we don't (`2026-12-30-price-lag.md` in the college lab).

**What it means**
- Looking every 3 minutes catches ESPN's refresh soon after it happens. It can't show a price newer than ESPN's, which is up to about 15 minutes old. Looking more often gains nothing.
- An alert that leaves within 2 minutes of *our* seeing a price can still name a number DraftKings has left. Only a look at DraftKings itself can tell.

**Verdict:** the registered cut (90% at 10 minutes) is met, so nothing changes, but it is met by a feed that couldn't have failed it. Nobody should read it as "you have 10 minutes".

**Hand-off:** none open. A second ESPN page was tried and isn't worth it (NCAAB desk's #170). The site now says prices can be 15 minutes behind, and the limit is noted with the alert goal (NCAAB desk's #44).
