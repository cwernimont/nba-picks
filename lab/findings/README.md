# Findings

One file per study, named `<YYYY-MM-DD>-<study>.md`, written whether the idea worked or not.

```markdown
# <Study name>
**Hypothesis:** what and why the market might miss it
**Data:** dates covered, games (explore / holdout)
**Result:** explore and holdout numbers with intervals; closing-line value if relevant
**Verdict:** promote / keep watching / dead
**Hand-off:** issue link, if promoted
```

## Index

NBA desk. The NCAAB desk's findings live in `cwernimont/ncaab-picks` (`lab/findings/`); on this
desk they are hypotheses until NBA games prove them.

- [2026-12-20 NBA history from ESPN](2026-12-20-history.md): promoted as the data rules; complete box scores from 2019, 2018's are corrupt (score-only), no lines for 2024-2025, DraftKings opens with prices from late 2025.
- [2026-12-20 Ratings baseline](2026-12-20-ratings-baseline.md): promoted; recency and the prior barely matter, home court does: HCA_EFF 0.005 (the NCAAB value left margins 3.6 pts home-heavy).
- [2026-12-20 Model edge: rest, back-to-backs, playoffs](2026-12-20-model-edge.md): edge projection promoted (a back-to-back ~2.2 pts, playoffs -7 on totals); no edge at the close; totals at the DraftKings open are the lead (gap 4+ 54.9%, n=486), thin.
- [2026-12-20 Shadow book](2026-12-20-shadow-book.md): keep watching; edge-total-open is a candidate (54.1%, CLV +0.56, walk-forward); every model rule loses its edge after the open; both-b2b-under dead, its mirror on watch.
- [2026-12-22 Opener rules with evening-before information](2026-12-22-honest-opener.md): no proven NBA edge; edge-total-open 53.8% (279), +2.6%; spread and home-dog rules retired. None of 25 openers was still there at 10:07 AM; opener bets now post when the quote appears.
- [2026-12-22 3-point luck and four factors](2026-12-22-luck-totals.md): dead for margins; luck-adjusted totals at the opener 55.4% (316), +5.7%, CLV +0.62 [+0.31, +0.94]: on watch as edge-luck-total-open.
- [2026-12-22 History as a gate](2026-12-22-history-gate.md): implemented; a rule that lost over 3+ replay seasons, or since it was found, is blocked (ats-skid-dog, playoff-under), one with a shorter history needs 120 CLV and 400 ROI bets.
- [2026-12-22 Schedule, late-season and series spots](2026-12-22-spots.md): dead; 19 pre-registered rules at the close, none passes (best q 0.73). Fatigue and travel are priced, the playoff zig-zag loses. Free-throw weight dead. Closing-line rules now need a profit of one standard error.
- [2026-12-22 Does the model agreeing matter?](2026-12-22-agreement.md): no; NBA model-free bets did no better with the model on their side. The ledger now records the model's view.
- [2026-12-22 What a line move is worth after the cut](2026-12-22-clv-value.md): no NBA opener rule's moves pay for DraftKings' cut; the last candidate, `edge-total-open`, is worth -2.8% a bet: back to watch. Following spread moves at the close is dead (+9.3%, then -9.5%). *On the new ratings it is +1.1% [-0.5%, +2.6%], still not a candidate (2026-12-23-site-lines).*
- [2026-12-22 Betting the predicted line move](2026-12-22-predicted-move.md): dead; our numbers predict NBA moves poorly (correlation +0.18 and +0.14) and almost never see one that pays.
- [2026-12-22 Who is out](2026-12-22-absences.md): collect; who sits explains another 29 points of the spread move, against 9 for our whole model, and the opener doesn't hold it. Who missed the last game is already priced. ESPN's injury list is now logged; a forward test is pre-registered. *Rerun 2026-12-30 on the rebuilt ratings: same verdict.*
- [2026-12-22 Was injury news public before the opener?](2026-12-22-news-timing.md): dead at the opener (5 PM report: +0.6% and +0.4%, neither clear of zero). Half the spread effect is public by 5 PM on game day, the rest later. The February test now uses the official report times. *Rerun 2026-12-30: still fails, 2027 alone does not clear zero.*
- [2026-12-23 Do our totals follow the league's scoring?](2026-12-23-league-level.md): promoted to the projection; totals now follow the league and their own recent misses (squared error -5.3 a game [-7.5, -3.0], 2024-27). No bet: the opener bets it picks are worth -0.7% [-2.3%, +0.9%].
- [2026-12-23 Parlays by price](2026-12-23-parlay-prices.md): dead; no price range of 12 makes money, so no number of legs does. Least bad, +200 to +299: 0.0% (864) in the holdout.
- [2026-12-23 Parlays of picked legs](2026-12-23-parlay-picks.md): dead; five ways of picking moneylines, none beats the price (our win chance: -5.0%, 2,557 legs).
- [2026-12-23 Parlays: do legs win together, and what does a ticket cost?](2026-12-23-parlay-mechanics.md): dead; games on one night are independent (-0.08 points, +2.4 needed). Every leg adds about 4% of cut. Only a book's boost or refund can pay.
- [2026-12-23 Boosted parlays](2026-12-23-parlay-boosts.md): holds on prices (30% on 3 near-even legs about +10%), not yet on DraftKings' NBA results (-2%, 102 tickets). Never favorites only.
- [2026-12-23 What past seasons say about a team](2026-12-23-team-history.md): dead for the NBA; last season's rating already holds it (first 60 days -0.20 [-0.92, +0.51]).
- [2026-12-23 Better weights inside the ratings](2026-12-23-rating-weights.md): promoted; a bigger, fading prior, smoother recency, capped blowouts and less 3-point luck in defense cut margin squared error by 2.74 a game [-4.05, -1.54], all late in the season. No bet at the close.
- [2026-12-23 Does the market remember what it said?](2026-12-23-market-memory.md): dead; teams rated from past closing lines don't help predict where NBA openers move (spread correlation falls in both seasons), and the close doesn't overreact. College spreads passed; it doesn't carry over.
- [2026-12-23 Does DraftKings keep opening the same teams wrong?](2026-12-23-repeat-moves.md): spreads dead; totals moves are easier to predict in both seasons but add no units (+0.4 [-2.7, +3.3]). Only fresh games can settle totals.
- [2026-12-23 Is the referee crew in the closing line?](2026-12-23-referees.md): dead; crews really do differ in fouls called (correlation +0.19), but betting totals (51.6% of 1,320) or spreads (50.2%) on them doesn't pay.
- [2026-12-23 Are NBA totals set too high in the first two weeks?](2026-12-23-early-unders.md): dead; the published early-season under won 53.0% of 387 on explore (p = 0.12), holdout not opened.
- [2026-12-23 Four studies from the issue queue](2026-12-23-issue-queue.md): no bet found. The slate scale stays (error lower on both sets, no range clears zero); opening moneylines, opening-week unders and very high totals are dead.
- [2026-12-23 Old closes that were never betting lines](2026-12-23-site-lines.md): promoted (plumbing); 457 closes before 2024 were numberFire's or TeamRankings' own numbers. No rule changes status; `both-b2b-over` falls from +4.3% to +1.5%. *2026-12-28: five studies had skipped the check; rerun, no verdict changes (#63).*
- [2026-12-23 Scouting round 1](2026-12-23-scouting.md): five sources, abstracts only; two new ideas, both tested and dead.
- [2026-12-23 Compare notes, round 1](2026-12-23-compare-notes.md): nothing new to try from the college lab; too few live bets to judge any rule.
- [2026-12-25 Does the replay count openers posted weeks early?](2026-12-25-early-openers.md): the replay stands; leaving out NBA Cup, Christmas and opening nights changes no rule's expected return by a point (luck totals +1.3% to +1.2%). Quotes up to 7 days out are now logged.
- [2026-12-25 Scouting round 2](2026-12-25-scouting.md): two papers read in full. Recent form moves the line but pays nothing at the opener, every strategy loses after the cut (18,132 games), and the famous big home underdogs were 50 games. No new study.
- [2026-12-28 Do winning and losing streaks beat the spread?](2026-12-28-streaks.md): dead; a paper's 56.5% rule (back 4+ wins, fade 4+ losses) won 48.2% of 1,925 closes in 2016-2021, below break-even every season. The other side doesn't pay either.
- [2026-12-28 Scouting round 3](2026-12-28-scouting.md): three sources, one read in full; one new idea, streaks (#59), tested and dead.
- [2026-12-29 Fading the crowd in national TV games](2026-12-29-tv-fade.md): dead; underdogs in national TV games won 49.5% (884) and unders 52.5% (608, p = 0.112), short of the bar.
- [2026-12-29 Where can we get the book's side of the market?](2026-12-29-book-side-sources.md): one free, licensed file (BetMGM, NBA only), and it finds no bet that pays. Playbook ($39.99 a month) is the best paid feed; Kalshi, DraftKings and Polymarket US don't allow our use.
- [2026-12-29 Do real public bets and money point to NBA bets that pay?](2026-12-29-public-money.md): dead; fading the crowd and following the big money fail on spreads and totals. A totals model on everything passed (54.4% of 1,097) without needing the public's money, then failed on unused seasons (50.1% of 929). Don't buy a feed for the NBA close.
- [2026-12-29 Drop the weak rules, and a record for the bets we trust most](2026-12-29-confidence.md): weak rules dropped (4); a higher-confidence record for predicted totals starts at 0-0, with nothing proven yet.
- [2026-12-29 Is the evaluator right?](2026-12-29-evaluator.md): promoted; keep, watch or drop for every rule. On made-up rules it never keeps a worthless one and drops a good one at most 1% of the time; beating the close goes with profit. No keep has been tested on new games yet.
- [2026-12-30 Scouting round 4](2026-12-30-scouting.md): three sources, summaries only; no new study. The same teams meeting twice in a row is untested in the regular season, with too few games until after 2028.
- [2026-12-30 Is a team tired the game after an overtime?](2026-12-30-overtime.md): dead; the spread is priced (50.4% of 534) and the under (54.3% of 335, p = 0.063) missed the bar. Holdout not opened.
- [2026-12-30 How long does an ordinary opening number last?](2026-12-30-number-life.md): counted, nothing changes; 91% are still there after 15 minutes and 71% after two hours. ESPN refreshes DraftKings' prices only about every 15 minutes, so nothing shorter can be read, and 5% of openers had moved before we saw them.
