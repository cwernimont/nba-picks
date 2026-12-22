# Ideas backlog (NBA)

Hypotheses waiting for data. Add new ones at the bottom; move each to `findings/` when it's
been studied. Each needs a reason the market might misprice it.

NCAAB findings are hypotheses here until NBA games prove them (CLAUDE.md, rule 9). NBA line
data limits what can be tested (lab/findings/2026-12-20-history.md): consensus closes without
prices 2016-2023, nothing 2024-2025, DraftKings open and close with prices from late 2025.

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
| Injuries and rest days (star sits) | The line moves on news we don't have; ESPN's summary lists who played, after the fact | spread | needs a pre-game availability source (Data hand-off) |
| 3-in-4 nights, long road trips, time zones | Fatigue and travel compound beyond a single back-to-back | spread, total | dead: `findings/2026-12-22-spots.md` |
| Tanking and resting in April | Teams with nothing to play for rest starters; ratings average over the season | spread | dead at the close: `findings/2026-12-22-spots.md` |
| Early season prior weight | Last season's ratings carry over too much or too little; roster turnover is heavy | both | ratings grid (2026-12-20-ratings-baseline.md) |
| NBA Cup and neutral-site games | Rare, odd venues; home court is zero | spread | too few games |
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
