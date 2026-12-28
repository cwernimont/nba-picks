# Better weights inside the season's ratings

**Hypothesis:** the live ratings give last season a fixed 10 games of weight, fade old games on one curve, and take every point at face value. Setting the prior's size and
fade, recency, blowouts, shooting luck, schedule strength and home court one at a time should cut the margin's error a little. Pre-registered in `lab/IDEAS.md` (test W).

**Data:** `python -m lab.studies.rating_weights [check|explore|holdout]`. Chosen on 2019-2023 (6,113 games), graded once on 2024 to 2026-12-21 (4,397). The harness matches the
live projections with live settings (182 games: margins within 0.013 points, totals within 0.022). Deleting all later games and scrambling the day's own scores changes no morning's
rating. What is in the preseason prior never changes here, only its weight.

**Each step on 2019-2023**, change in the margin's squared error (live: 183.3). Each season is projected by a formula fit on the other four:

| Step | Kept | Added in order [95%] | Alone, from live |
|---|---|---|---|
| Prior size and fade | 30 games, halving every 10 games played (was 10, never fading) | -0.66 [-1.13, -0.19] | the same |
| Offense and defense prior apart | nothing | | |
| Prior for pace (judged on totals, live 355.0) | 1.25 games (was 10) | total -0.90 [-2.01, +0.17] | total -0.93 [-2.11, +0.19] |
| Recency | half-life of 45 days (was full to day 30, half from day 90) | -0.16 [-0.71, +0.40] | +0.19 [-0.29, +0.66] |
| Recency for pace (judged on totals) | half-life of 10 days | total -1.78 [-3.93, +0.29] | total +1.97 [-0.26, +4.04] |
| Blowouts | margin more than 25 per 100 possessions beyond expected doesn't count | -0.20 [-0.40, -0.02] | -0.11 [-0.33, +0.09] |
| 3-point luck | half of opponents' 3-point luck out of the defense, none out of the offense | -0.49 [-1.12, +0.16] | -0.28 [-0.79, +0.23] |
| Free-throw luck, own-season 3P% target | nothing | | |
| Schedule strength | opponent adjustment to the power 0.7 | -0.11 [-0.29, +0.05] | -0.07 [-0.22, +0.08] |
| Mismatches, home court | nothing; 0.005 stays the best | | |
| **All together** | | **-1.57 [-2.49, -0.65]** | total -4.73 [-7.37, -2.05] |

Only the prior and the blowout cap clear zero when added; only the prior does alone. The rest got in on "better in most seasons". Recency helps only once the prior fades.

**Holdout: passes the registered mark.** New ratings and refit formula against the live model:

| | Games | Margin squared error, live | new | Change [95%] | Total, change [95%] |
|---|---|---|---|---|---|
| 2024 | 1,319 | 203.5 | 201.6 | -1.88 [-3.90, +0.13] | -9.1 [-14.0, -4.4] |
| 2025 | 1,321 | 202.6 | 200.9 | -1.75 [-4.40, +1.12] | -7.3 [-12.9, -1.5] |
| 2026 | 1,322 | 216.4 | 212.1 | -4.35 [-7.03, -1.67] | -2.1 [-7.9, +3.4] |
| 2027 so far | 435 | 202.5 | 205.5 | +2.95 [-2.45, +9.09] | +0.6 [-10.3, +13.9] |
| **All** | 4,397 | 207.0 | 204.9 | **-2.11 [-3.54, -0.67]** | **-5.5 [-8.6, -2.4]** |
| First 60 days | 1,642 | 186.4 | 188.3 | **+1.92 [-0.13, +4.07]** | -2.9 [-8.3, +2.9] |
| Days 60-119 | 1,249 | 216.8 | 214.9 | -1.92 [-4.18, +0.34] | -7.9 [-12.9, -2.9] |
| Day 120 on | 1,506 | 221.4 | 214.7 | -6.65 [-9.27, -4.06] | -6.3 [-11.3, -1.5] |

- Lower overall, range below zero: yes. Three of four seasons: yes. Totals not worse: yes. The typical miss goes from 11.22 to 11.18 points on margins, 14.71 to 14.62 on totals.
- **It is worse early.** The first 60 days got worse in 2025 (+5.1) and 2027 (+3.8), hardly changed in 2024 (+0.4), and got better in 2026 (-1.5). The gain all comes after day 60, about December 20.
- **A third of the gain is the formula, not the ratings.** Refitting the live formula on the same games, live ratings untouched, gives -0.70 [-1.02, -0.40]. Against that fairer
  baseline the new ratings are worth -1.40 [-2.75, -0.08], and the first 60 days are clearly worse: +2.28 [+0.23, +4.53].

**Against the lines:** nothing at the close. Share of our gap that shows up in the result, live to new:

| Line | Spreads | Totals |
|---|---|---|
| Consensus close 2019-23 (5,717) | +0.04 to +0.09 [-0.00, +0.19] | -0.10 to +0.03 [-0.10, +0.15]* |
| DraftKings close 2026-27 (1,505) | -0.11 to -0.08 [-0.27, +0.12] | -0.01 to -0.02 [-0.24, +0.20] |
| DraftKings open 2026-27 (1,479 and 1,461) | +0.03 to +0.12 [-0.10, +0.35] | +0.20 to +0.30 [+0.05, +0.54] |

