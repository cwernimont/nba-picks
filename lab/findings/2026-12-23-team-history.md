# Do a team's past seasons say more than last season's rating?

**Hypothesis:** a team starts each season at last season's final rating, pulled 40% to average and counted as 10 games. Older seasons, finishing position,
trend, late form, playoff runs and the franchise's long-run level are ignored, and should help, most in the first weeks. Pre-registered in `lab/IDEAS.md` (test H).

**Data:** `python -m lab.studies.team_history`. Chosen on 2019-2023 (6,269 games), graded once on 2024 to 2026-12-21 (4,397 games, 1,642 in the first 60 days of a season).
2016-2018 have no usable box scores throughout, so they are rated from scores alone and put on the same scale (net rating correlates 0.999 where both exist).
Season S's formula is fit only on seasons before it (30 team-seasons for 2019, 270 for 2027) and is pulled hard toward today's recipe.
2019, which had no prior live, gets today's recipe from 2018's score-only rating, so every season compares history with last season alone.

**How much carries over** (net rating, seasons to 2026): one season back, correlation +0.57 (300 team-seasons); two back, +0.23; three back, -0.02; four back, -0.10.
An NBA team's rating from three years ago says nothing about it now.

**Each group on 2019-2023**, change in the margin's squared error against the live prior, both at 10 games (live: 182.53 over all games, 180.15 over the first 60 days):

| Group | Alone, all games | Alone, first 60 days | Added in order, all games | Kept |
|---|---|---|---|---|
| Ratings one to four years back | -0.004 [-0.10, +0.09] | -0.05 [-0.29, +0.18] | -0.004 | yes |
| Finish (win share, place) | +0.004 [-0.04, +0.04] | -0.03 [-0.13, +0.08] | -0.033 | yes |
| Trend | -0.035 [-0.10, +0.03] | -0.10 [-0.25, +0.06] | -0.043 | yes |
| Late form | -0.090 [-0.20, +0.02] | -0.13 [-0.42, +0.16] | -0.125 | yes |
| Playoff run | +0.014 [-0.06, +0.09] | +0.03 [-0.16, +0.20] | -0.136 | yes |
| Franchise level | +0.005 [-0.06, +0.06] | +0.06 [-0.09, +0.21] | -0.130 | no |

No range clears zero. The rule was "keep it if explore improves at all", so five groups stayed on a total gain of 0.14 in 182.5 (0.07%).
As a forecast of the final net rating they barely differ: a typical miss of 3.73 against 3.77 for the live recipe (150 team-seasons). The best size for the prior was then 7.5 games.

**Holdout: fails.** The chosen prior against the live one:

| Season | Games | Squared error, live | new | Change [95%] | First 60 days [95%] |
|---|---|---|---|---|---|
| 2024 | 1,319 | 203.5 | 203.1 | -0.41 [-1.02, +0.19] | -0.46 [-1.98, +1.18] |
| 2025 | 1,321 | 202.6 | 202.0 | -0.64 [-1.12, -0.15] | -0.66 [-1.93, +0.64] |
| 2026 | 1,322 | 216.4 | 215.6 | -0.84 [-1.39, -0.29] | -0.27 [-1.59, +0.99] |
| 2027 so far | 435 | 202.6 | 203.1 | +0.50 [-0.73, +1.89] | +0.59 [-0.71, +2.02] |
| **All** | 4,397 | 207.0 | 206.5 | **-0.52 [-0.84, -0.21]** | **-0.20 [-0.92, +0.51]** |

- Lower over all games: yes. Lower in three of four seasons: yes. First 60 days wholly below zero: **no**. Totals not worse: yes (-0.15 [-0.77, +0.45]).
- **The gain over all games is not history.** Today's recipe counted as 7.5 games instead of 10 gets -0.46 [-0.70, -0.23] by itself. History on top of it, at the same size,
  is worth -0.06 [-0.25, +0.14], and -0.01 [-0.49, +0.46] in the first 60 days, where it should matter most. (This split of the ranges was made after the first run.)

**Against the lines:** nothing. Trusting our gap to the line is worth the same with either prior: spreads +0.05 at the 2019-23 close, -0.11 at the 2026-27 DraftKings close, +0.03 at its
opener with evening-before ratings. In the first 60 days at the opener (552 games) it is +0.20 [-0.19, +0.59] with the new prior and +0.23 [-0.17, +0.63] with the live one.
What the new prior changes does not predict how results miss the spread at any line. On totals it is slightly worse at the opener.

**After the first run** (decides nothing):
- What teams did next, 270 team-seasons, 2018-2026, net rating against average:

| Last season | Teams | Then | Next season | Live prior said | Next minus live prior [95%] |
|---|---|---|---|---|---|
| Finished 1-5 | 45 | +6.1 | +4.1 | +3.6 | +0.5 [-0.5, +1.4] |
| Finished 6-10 | 45 | +3.1 | +0.8 | +1.8 | -1.0 [-2.3, +0.3] |
| Finished 11-20 | 90 | +0.6 | +0.4 | +0.3 | +0.1 [-0.7, +0.9] |
| Finished 21-25 | 45 | -3.2 | -1.5 | -1.9 | +0.4 [-0.9, +1.6] |
| Finished 26-30 | 45 | -7.1 | -4.3 | -4.3 | +0.0 [-1.2, +1.2] |
| Improved by 4 or more | 42 | +3.4 | +2.9 | +2.0 | +0.8 [-0.2, +1.8] |
| Fell by 4 or more | 41 | -4.0 | -2.5 | -2.4 | -0.1 [-1.3, +1.0] |

  Today's 40% pull is about right at every finishing position. Teams on the rise may hold a little more than it says; 42 teams can't settle that.
- There is something to win, just not here: a prior that already knew the season's final rating would cut the first 60 days' error by 7.1 (2019-23) and 11.0 (2024-26). History found none of it.
- A lighter or heavier pull toward today's recipe gives the same small explore gain (-0.06 to -0.16), so the pull did not hide an effect.
- For offense and defense, only last season's rating keeps the same weight from season to season (0.46 to 0.64). The finish term on offense goes from -0.02 to +1.24 per unit of win share, late form on defense changes sign: noise.

**Verdict:** dead for the NBA. Last season's rating, pulled to average, holds what the past says about a team; rosters change too fast for more. The live prior stays.
A better one needs information about this season's roster (who joined, who left, whose minutes return), which we don't collect.
The prior's size is a separate question (test W): 7.5 games beat 10 on 2024-27 but not clearly on 2019-23 (-0.04 [-0.23, +0.15]), and those later seasons have now been seen for it.

**Limits:** four holdout seasons are 120 team-seasons, and one team's wrong prior repeats over all its early games, so days understate the doubt; resampling whole team-seasons
gives -0.20 [-0.70, +0.29] for the first 60 days, the same answer. Nothing before 2016 is logged, so "franchise level" is three to eleven years.
DraftKings openers cover 2026-27 only.
