# Ideas backlog (NBA)

Hypotheses waiting for data. Add new ones at the bottom; move each to `findings/` when it's
been studied. Each needs a reason the market might misprice it.

NCAAB findings are hypotheses here until NBA games prove them (CLAUDE.md, rule 9). NBA line
data limits what can be tested (lab/findings/2026-12-20-history.md): consensus closes without
prices 2016-2023, nothing 2024-2025, DraftKings open and close with prices from late 2025.

**What's open is on GitHub** (label [`study`](https://github.com/cwernimont/nba-picks/issues?q=is%3Aopen+label%3Astudy)). This file is the
register: what was going to be tested, written before the run, and what came of it. Filed 2026-12-23 from the ideas and findings here:

- [#36](https://github.com/cwernimont/nba-picks/issues/36) Compare notes: our lab against the NCAAB lab and the live record
- [#37](https://github.com/cwernimont/nba-picks/issues/37) Scout outside research for new ideas
- [#40](https://github.com/cwernimont/nba-picks/issues/40) Read the February test: can we bet injury news before DraftKings moves?
- [#41](https://github.com/cwernimont/nba-picks/issues/41) Read the luck totals at 60 live bets
- [#42](https://github.com/cwernimont/nba-picks/issues/42) Read the forward test: does the model agreeing make a rule's bet better?
- [#43](https://github.com/cwernimont/nba-picks/issues/43) 2027 playoffs: back the team that just won by 15 or more
- [#44](https://github.com/cwernimont/nba-picks/issues/44) Test a smaller preseason prior for the first 60 days
- [#54](https://github.com/cwernimont/nba-picks/issues/54) Study: which openers go up before we look, and are they worth betting?
- [#94](https://github.com/cwernimont/nba-picks/issues/94) Study: how long does a higher-confidence number last? Waits for 60 such bets

| Idea | Why the market might miss it | Market | Status |
|---|---|---|---|
| Edge model side at the DraftKings open | The NCAAB desk's only edge was at the opener; NBA openers may also lag our ratings | spread, total | shadow book: `edge-spread-open`, `edge-total-open` (2026-12-20-shadow-book.md) |
| Back-to-back fade | The second night of a back-to-back costs ~1-2 points; the market prices it, maybe not fully at the open | spread | shadow book: `b2b-fade-open`; the model carries the term |
| Both teams on a back-to-back → under | Tired legs, slower pace, worse shooting | total | dead: the under lost 5 of 7 seasons (45.0%, n=317); the over is on watch, forward-only (`both-b2b-over`) |
| Big underdogs (10+) at the open | The NCAAB desk's 10+ dog held walk-forward; NBA blowouts and garbage time may help backdoor covers | spread | shadow book: `dog-10-open` |
| Home underdogs at the open | Public money backs road favourites | spread | shadow book: `home-dog-open` |
| ATS skid → back the dog | Public and books overweight recent covers | spread | shadow book: `ats-skid-dog` |
| Playoff unders | Playoff defence tightens and pace drops; lines lean on regular-season scoring | total | shadow book: `playoff-under`; the model carries a playoff term |
| Lopsided opener juice | DraftKings shades the side it expects the public to take | spread | shadow book: `lopsided-open-juice` (2026 only) |
| Injuries and rest days (star sits) | The line moves on news we don't have; ESPN's summary lists who played, after the fact | spread | logged from 2026-12-22: `findings/2026-12-22-absences.md`; the forward test is at the end of this file |
| 3-in-4 nights, long road trips, time zones | Fatigue and travel compound beyond a single back-to-back | spread, total | dead: `findings/2026-12-22-spots.md` |
| Tanking and resting in April | Teams with nothing to play for rest starters; ratings average over the season | spread | dead at the close: `findings/2026-12-22-spots.md` |
| Early season prior weight | Last season's ratings carry over too much or too little; roster turnover is heavy | both | ratings grid (2026-12-20-ratings-baseline.md) |
| NBA Cup and neutral-site games | Rare, odd venues; home court is zero | spread | too few games |
| Same two teams twice in a row, regular season | The line may chase the first game's score | spread, total | too few games: 129 in the holdout seasons, 200 needed; look again after 2028 (2026-12-30-scouting.md) |
| Series dynamics (game 1 vs later games, zig-zag) | The market overreacts to the last playoff result | spread | dead: `findings/2026-12-22-spots.md`; the reverse (back a 15+ point winner) is a 2027 playoff hypothesis |

### Schedule, late season and series spots, pre-registered 2026-12-22 before any run (`lab/studies/spots.py`)

Protocol: the side of each rule is fixed here. Closing lines only (openers start in 2026). Explore =
spreads 2016-2022, totals 2018-2022; holdout = 2023, 2026 and 2027 to date. A rule earns a look at
its holdout only if explore wins 52.38%+ with one-sided p < 0.05 vs 50%; it survives if the holdout
also beats 52.38%. BH q is over all rules, with 200 random placebo rules as a noise check. Flagged closes, the 2020
bubble and (for travel) neutral sites are dropped; Toronto plays from Tampa in 2021.

| Rule (side we bet) | Why the market might miss it | Market |
|---|---|---|
| `t-3in4`: opponent of a team on its 3rd game in 4 nights, itself not | Fatigue compounds beyond one back-to-back | spread |
| `t-4in6`: opponent of a team on its 4th in 6 nights, itself not | Same | spread |
| `t-both-3in4`: under when both are on 3 in 4 | Tired legs, slower pace | total |
| `t-east-late`: Pacific home team vs a visitor based in Eastern time | The visitor's body clock is 3 hours later | spread |
| `t-trip4`: home team vs a visitor on its 4th+ straight road game | Long trips wear | spread |
| `t-fly`: opponent of a team that flew 1,500+ miles on 0-1 days' rest | Travel on short rest | spread |
| `t-home-return`: visitor vs a home team in its first game after 4+ on the road | Players' first night home | spread |
| `t-altitude`: Denver or Utah at home vs a visitor on a back-to-back | Altitude hits tired legs | spread |
| `l-tank`: opponent (win% .450+) of a team 65+ games in at .350 or worse | Tanking teams sit starters; lines lag | spread |
| `l-rest`: opponent of a .650+ team in the last 7 days of the regular season | Locked seeds rest stars | spread |
| `l-tank-over`: over when both are 65+ games in at .400 or worse | Nobody defends | total |
| `l-final-over`: over in the last 7 days of the regular season | Same | total |
| `s-zigzag`: the team that lost the last game of the series | Public overreacts to one game | spread |
| `s-blowout`: the team that lost the last game by 15+ | Same, stronger | spread |
| `s-lost-home`: the team that lost the last game and is now at home | Same, plus the crowd | spread |
| `s-elim-home`: home team facing elimination | Desperation | spread |
| `s-game1`: home team in game 1 | Rest and preparation favour the better seed | spread |
| `s-total-fade`: after a series game missed its total by 10+, bet the other way | The line chases the last score | total |
| `s-game7`: under in game 7 | Tight, slow games | total |

### Free-throw weight in possessions (NCAAB #12, same day)

Expected share of free throws that end a possession: 0.44 is the NBA convention, 0.475 the college one. A
better weight would show as lower projection error on 2019-2023, checked once on 2024-2027.

Results for both sections: `findings/2026-12-22-spots.md`. All dead.

### Does the model's agreement make a rule's bet better? Pre-registered 2026-12-22 before any run (`lab/studies/agreement.py`)

The Today tab prints "Model agrees by N" beside each paper pick. Nobody has tested whether it means anything.
Model rules bet the model's side by construction, so only **model-free rules** can answer. They are all watch or retired rules here.

- **Agreement** = points the calibrated edge projection (coefficients fit on earlier seasons only) sits toward the
  bet's side, measured from the number bet, as the page prints it. Agrees: above 0.05. Disagrees: below -0.05.
- **Explore**: every model-free rule bet at the consensus close, 2020-2023. The opener rules move to the close
  here because no older openers exist, so this tests agreement, not the rules.
- **Confirm**, looked at once: 2026-2027, opener rules at DraftKings' opener with evening-before information,
  close rules at the close. Some rules were found on 2026, so their level there flatters them; the *difference*
  between agree and disagree is the test.
- **Primary tests**: (1) all model-free spread bets, (2) all model-free total bets, one bet per game, market and side.
- **Pass** = agree wins more often than disagree on explore (one-sided p < 0.05) and again on confirm, *and* the
  agree side beats its break-even on both. A pass becomes a proposed filter on the paper book. A fail means the page
  must say the note is only information, and must not rank picks by it.
- Secondary, descriptive only: agreement of 1+, 2+ and 3+ points; each rule alone.

Result: `findings/2026-12-22-agreement.md`. No.

### What is the line move worth? Pre-registered 2026-12-22 before any run (`lab/studies/clv_value.py`)

The promotion bar asks that closing-line value be *above zero*. DraftKings' cut costs about 4.5% a bet, so a rule can beat
the close by a hair on every bet and still lose. And wins and losses are so noisy that a verdict takes hundreds of
bets. If the closing line is fair, each bet's expected profit can be read from how far the line moved: price our
number at the close's own odds. That is a far steadier measure than whether the bet won.

- **Expected profit of a bet** = our line and price, valued with a normal curve centred where the close (with its cut
  taken out) puts it. The curve's width comes from results minus closes in seasons **before** 2026.
- **Is the close fair after a move?** Every 2026-27 game whose line moved, on the side it moved toward, whatever any rule said:
  1. at the close, that side wins as often as the close's odds say;
  2. at the opener, its real profit matches the expected profit.
  Each market passes if both differences are inside two standard errors (days resampled whole). If either fails, expected
  profit for that market is not used to judge anything.
- **Then each opener rule**, evening information: expected ROI with a 95% range by whole days, beside its real ROI,
  and the same bets made at the close. A rule *pays for the cut* if the range is above zero in 2026 and in 2027.
- **How long a late bettor has**: the model rules re-fired at a line 25%, 50% and 75% of the way to the close, with only that line known.
  The last share whose expected ROI range is above zero is how late a bet still makes sense.
- Expected: spreads and totals both pass; the luck rules pay for the cut; the big-underdog rules, whose move is under a third of a
  point, do not.

What it can change: what the page shows, and a proposal to the owner for the bar. No setting changes by itself.

**Second step, written after the first run and before this one.** The first run found opener rules whose move does not
pay for the cut while their record looks good. Then the profit has to come from the close being wrong too, and older
seasons can test that: bet each such rule's side at the consensus close before 2026 (model-free rules; flagged lines
dropped; -110). A rule with neither a move that pays in both seasons nor a record above 52.38% at those old closes has no evidence left
beyond the seasons it was found on: it goes to **watch**. Also measured: how much of the day's move is done 15, 30, 60
and 120 minutes after the first quote, from our own quote history. Since 2026 every DraftKings line ends in .5, so the
part-way lines are snapped to those.

**Done 2026-12-22** (`findings/2026-12-22-clv-value.md`): totals pass the fairness test, spreads fail. No NBA rule pays for the cut;
the last candidate, `edge-total-open`, is worth -2.8% a bet and is back on watch.

### Bet the predicted move. Pre-registered 2026-12-22 before any run (`lab/studies/predicted_move.py`)

The opener rules bet a fixed gap, whatever the price, and most of their moves don't pay for the cut. The clv-value study
gave a measure about 70 times steadier than results. So predict each game's move from what is known when the opener
posts, turn it into expected profit at the real price, and bet only when that is positive.

- **Prediction:** ridge regression (penalty 50, standardized inputs) of the open-to-close move, signed toward home or over. Inputs, all
  from the evening before: the efficiency model's gap to the opener, what the edge model adds to it (schedule terms, and 3-point luck on offense and defense as two inputs),
  both again from January on, DraftKings' opening price lean, the line itself, and a constant. One model per market.
- **Walk-forward:** refit every day on earlier days only (2026, then 2027), starting after 400 games. No game grades a fit it was in.
- **Bet:** the side whose predicted worth is above zero: our number and price valued at the predicted close at -110, inside the
  desk's guardrails. **Main test: cut 0.** Cuts of 1%, 2% and 3% are shown, not chosen from.
- **Pays:** the expected-ROI range (95%, whole days) is above zero in 2026 and in 2027. A market whose close failed the fairness
  test is reported the same way but is a rough guide.
- **Beats what we have** if it also makes more expected units a week than today's opener rules for that market together (one bet a game).
- 2027 is not clean: the line-movement and luck studies have looked at both seasons. So whatever passes joins the paper book on **watch** and
  only forward bets can raise it. If nothing passes, nothing changes.
- Expected: totals pay on few bets if at all; spreads probably not. The last study found no fixed rule that pays.

**Done 2026-12-22** (`findings/2026-12-22-predicted-move.md`): dead. The model finds a bet worth the cut in 4% of spreads and 7% of
totals, and neither set pays. NBA openers move on something our numbers don't hold.

### Who is out: does it explain the NBA line move? Pre-registered 2026-12-22 before any run (`lab/studies/absences.py`)

Our ratings are built from team box scores and don't know who plays. DraftKings does. ESPN's finished box scores name everyone who
sat, for every 2026 and 2027 game, so the size of the question can be measured before we collect injury news.

- **A player's value:** his minutes a game times (Game Score per minute minus 0.25, roughly a replacement player), not below zero, from
  this season's earlier games. Rotation players only: 3+ games, 15+ minutes a game, last seen with this team.
- **A team's shortage in a game:** the summed value of its rotation players who did not play. **News** = that shortage minus the
  team's average shortage in the games its ratings are built from, since the ratings already carry the usual absences.
- **Two versions.** *Seen*: who sat in the team's last game before the opener posted, which anyone knows. *Oracle*: who sits in this game,
  known only afterwards. The oracle is the most a perfect injury feed could give. No bet is ever graded on it.
- **Tests:**
  1. Oracle: share of the open-to-close move it explains on top of the predicted-move inputs, both markets. **5 points or more of R-squared in
     either market means an injury feed is worth collecting.**
  2. Is it priced by the close? Result minus close on oracle news. Expected: yes, no slope.
  3. Seen: added to the predicted-move model, same walk-forward, same main cut (0) and the same "pays in both seasons" test.
  4. The two totals rules on games with little seen news (both teams under 3 points) against the rest.
- Expected: the oracle explains a lot of spread moves and some of the totals; most of what was seen in the last game is already in
  the opener, so 3 fails.
- What passes 3 joins the paper book on **watch**. Nothing else changes a rule.

**Done 2026-12-22** (`findings/2026-12-22-absences.md`): the oracle adds 28.8 points on spreads and 7.2 on totals, so injury news is
now logged. What was seen in the last game adds nothing.

### Can we bet injury news before DraftKings moves? Pre-registered 2026-12-22, before the log has a row

Data: `data/injuries/2027.csv` against our own quote history (a quote every 10 to 15 minutes, every 3 from 3 PM to 2 AM ET since 2026-12-23). Look once, on or after 2027-02-01, or at 150 events if later.

- **Event:** a player worth 5+ Game Score points above replacement goes to Out, or comes off it, after his team's game has a DraftKings line and
  before tip. Several players of one team in one step are one event.
- **Bet, on paper:** in the step that first shows the change, the side the news helps, at the quote on the board in that same step.
- **Pays** if its expected ROI (`markets.value_at_close`, whole days resampled) is above zero with its whole 95% range. NBA spreads failed the
  fairness test, so the real ROI must be positive too.
- Also reported: the share of the move already done at that quote, by minutes since ESPN's own `reported_at`.
- Expected: most of the move is gone by then. If it is, a faster feed is the only way in, and this one is dead.

### Was the news public before the opener? Pre-registered 2026-12-22 before any run (`lab/studies/news_timing.py`, #13)

The NBA's official injury reports are archived with their time, back to the start of 2025-26. Every opener we caught since the hourly desk began
posted after 5:00 PM ET the evening before, so the 5 PM report is news a bettor had before betting. (Files before 2026 are stamped 5:30.)

- **Reports used:** the evening before at 5 PM and 11:30 PM, and game day at 1 PM and 5 PM ET. A player is *out* when listed Out or Doubtful;
  Questionable is kept apart.
- **News at a report** = value (as in the absences study) of the team's rotation players listed out, minus its usual shortage. Values and the usual
  shortage use games before the evening the opener posts. A team that hasn't reported yet (back-to-backs) counts as no news.
- **Tests:**
  1. Share of the open-to-close move explained on top of the predicted-move inputs, by report. This splits the oracle's 28.8 points (spreads) and
     7.2 (totals) by when the news was public.
  2. **The bet, main test:** 5 PM out-news and questionable-value added to the predicted-move model, same walk-forward, cut 0. It pays if the expected-ROI
     range is above zero in 2026 and in 2027. NBA spreads failed the fairness test, so on spreads the real ROI must be positive too.
  3. The same with the 11:30 PM report, shown only: by then most openers are up and may have moved.
- What passes 2 joins the paper book on **watch**, which would need the live report wired in. Nothing else changes a rule.
- Expected: most of the move comes from game-day news. The opener already holds most of what was public at 5 PM, so 2 fails.

**Done 2026-12-22** (`findings/2026-12-22-news-timing.md`): 2 fails in both markets. News public by 5 PM the evening before adds 2.4 points of the
spread's 29.0; by 5 PM on game day, 15.7. The rest comes out after that.

**Amendment to "Can we bet injury news before DraftKings moves?", 2026-12-22, before any of its data was looked at.** An event's time is the first official
report (every 15 minutes, archived) that lists the player as Out or Doubtful, or takes him off. ESPN's list is the backup where no report shows it. The bet
is at our first quote after that time. Everything else stands: look once, on or after 2027-02-01, or at 150 events if later.

### Do our NBA totals follow the league's scoring? Pre-registered 2026-12-23 before any run (`lab/studies/league_level.py`, #22)

Our totals run high this season. The likely cause is in the formula: `40.7 + 0.83 x efficiency total` pulls every game toward about 240 points,
whatever the league is scoring this year.

**Already seen, so not proof of anything here:** actual minus our total by season (2024 -2.2, 2025 -0.1, 2026 -0.1, 2027 so far -3.6) and gap-4+
records for 2026 and 2027. This season's misses are why the question was asked, so the verdict is also shown without 2027.

- **Versions**, all known the morning of the game, none using a betting line:
  - *Recent misses:* our total plus the average miss of this season's earlier games, weighted by age (half-life 10, 20, 40 or 80 days) and shrunk toward
    zero (as if 25, 50, 100 or 200 games had missed by nothing). It starts each season at zero.
  - *League center:* the same formula pulled toward the league's own rated scoring (league efficiency x league pace) instead of a fixed number.
  - *Both:* recent misses on top of the league center.
- **Choice:** lowest squared error on 2019-2023, each season graded by coefficients fit on the other four. The live total is in the contest. If it
  wins, the idea is dead and 2024-2027 is not opened.
- **Test 1, the projection:** the one chosen version, coefficients fit on 2019-2023, against the live total on 2024-2027 results. It replaces the live total if its squared
  error is lower over all games, lower in at least 3 of the 4 seasons, and still lower without 2027. The 95% range (whole days resampled) is
  reported. A bias of 2 points is about 1% of a total's squared error, so the range may well cross zero even if the fix is real.
- **Test 2, the bet:** DraftKings openers 2026-27, evening-before information, walk-forward fit, gap 5+, next to the live total. It pays if the expected-ROI
  range (`markets.value_at_close`, whole days resampled) is above zero in both seasons. If so it joins the paper book on **watch**, nothing more.
- Unlike slate calibration, which moved our totals to the day's lines and hurt the replay, nothing here looks at a line.
- If Test 1 passes, the paper rules that read our total go on betting the old number, saved next to the new one, so their records stay one rule.
- Expected: Test 1 passes narrowly. Test 2 fails: fewer false overs, but no edge that pays for DraftKings' cut.

**Done 2026-12-23** (`findings/2026-12-23-league-level.md`): Test 1 passes (squared error -5.3 a game [-7.5, -3.0]; -4.9 without 2027), so the new
total is live. Test 2 fails: better bets than the old total, but none that pay.

### Moneyline parlays: does stacking the right prices pay? Pre-registered 2026-12-23 before any result was looked at (`lab/studies/parlay_*.py`)

The owner's idea: a parlay of the right number of moneylines at the right prices may be worth more than the bets alone. For legs that don't affect each other, a
ticket's expected return is the product of its legs': (1 + e1)(1 + e2)... - 1. So stacking multiplies whatever a leg is worth, the book's cut included.
It can only pay in three ways: some prices are too long (a leg with e > 0), legs win together more than the book's multiplication assumes, or
the book pays extra (boosts). Each is tested. Same tests on both desks, judged per sport.

- **Data:** closing moneylines from ESPN's game summaries (`parlay_data`): ESPN's consensus 2018-2023, DraftKings 2026-27 (open too). Consensus is an average, not a
  counter: a profit seen only there is a lead, never a pass. Explore = 2018-2021, holdout = 2022, 2023, 2026, 2027, looked at once.
- **Scoring:** the average of every n-leg ticket a day allows, one side a game, days weighted by the tickets that share no leg; 95% ranges resample whole days.
- **Test A, price alone:** 12 price bands (`parlay_kit.BANDS`) x 1, 2, 3, 4, 5, 6, 8, 10 legs. The two bands with the best explore return on single legs go to the holdout.
  *Pass:* single-leg return above zero over its whole range in the holdout, and above zero on average at DraftKings alone.
- **Test B, picked legs:** (1) our walk-forward win chance makes the leg worth 0%, 2% or 5%; (2) favorites -150 to -500 our model likes by 2+ points more than the spread; (3) the
  consensus price beats the other providers' fair chance by 2%+; (4) opening legs whose price our model expects to shorten; (5) a few situations named before any run.
  Each rule keeps one setting, chosen on explore. DraftKings-only rules use 2026 as explore, 2027 as holdout. Same pass as A, with ranges widened for the number of rules carried.
- **Test C, legs that win together:** do a day's favorites win together more, or less, than independent games would? *Pass:* the real minus the independent win rate of pairs is
  above zero over its whole range in the holdout and bigger than two legs' cut.
- **Not a test, arithmetic:** what a ticket costs by band and legs, the boost needed to break even, and the swings and best stake of parlays against the same legs bet alone.
- **Expected:** A, B and C fail. Heavy favorites lose least per leg, so they look best and still lose more with every leg added. Boosts are the only plausible profit.

**Done 2026-12-23**: A, B and C fail (`findings/2026-12-23-parlay-{prices,picks,mechanics}.md`). The least bad range, +200 to +299, returned 0.0% (864). Stacking multiplies the book's cut. The one paying case is a
book's own boost or refund (`findings/2026-12-23-parlay-boosts.md`, checked after the fact): a 30% boost on 3 near-even legs is worth about +10% from the prices, but DraftKings' NBA results alone don't show it yet (-2% [-21%, +18%], 102 tickets).

### Better power-ranking weights, and what a team's past seasons say. Pre-registered 2026-12-23 before any run (`lab/studies/team_history.py`, `lab/studies/rating_weights.py`)

The owner's idea: where teams finished in past years, and which way they were heading, should help rate them now. Today only last season's final rating
carries over, pulled toward average by one fixed share and counted as a fixed number of games. Older seasons, trends and late form are ignored.

- **Known at the time:** a game is projected only from games before its day. A setting or coefficient for season S uses seasons before S (test H) or explore seasons only (test W).
- **Baseline:** the live ratings and live margin and total formulas (`quant.model.edge`), same games. Explore: NBA 2019-2023, NCAAB 2018-2023. Holdout, looked at once: 2024-2027.
- **Test H, history.** The preseason rating becomes a prediction of this season's strength from: final ratings one to four years back (offense, defense, pace); finishing
  position (rank, win share); the trend over those years; form late in last season against the whole season; how far the team went in the postseason; the long-run level of the
  franchise or program, and for colleges its conference. NBA seasons without box scores (2016-2018) use ratings made from scores alone. Add one group at a time, keep it only if explore improves,
  then choose how many games the prior is worth. *Pass:* squared error of the margin is lower on the holdout over all games, lower in at least 3 of its 4 seasons, and the
  95% range (whole days resampled) for each season's first 60 days is wholly below zero.
- **Test W, weights.** In this order, one at a time from the live setting: how fast the prior fades and its size apart for offense, defense and pace; recency; damping of blowouts;
  shrinking the noisy parts of a game (3-point and free-throw luck) inside the rating; strength of schedule through the solver; home court. *Pass:* the one combination chosen
  on explore has lower squared error of the margin on the holdout, range wholly below zero, and lower in at least 3 of 4 seasons.
- **Both:** the total's error may not rise by a range wholly above zero. The projection is also set against closing lines (gap share) as a check on whether it knows anything the line doesn't.
- **A pass goes live** in the ratings, on that desk only, with the paper rules' records marked. A better rating is not by itself a bet that pays; that is tested apart.
- **Seen before:** `findings` on ratings baseline / own ratings, recency and model review: recency and prior size barely matter when moved together. Those grids included some holdout seasons.
- **Expected:** H helps a little for the first weeks and fades by January, more for colleges than for the NBA (rosters turn over, programs don't). W moves little.

**Done 2026-12-23**: H is dead for the NBA (`findings/2026-12-23-team-history.md`: first 60 days -0.20 [-0.92, +0.51]). W passes and is live (`findings/2026-12-23-rating-weights.md`: margin -2.11 [-3.54, -0.67] as
registered, -2.74 [-4.05, -1.54] after repairing a fault in opening week).
- **Next, before October 2027:** the prior's early weight, on games from 2026-12-23 on. Lead: a smaller prior (7.5 to 15 games) in the first 60 days.

### Does the market remember what it said? Pre-registered 2026-12-23 before any run (`lab/studies/market_memory.py`)

Every study so far compares the line with our box-score ratings, which can't see injuries, lineups or trades. The closing line can. So rate the teams from
**past closing lines alone** (no scores, no box scores): the market's own last word on each team. If a new opener disagrees with that number, either there
is news, or the opener is off and will be corrected again.

- **Market number:** ridge ratings from this season's closing spreads (team strength plus home court, none at neutral sites) and closing totals (a level plus a part for each team).
  Recent games count more, and each season starts from a share of last season's final numbers where we have them. Flagged lines are dropped. A game is numbered only from
  closes dated before the evening its opener posts, and only once both teams have 3 lined games this season.
- **Settings** (half-life 10, 20, 40, 80 days or none; shrinkage 0.5, 1, 2 or 4 games; carry-over 0, 0.5 or 0.8), one set per market: lowest squared error predicting
  the next **closing line** in seasons through 2023. No opener and no result is used, so 2026-27 openers play no part in the choice.
- **Test A, the opener (main):** the predicted-move study with one more input, the market number's gap to the opener. Same walk-forward ridge, same guardrails, cut 0, with and without the
  new input on the same games. *Pays* if the expected-ROI range (95%, whole days) is above zero in 2026 and in 2027; where the close failed the fairness test, real ROI must also be
  above zero in both. *Helps* if the correlation with the real move is higher in both seasons.
- **Test B, the close:** when the consensus or DraftKings close sits 2, 3, 4 or 6+ points from the market number, does it overreact? Bet back toward the market number at the close, -110 where
  no price is saved. Threshold and side (back or follow) chosen on seasons through 2021; holdout 2022, 2023, 2026 and 2027 looked at once. *Passes* if explore wins 52.38%+ with one-sided p < 0.05
  against 50% and the holdout also beats 52.38% on 200+ bets.
- Shown only: each market's gap alone against the move, by size.
- **Seen before:** 2026-27 openers and closes have been read by several opener studies, never this input. A pass joins the paper book on **watch**, nothing more.
- **Expected:** A helps the correlation, more in the NBA (where who plays drives the move) than in college, and probably doesn't pay by itself. B fails.

**Done 2026-12-23** (`findings/2026-12-23-market-memory.md`): dead. A fails in both markets, and on spreads the new input makes the prediction worse. B fails explore.

### Repeat corrections: does DraftKings keep opening the same teams wrong? Pre-registered 2026-12-23 before any run (`lab/studies/repeat_moves.py`)

If a team's last few openers were all bet the same way, the opener may be slow to learn about that team, and the next one may be wrong the same way.
[The market-memory study](findings/2026-12-23-market-memory.md) asked what past *closes* say; this asks whether the *mistakes* repeat.

- **Input:** each team's average open-to-close move over its last 5 games with a trusted opener and close this season (3 at least), counted only from days before the evening the opener posts.
  Spreads: moves toward the team, home minus away. Totals: moves toward the over, both teams added.
- **Test (main), one per market:** the predicted-move study, cut 0, on the same games with and without this input. The market number failed here, so the baseline is the plain predicted-move study.
- **Passes** only if all three hold: the expected-ROI range (95%, whole days) is above zero in 2026 and in 2027; the correlation with the real move is higher in both seasons; and the expected units it adds
  over the baseline have a range above zero. The third is new: in market-memory a shuffled input cleared the first bar 1 time in 12. Where the close failed the fairness test, real ROI must also be above zero in both.
- **Seen before:** these openers and moves have been read by several studies, never as a team's own history. A pass joins the paper book on **watch**, nothing more.
- **Expected:** a small gain on totals at best. The market number should already hold most of it.

**Done 2026-12-23** (`findings/2026-12-23-repeat-moves.md`): fails. Totals go to a forward-only paper test, #48.

### Referees: is the crew in the closing line? Pre-registered 2026-12-23 before any run (`lab/studies/referees.py`)

The NBA names each game's three referees that morning. Some call more fouls, which means more free throws, and some lean toward the home team. The crew is public
for hours before tip, but few bettors rate referees, so the close may not hold all of it. ESPN's game summaries name past crews.

- **A referee's lean**, from games before today only, 2019 on (2024 and 2025 included: they have box scores but no lines):
  *fouls* = both teams' fouls minus what the two teams' own season averages expect; *home lean* = away fouls minus home fouls, minus the same difference the teams' averages expect.
  Each is a sum over his games divided by (games + 60). A crew's number is the average of its three. A referee with no games counts as zero; team averages need 5 earlier games this season.
- **Test A, totals:** over at the close for the top fifth of crews by fouls, under for the bottom fifth. **Test B, spreads:** the home side for the top fifth by home lean, the visitor for the bottom fifth.
- **Explore** 2020-2022 (2019 only warms up the numbers); the fifths are cut there and frozen. **Holdout** 2023, 2026 and 2027, looked at once and only if explore passes. -110 where no price is saved.
- **Passes** if explore wins 52.38%+ with one-sided p < 0.05 against 50%, and the holdout beats 52.38% on 200+ bets.
- **Checked first:** does the crew number predict the fouls themselves in 2020-2022? If not, the measure is empty and the tests mean nothing.
- **Shown only:** correlation of the crew's fouls number with the 2026-27 open-to-close move of the total: does the market react to the crew at all?
- **Expected:** referees do differ on fouls; the effect on points is about a point or less, and both tests fail.

**Done 2026-12-23** (`findings/2026-12-23-referees.md`): dead. The crew predicts the fouls, not the bets; neither test passed explore.

### Are NBA totals set too high in the first two weeks? Pre-registered 2026-12-23 before any run (`lab/studies/early_unders.py`, scouting round of #37)

Published: totals lines were biased early in each NBA season, and a simple rule against the close won 56.7% ([Baryla, Borghesi, Dare and Dennis 2007](https://ideas.repec.org/a/eee/finlet/v4y2007i3p155-164.html));
in 2009-2012 58.2% of first-week games went under. Teams are rusty and the market has only last season to go on. It is old and public, so it may be gone.

- **Test (main):** under at the close in every regular-season game of a season's first 14 days. Explore 2018-2021, holdout 2022, 2023 and 2027 (ESPN has no lines for 2024, 2025 or the start of 2026). -110 where no price is saved.
- **Passes** if explore wins 52.38%+ with one-sided p < 0.05 against 50%, and the holdout beats 52.38% on 200+ bets. The holdout is opened only if explore passes.
- **Shown only:** result minus total by week for the first eight weeks, explore seasons.
- **Expected:** fails; the published bias is 15 to 20 years old.

**Done 2026-12-23** (`findings/2026-12-23-early-unders.md`): dead, 53.0% of 387 on explore, p = 0.12.

### Two studies from the issue queue, pre-registered 2026-12-23 before any run

One session, with four more tests on the college desk: six chances at a lucky pass. Ranges are 95%, whole days resampled. 2027 runs through 2026-12-22.

**Does scaling our numbers to the day's lines help? (#38, `lab/studies/slate_scale.py`).** Each run fits one scale for margins and one for totals so ours match the market's typical size
that day. The setting is the college desk's and was never tested on the live NBA formula.
- Only slates with 10+ usable lines, where live scales at all (`CALIBRATE_MIN_GAMES`), with live's own function and bounds. Ratings are the live weights as of that morning.
- Explore 2019-2023 at the consensus close, each season projected by a formula fit on the other four. Holdout 2026-2027 at DraftKings' opener with the live formula, which was fit on 2019-2023.
- Measured: squared error against the result, scaled minus raw, margins and totals apart. **A market keeps its scale only if the error is lower on both sets.** This is a rule for keeping a
  setting nobody proved, so it asks for no range; the ranges are reported.
- A market that fails is switched off through the Model division. The paper rules already read the raw number, so no bet changes.
- Seen before: margin error against the opener fell from 11.41 to 11.37 on an older formula. Expected: margins help a little, because the market knows who is out. Totals do nothing.
- **Done 2026-12-23** (`findings/2026-12-23-issue-queue.md`): both markets keep their scale. Error is lower on both sets, but no range clears zero.

**Opening moneylines that disagree with their own spread (#39, `lab/studies/moneylines.py`).** The college study's test B, unchanged but for the sport: its test A waits for an NBA spread rule that pays.
- DraftKings' opening and closing moneylines, 2026 and 2027. Sides priced -500 to +500 at the opener. A curve from spread (its two prices included) to win chance is fit on 2026's *closing*
  pairs. Bet the opening moneyline wherever that curve makes it worth 2%+. The bet is valued at the closing moneyline with the cut taken out by the power method.
- **Yardstick first:** for sides whose moneyline shortened, wins minus the close's chance, both seasons together. If that range leaves out zero, nothing here can pass.
- Passes if the worth is above zero over its whole range in 2027 on 100+ bets, and above zero on average in 2026.
- Seen before: the parlay studies' returns by price band on these games. Expected: it fails as college did. The two markets are posted by one machine.
- **Done 2026-12-23** (same finding): dead. 48 bets in 2027 worth -3.0% [-5.8%, -0.1%].

**Are totals set too high in opening week? (#46), pre-registered 2026-12-23 before any run (`lab/studies/opening_week.py`).** Two papers say so of NBA seasons up to 2012 (#37). A seventh test in
the same session.
- The under at the close in every regular-season game of a season's first 7 days, one bet a game. Explore 2018-2023 at the consensus close and -110; holdout 2027 at DraftKings' close and prices.
  ESPN has no lines for the opening weeks of 2016, 2017 and 2024 to 2026.
- Passes if unders beat 52.38% on explore at one-sided p < 0.05 and make a profit on the holdout. That is about 290 and 52 games, so a pass is only a paper rule on watch for October 2027. The rest
  of the first month is printed, not chosen from.
- Expected: nothing left. The papers are old, and books have had years to read them.
- **Done 2026-12-23** (same finding): dead, 50.9% of 289 on explore. The holdout stayed closed.

**Do unders win when the total is very high? (#47), pre-registered 2026-12-23 before any run (`lab/studies/high_totals.py`).** From a 2021 paper on 2012-13 to 2018-19 (#37). The eighth test of the session.
- **Very high** = the closing total is in the top tenth of that season's closing totals on earlier days, once there are 100 of them. Bet the under at the close.
- Explore 2016-2019, consensus close at -110: it overlaps the paper, so passing here shows only that we can see what it saw. Holdout 2020-2023 (consensus) and 2026-2027 (DraftKings, real prices): new games.
- Passes if unders beat break-even at one-sided p < 0.05 on both. The top twentieth and top fifth are printed, not chosen from.
- Expected: something on explore, nothing after the paper came out.
- **Done 2026-12-23** (same finding): dead, 52.2% of 186 on explore. ESPN's NBA totals start in 2018, so explore was two seasons. The holdout stayed closed.

### Totals by their predicted move, forward only (#48). Registered 2026-12-23 before the fit (`lab/studies/total_move_fit.py`)

Two replays can't settle this ([repeat moves](findings/2026-12-23-repeat-moves.md)): our total changed on the same seasons that would judge it. So one fit is frozen and only new games count.

- **Rule `predicted-move-total-open`, on watch:** predict the opener's move with ridge (the predicted-move study's settings), then bet the side worth more than 0 after the cut at the opener's real number and price.
- **Inputs, each as the live code makes it the evening before:** our total minus the opener; what 3-point luck takes off the old total; both again from January; the price lean; the opener itself.
  Teams' recent opener moves stay out: they predicted the move better but failed their test. Two of the study's four parts are merged, because the live snapshot saves only their sum.
- **The fit** uses every 2026-27 opener through 2026-12-22. The script prints the coefficients and checks that the live rule makes the same decisions; it prints **no** win rate or return, so there is nothing to choose from.
- **Read** at 120 bets (line value and worth above zero over their whole 99% range) and at 400 (a profit too), on games from 2026-12-24 on. Retire it if the expected return is below zero at 400.

**Fit frozen 2026-12-23** on 1,436 openers: the live rule decides the same on all of them, and the rebuilt totals equal the live desk's saved ones on 2026-12-23's 15 games. Waiting for its first 120 bets, #48.

### Openers posted weeks early (#53). Registered 2026-12-25 before any run (`lab/studies/early_openers.py`)

The replay bets the opener with evening-before information. If the number went up weeks earlier, nobody could have made that bet, and the move since then flatters the rule.
A check of the replay, not a search for a bet.

- **Early openers, named by the schedule and never by the move:** games ESPN tags "NBA Cup", Christmas Day, and a season's first two nights. We can't see when old openers were posted, so this is a guess at which ones.
- **Seen before registering:** average total moves by night in 2026-27 (Cup nights about 4 points, others about 2), and that 8 of the 12 biggest total moves fell on Cup nights. **Not seen:** any rule's record with or without these games.
- **Printed:** the average size of the open-to-close move, early against the rest, in each market; then every opener rule on 2026-27, evening information, all games against without the early ones: bets, win rate, line move, expected return
  after the cut with its 95% range (whole days resampled), real return.
- **Acts if** leaving them out changes a watch or candidate rule's expected return by 1 point or more, or moves its range across zero: then a `handoff` issue asks Betting to drop these games from the published replay.
  Otherwise the note stays a note. No rule, fit or status changes here either way.
- Expected: the totals rules lose some of their line value, and none of them turns out to pay.

**Done 2026-12-25** (`findings/2026-12-25-early-openers.md`): the replay stands, no rule moves by a point. What openers do before our two-day window is waiting on the new log, #54.

### Winning and losing streaks (#59). Pre-registered 2026-12-28 before any run (`lab/studies/streaks.py`)

[A 2016 paper](https://thesportjournal.org/article/the-effect-of-momentum-on-the-nba-point-spread-market/) won 56.5% over 2001-2013 by backing teams on a winning streak and fading teams on a losing one. Two older papers found the reverse.

- **Bet (one test), the paper's rule:** at the closing spread, back a team that has won its last four or more games and bet against one that has lost its last four or more. Streaks are counted inside one regular season, from games before that
  day. A game where the two teams' streaks point at opposite sides is skipped; where they agree it is one bet.
- **Explore** 2016-2021, **holdout** 2022, 2023, 2026 and 2027, opened once and only if explore passes. Other sites' model numbers and flagged closes are left out. -110 where no price is saved.
- **Passes** if explore beats 52.38% with one-sided p < 0.05 against 50%, and the holdout beats 52.38% on 200+ bets.
- **Shown only:** hot teams and cold teams apart, and each season.
- **Seen before:** these closes by many studies, and streaks against the spread (`ats-skid-dog`); never streaks of wins or losses. **Expected:** fails.

**Done 2026-12-28** (`findings/2026-12-28-streaks.md`): dead, 48.2% of 1,925 on explore, holdout not opened.

### Fade the crowd in national TV games (#76). Pre-registered 2026-12-29 before any run (`lab/studies/tv_fade.py`)

The owner wants us betting against the public. Past bet and money percentages aren't free and cleared for us yet, so this is a **stand-in**: the games casual bettors can watch, and the sides they are known to like.

- **National TV:** ESPN's schedule lists the game on ABC, ESPN, TNT, NBC, Prime Video or Peacock. Regular season. Every other game is the comparison.
- **Two bets, no cuts:** the underdog at the closing spread, and the under at the closing total, in every national TV game. -110 where no price is saved.
- **Explore** 2016-2021 (totals start in 2018). **Holdout** 2022, 2023, 2026 and 2027 to 2026-12-27, opened once and only for a bet that passes explore.
- **Passes** if explore beats 52.38% with one-sided p < 0.025 against 50% (half of 0.05, for two bets), and the holdout beats 52.38% on 200+ bets and makes money. A pass is a paper rule on watch, nothing more.
- **Shown only:** games not on TV, and each season.
- **Seen before:** these closes by many studies, favorites and unders among them; never by TV. How many games each channel showed was counted before this was written, no results.
- **What a fail means:** this stand-in doesn't pay. It can't say what real bet percentages would do. **Expected:** fails.

**Done 2026-12-29** (`findings/2026-12-29-tv-fade.md`): dead in both markets on explore, holdout not opened. Real bet percentages wait for a source, #77.

### Spots from real public bets and money (#77). Pre-registered 2026-12-29 before any run (`lab/studies/public_money.py`)

The owner's direction: a straight public fade is no good; take in far more data and find the spots. A free, licensed file has BetMGM's share of bets and of money for 5,631 NBA games we can match.

- **Three rules, each on spreads and totals: six tests.** Bets are at BetMGM's closing number and price, graded from our own results.
  1. *Fade the crowd* (the baseline he expects to fail): back a spread side with 30% of the bets or fewer; the under when 12% or fewer are on it (four totals bets in five are overs, so 30% would be nearly every game).
  2. *Follow the big money:* back a side whose share of the money beats its share of the bets by 10 points or more on spreads, 5 on totals.
  3. *Everything combined:* ridge regression (the predicted-move settings) on 50 or so inputs: bet and money shares in all three markets, the price lean, our walk-forward number's gap to the line, the line itself, rest, the playoffs,
     and both teams' form, pace, shooting and record against the line. Fit on earlier seasons only; bets where it expects 3% or more after the cut.
- **Explore** 2022-2024 (the combined model can only bet 2023 and 2024). **Holdout** 2025 and 2026 to 2026-02-12, opened once and only for a rule that passes explore.
- **Passes** if explore beats 52.38% with one-sided p < 0.0083 against 50% (0.05 shared by six tests), and the holdout beats 52.38% on 200+ bets and makes money. A pass is a paper rule on watch, and needs a live source of percentages first.
- **Shown only:** each season, and each rule's bets split by whether our number agrees. Not a seventh test: a split that looks good is a lead, not a pass.
- **Seen before:** how the shares are spread and how many bets each rule makes, no results. ESPN closes for 2022, 2023 and 2026 by many studies; 2024-2025 closes never, because ESPN has none. We don't know the minute the percentages were read, only that the lines are closes.
- **Expected:** 1 fails; 2 and 3 are near break-even.

**Done 2026-12-29** (`findings/2026-12-29-public-money.md`): five of six fail. Totals from everything combined passed both sets (holdout 54.4% of 1,097, +1.9%), but owes nothing to the shares: see the next entry.

### The all-inputs totals model without the public's money (#79). Pre-registered 2026-12-29 before the run (`python -m lab.studies.public_money --elsewhere`)

One of #77's six tests passed: totals from everything combined, 53.6% of 1,436 on explore and 54.4% of 1,097 on the holdout. Looked at afterwards, it wins the same 53.9% with the bet and money shares taken out.

- **Test:** the same ridge model with the shares left out, fit once on all of #77's games (2022 to February 2026) and frozen; the same 3% cut; bets at the close on 2020 and 2021 (consensus lines at -110, bubble left out) and 2027 so far (DraftKings). 936 bets.
- **Passes** if it beats 52.38% with one-sided p < 0.025 against 50% and makes money. A pass is a paper rule on watch. A fail means no paper rule.
- **Seen before:** the split that suggested it, and the count of bets. These closes were used by earlier studies, never by this model. Our number's own settings were partly fit on 2020 and 2021, which can only flatter the result.

**Done 2026-12-29** (`findings/2026-12-29-public-money.md`): dead, 50.1% of 929 (-4.5%). No paper rule from either entry.

### Drop the weak rules, and a record for the bets we trust most (#90). Registered 2026-12-29 before any run (`lab/studies/confidence.py`)

The owner's direction: drop weak picks, and keep a record of the higher-confidence ones.

**1. Which rules stop betting.** Read off the published replay, never off a rule's live record:
- a rule that bets the opener or the morning line stops if, over 100+ replay bets, its expected return after the cut has its whole 95% range below zero;
- a rule that bets near the close (no later line to judge it by) stops if past seasons show no profit: its history already bars it from promotion, or 100+ bets lost money overall or in the seasons after it was found.
- Dropped means `retired`: no new bets, and its past bets stay in the full record.

**2. Higher confidence, on new games only.** A total bet at DraftKings' opener that we expect to return **more than 2% after the cut**, at the number and price on the board, by the frozen fit behind `predicted-move-total-open` (#48).
- **No look back.** #48 says two replays can't settle this fit, so trying a new cut on the same games would be a second go at a failed test. The record starts at 0-0 and the site says nothing here is proven yet.
- Spreads have no such bets: our prediction of their moves failed (`2026-12-22-predicted-move.md`, `2026-12-23-repeat-moves.md`).
- 2% is the cut the college desk registered. **Read** with #48, at 120 bets of the rule. **Expected:** two to four bets a week.

**Done 2026-12-29:** 4 rules dropped. Higher confidence is only counted on new games, from 2026-12-29. `lab/findings/2026-12-29-confidence.md`
- **Amendment to #42 (agreement test), written before any read:** rules dropped here stop posting, so from 2026-12-29 their bets in that test come from the replay (`lab/studies/agreement.py` `forward_bets`). Its bar and read date don't change.

### Is the evaluator right? (#97). Registered 2026-12-29 before any run (`quant/betting/evaluator.py`, `lab/studies/evaluator.py`)

The owner's direction: an evaluator that says whether our picks are good, and a check on the evaluator.

**The evaluator.** For each rule, the card and the higher-confidence bets: how likely is it that the true return after the cut is above zero? Returns are read against the closing line (real results for rules that bet
the close). Every average is first pulled toward what an idea picked at random is worth, which is the allowance for how many ideas we tried. **Keep** at 95% or more, **drop** at 5% or less, **watch** between, and no
verdict under 30 bets (60 this season for a rule with no past seasons). Those thresholds are fixed now, as version 1.

**Setting its starting point.** The mean and spread of 2,000 random rules, from the 2025-26 season only (`fit`). Nothing from 2026-27 goes in. One run, then the numbers are committed before the tests.

**The tests, one run each.** The evaluator is used for verdicts only if 1 passes; 2 and 3 say how far to believe it, and the site shows all three.
1. **Made-up rules** whose true return we set, read every 20 bets for 400 bets, as a real one is. **Passes** if a rule that is only as good as a random one (-4.5%) is ever called keep at most 5% of the time, and one that truly
   returns +3% is ever called drop at most 5% of the time. Shown too: how often it finds the +3% rule, and how often it keeps a break-even one.
2. **Real rules nobody picked:** the same 2,000 random rules, judged on 2025-26 and followed in 2026-27. **Passes** if the keeps return more than the drops by a range (whole days resampled) above zero, and the keeps return
   more than zero. Fewer than 10 keeps or drops: no answer, said as that.
3. **Does beating the close go with profit?** The slope of real return on expected return over every opener bet. **Passes**, for each market, if its 95% range is above zero. 100% would mean every expected dollar shows up.
- If 1 fails, the thresholds get stricter until the made-up rules pass (a new version, tuned on made-up rules only), and 2 is not run again with other cuts.
- **Seen before:** these openers and closes, by many studies; the random rules never. **What this doesn't do:** promote a rule or place a bet. The promotion bar is the owner's and doesn't change.
- **Kept up:** test 1 runs with every full run, and what bets did after each verdict is followed from today, dropped rules included. An issue opens by itself when either goes wrong.
- **Expected:** 1 passes, 2 passes in college and has few keeps in the NBA, 3 passes with less than 100% showing up.
- **Added 2026-12-29 after tests 1 to 3 ran** (no random rule was ever called keep, so test 2 can't say how keeps do): **4, shown only, no pass or fail.** Our own rules, dropped ones too, judged on their 2025-26 replay alone and
  followed in their 2026-27 replay, from the published file as it stands. It flatters us, because some of these rules were found on these seasons, and it is told that way.
- **Version 2, written 2026-12-29 before it was run.** Test 1 had only made-up rules that bet the opener. On made-up rules that bet the close, version 1 **fails**: it drops a true +3% rule 14% of the time, because results
  are ten times noisier than closing lines and the starting point decides everything. The change, for every rule: a **drop** also needs the rule's own bets, all of them together, to average below zero by
  `drop_z` = 2.58 standard errors. Keep doesn't change. Test 1 now runs on both kinds of rule and both must pass; tests 2 to 4 are not run again. It was seen first that this moves verdicts on our own rules from drop to watch
  (the ones that bet the close, and the NBA's two opener totals). A watch promotes nothing.
- **Version 3, written 2026-12-29 before it was run.** Two mistakes in reading the evidence, found on the first dry run over the real book; no threshold changes. (a) A rule judged on wins and losses was given the closing line's
  precision, so one live loss outweighed 199 past bets: its error is now never under 1/sqrt(bets). (b) Rules that bet within the last hour were judged on a line move they have no time to get; like the ones that bet the close, they are now
  judged on results. Test 1 is run again on both kinds.

**Done 2026-12-29:** version 3 passes test 1 on both kinds of rule. Test 2 has no answer (no random rule was ever kept); the drops kept losing. Test 3 passes in both markets. `lab/findings/2026-12-29-evaluator.md`

### ESPN's win chance as a second opinion on the opener (#84). Registered 2026-12-29 before any result was read; waiting

Does DraftKings' opening spread move toward ESPN's own pregame number, enough to bet?

- **Past seasons can't answer it.** ESPN drops the number at tip-off. The first win probability of the game itself was 1.1, 2.7 and 4.7 points off that morning's number in the first three games checked (2026-12-29), and it can hold
  news from after the opener, which would flatter the test. So it is saved live from 2026-12-29 (`data/espn_odds/`, `quant/data/espn_odds.py`).
- **ESPN's number:** the last one logged before we first saw the opener, never a later one; games with none are left out and counted. In points, it is 12.5 times the normal score of the home chance. 12.5 is fixed now, not fit.
- **The bet:** where ESPN and the opening spread are 3 or more points apart, ESPN's side at the opener, at the number and price we first saw. Regular season games only. One cut, spreads only: ESPN gives no total.
- **Read once**, at 120 bets with a closing line, or at the end of the regular season with what there is (under 60: no answer). **Passes if** the expected return after the cut, read against the close
  (`lab.studies.clv_value`, whole days resampled), has its whole 95% range above zero. A pass is a paper rule on watch. A fail closes it: no other cut, no totals.
- **Shown too, no pass or fail:** how much of the gap the line closes on average; the same bets where our own model agrees and where it doesn't.
- **Seen before:** ESPN's numbers and that day's lines for about 20 games, no moves and no results of a bet. **Expected:** the line moves a little toward ESPN, not enough to pay the cut.

### After an overtime game (#111). Registered 2026-12-30 before any result was read (`lab/studies/overtime.py`)

An overtime adds 5 to 10 minutes to the starters' night. The schedule numbers the market and we count (days off, back-to-backs) don't show it.

- **The spot:** regular season, one team's last game went to overtime and was at most 2 days ago; the other team's wasn't. Its last game can be of any kind, playoffs excluded because the spot is regular season only.
- **Two bets, sides fixed now, at the close:** `o-tired`, against that team on the spread; `o-under`, under the total. No split by one or two overtimes, by back-to-back, or by home and away.
- **Data and rules as in `spots.py`:** closes cleaned by `lab/lines.py`, the 2020 bubble dropped, totals from 2018. Explore 2016-2021, holdout 2022, 2023, 2026 and 2027 to date. Counted first, no result read: about 560 spreads and 295.
- **Passes if** explore beats 52.38% with one-sided p under 0.05 against 50%. Only then is that bet's holdout opened, once; it has to beat 52.38% too. A pass is a paper rule on watch. A fail closes it.
- **Shown too, no pass or fail:** how many of 200 rules that pick games at random at the same rate pass explore.
- **Expected:** dead. 19 fatigue and schedule rules were priced at the close, and college's overtime spot was nothing.

**Done 2026-12-30:** dead. Neither bet passed explore (spread 50.4%, under 54.3% with p = 0.063); the holdout was not opened. `lab/findings/2026-12-30-overtime.md`

### How long does an ordinary opening number last? (#112). Registered 2026-12-30 before the run (`lab/studies/number_life.py`)

A count, not a search for an edge: no bet, no result and no closing line is read. Some bets post minutes after their price was first seen. What do those minutes cost?

- **Data:** `lines.history` in the day snapshots. Every opening spread and total first seen between 3 PM and 2 AM ET, from 3 PM on 2026-12-23, when the desk began to look every 3 minutes in those hours. Games already tipped off by the
  time asked about drop out of that time only.
- **Left out:** every game with a higher-confidence bet, and how many there were. #94 reads those once, at 60 bets.
- **Counted:** the share still at the same number 5, 10, 15, 30, 60 and 120 minutes after it was first seen, spreads and totals apart and together, with whole days resampled. Also shown: the share where neither the number nor a price moved.
- **What it decides, fixed now:** 90% or more still there after 10 minutes, spreads and totals together, and nothing changes. Under 90%, a `handoff` issue asks Data to get bets that post late out faster.
- **Seen before:** the same count from looks every 10 to 15 minutes on December 21 to 23 (6% to 8% had moved within 10 minutes, 26% to 30% within an hour). Looks 3 minutes apart can only find a move up to 3 minutes late.
- **Expected:** about 90% at 10 minutes, so close to the cut.

**Done 2026-12-30:** the cut is met (98.7% at 10 minutes), so nothing changes, but ESPN refreshes these prices only about every 15 minutes and the count couldn't have failed. `lab/findings/2026-12-30-number-life.md`