The 2019-23 formulas were fit on those same seasons. The openers are set against that morning's ratings, which can know a night of games the opener couldn't. No bet follows from this.
\* Corrected 2026-12-28: it read -0.12 to +0.01 on 6,113 games, 396 of them other sites' projections and not closes ([why](2026-12-23-site-lines.md)).

**Made after the first run, before the holdout:**
- In 2019, which has no prior, games count only once both teams have played 10. Before that, 31 games between teams with 0 to 2 games behind them decided two steps: that version
  kept a 45-game prior halving every 5 games and a different 3-point rule (-3.26 on explore, -9.97 of it in 2019). It was never graded on the holdout.
- Solver fixes for 2019, and one longer or shorter setting tried wherever the end of a list won.

**After the holdout** (decides nothing), ranges against the refit live formula:
- The bigger, fading prior does the late work and the early damage: alone it is +1.36 [+0.49, +2.25] in the first 60 days and -3.12 [-4.11, -2.06] from day 120. On 2019-23 the same
  prior had helped early (-1.10 [-1.98, -0.25]), so a big early prior is the part that did not carry over. The late gain is in the regular season (-5.23 [-7.89, -2.71], 1,255 games);
  the playoffs are unclear (-3.56 [-8.72, +1.54], 251 games).
- Blowouts (+0.05 [-0.14, +0.24]) and the two pace settings (about 0.0) added nothing to margins.

**Seen before:** the ratings baseline grid (2026-12-20) had used these holdout seasons for shared prior sizes and recency. The team-history study (test H) had graded a prior of 7.5 games
on this holdout before this run. This choice was made without its result. Side by side on 2024-27, live formula: 7.5 games is worth -0.47 [-0.70, -0.23]; both studies get that
number. With the refit formula it is -0.14 [-0.33, +0.04], and 30 games halving every 10 is -0.43 [-1.02, +0.19]. 7.5 games does no early harm (+0.05 [-0.39, +0.50]) and gains little late (-0.46).

**The early harm was mostly a fault in the study (found while building the live version, after the holdout).** To keep average offense and defense at the league's level, the study set each group of
teams that had played each other to average, also in seasons with a prior. A team yet to play lost its preseason rating, which misjudged about 30 opening-week games a season. The live code holds one
level for the whole league and matches the study to 0.005 in every rating after opening week. Same settings, same formula, against the live model:

| Change in margin squared error [95%] | As studied | Fault fixed |
|---|---|---|
| 2024-27, all (4,397) | -2.11 [-3.54, -0.67] | **-2.74 [-4.05, -1.54]** |
| 2024 / 2025 / 2026 / 2027 so far | -1.9 / -1.8 / -4.4 / +3.0 | -2.1 / -2.9 / -4.1 / -0.2 |
| 2024-27, first 14 days (421) | +7.98 [+1.43, +15.52] | +1.32 [-1.52, +4.32] |
| 2024-27, first 60 days (1,642) | +1.92 [-0.10, +4.21] | +0.21 [-1.07, +1.53] |
| 2020-23, first 60 days (1,738; the settings were chosen here) | -1.13 [-2.96, +0.66] | -1.26 [-2.77, +0.14] |
| 2024-27, total (4,397) | -5.5 [-8.6, -2.4] | -5.6 [-8.6, -2.6] |

The typical miss goes from 11.22 to 11.16 points on margins and 14.71 to 14.61 on totals. The fix is a repair, not a setting picked for its score, but it was made with the holdout open. Refitting the formula on repaired ratings barely
moves it (0.9445, 2.2118, 0.1152), so the registered numbers stay.

**Verdict:** promoted (ratings and formula). No better and no worse than before for the first 60 days, clearly better from day 120. Before next October, test the prior's early weight again on 2027's
later games and 2028; 2024-27 is used up for that question.

**Hand-off:** done in `quant/data/ratings.py` (`config.RATING_WEIGHTS`) and `edge.PARAMS`. The study's `check` and `holdout` compare with the live code of commit 04d129d; run them there.
- Prior for offense and defense: 30 games x 0.5^(games played / 10). Prior for pace: 1.25 games.
- Recency: 0.5^(age in days / 45) for offense and defense, 0.5^(age / 10) for pace.
- Defense: take half of (opponent's 3-pointers made minus attempts x the league's 3P% this season) x 3 out of points allowed. Offense is untouched.
- Opponent adjustment: (league / opponent's rating) to the power 0.7. Hold average offense and average defense both at the league's points per 100 possessions.
- Solve once, cap each game's margin per 100 at 25 beyond what those ratings expected (half off each side), solve again.
- `PARAMS["margin"] = (0.9472, 2.2301, 0.1057)`, `PARAMS["total"] = (4.1001, 0.832, -0.3323, -7.4926)`. `HCA_EFF` and the recent-miss settings stay.
- `quant prior` must keep building next season's prior with today's settings: a prior built with the new ones was not tested. The paper rules on `old_total` and `luck_total` read these
  ratings too: they keep the old ratings (`edge.old_ratings`), so each record stays one rule.
