# Four studies from the issue queue
Pre-registered in `lab/IDEAS.md`, each run as written. One session ran eight studies, four here and four on the college desk. **None found a bet.** The one that "passed" (#38) only had to
show that a setting we already use does no harm.

**Data:** ESPN's game log to 2026-12-22, consensus closes at -110 before 2024, DraftKings opens and closes at real prices for 2026-2027. Other sites' model numbers are left out
(`2026-12-23-site-lines.md`). Ranges are 95%, whole days resampled.

## Does scaling our numbers to the day's lines help? (#38) Keep it, for both markets
`python -m lab.studies.slate_scale`. Squared error a game, scaled minus raw, on slates with 10+ lines. Below zero means the scale helps.

| Set | Margins | Totals |
|---|---|---|
| Explore 2019-2023, 1,871 games | -0.80 [-1.73, +0.12] | -2.27 [-6.37, +1.53] |
| Holdout 2026-2027, DraftKings' opener | -2.37 [-5.24, +0.21] (511) | -2.67 [-14.70, +8.21] (480) |

- The error is lower on both sets in both markets, which was the rule for keeping it. **No range clears zero, so this shows it does no harm, not that it helps.**
- It is small: a typical margin miss goes from 14.69 to 14.61 points. The totals scale hardly moves (0.99 to 1.01). In 2027 alone the margin scale made things a little worse (+2.17 [-0.55, +4.91]).

## Opening moneylines that disagree with their own spread (#39) Dead
`python -m lab.studies.moneylines`, 1,503 games.

- **The yardstick holds:** sides whose moneyline shortened won 2.0% [-0.9%, +4.9%] more than the close said.
- **The test fails:** 57 opening moneylines looked 2%+ too long from their own spread. In 2027, 48 of them were worth -3.0% [-5.8%, -0.1%]; 2026 had 9. It needed 100 in 2027 and a range above zero.
- The two markets agree to within 1.2% on average. Any opening moneyline costs 2.7% on favorites and 8.3% on underdogs.
- Afterwards, not evidence: underdogs whose moneyline shortened beat the close by 4.1% [+0.1%, +8.3%]. Nobody knows at the opener which ones will.

## Are totals set too high in opening week? (#46) Dead
`python -m lab.studies.opening_week`. Two papers found this in seasons up to 2012 (`2026-12-23-scouting.md`).

- First-week unders won 50.9% of 289 in 2018-2023 (return -2.9% [-12.6%, +6.4%]). The finals landed 0.4 points *above* the line. The holdout stayed closed.
- Week two won 55.5% of 301, p 0.14. That is what one lucky week in four looks like, so it opens no issue.
- **Not independent:** another session tested the first 14 days of 2018-2021 the same day (`lab/studies/early_unders.py`: 53.0% of 387, p 0.12, fails). The two share games, so count them as one
  piece of evidence.

## Do unders win when the total is very high? (#47) Dead
`python -m lab.studies.high_totals`. From a 2021 paper on 2012-13 to 2018-19.

- The top tenth of totals went under 52.2% of the time (186 bets, return -0.4% [-14.3%, +13.7%]), the top twentieth 48.1% of 81. The holdout stayed closed.
- ESPN has no NBA totals before 2018, so explore was two seasons, not the four registered. Too few to rule out a small edge, and nothing here suggests one.

**Verdict:** the slate scale stays as it is. The other three are dead. No setting and no bet changes.
