# Parlays: do legs win together, and what does a ticket cost?

**Hypothesis:** stacking moneylines can pay if a day's favorites win together more often than the book's multiplication assumes (test C), or if the book adds a boost.
Registered in `lab/IDEAS.md` before any result was seen.

**Data:** `python -m lab.studies.parlay_mechanics together|cost|boosts|swings`. 8,596 games with a closing moneyline. Explore 2018-21: 4,462 favorites on 652 days (ESPN's
consensus). Holdout, looked at once: 4,134 on 597 days (consensus 2022-23, DraftKings 2026-27 to date). Ranges are 95% unless marked, whole days resampled.

## Test C: legs that win together. Fails.

"Together" compares pairs of favorites on one day with pairs on different days of the same season: the part that comes from games being linked. Mispriced favorites move "real minus
independent" but not "together" (checked on made-up seasons). All figures are points of pair win rate.

| Pairs of same-day favorites | Pairs | Real minus independent win rate | Together | Needed to cover two legs' cut |
|---|---|---|---|---|
| Explore | 15,392 | -2.5 points [-4.4, -0.7] | +0.15 [-0.25, +0.56] | +2.3 |
| **Holdout** | 14,879 | **-1.4 points [-3.2, +0.6]** | **-0.08 [-0.45, +0.31]** | **+2.4** |
| Holdout, DraftKings only | 5,447 | -2.1 points [-5.2, +0.9] | -0.13 [-0.72, +0.50] | +2.4 |

The most the holdout range allows is about an eighth of what is needed. Counting every pair equally, instead of by tickets, gives +0.04 [-0.28, +0.38].

Two narrower pairs were named in the code before the first run, beyond the registration (holdout, 97.5% ranges). Both favorites at home: -0.06 [-0.73, +0.64], 5,705 pairs.
Both opponents on the second night of a back-to-back: -0.09 [-1.92, +1.73], 823 pairs. Neither passes.

For betting purposes, NBA games on one day are independent.

## What a ticket costs

Expected return at DraftKings' closing prices, 2026-27.
The cut has to be taken out of the price by a method, and the method matters. The registered power method puts most of it on underdogs; an even split shares it. Each cell is
**even split / power**. *Made after the first run:* the even split comes first because it was nearer the truth on the explore games (favorites won 66.7%, power said 68.6%, even
split 67.5%; log score better by 1.4 per 1,000 games, standard error 0.6). On DraftKings alone neither is better (-0.4, standard error 0.9).

| Leg price | Legs seen | 1 leg | 3 legs | 5 legs | 10 legs |
|---|---|---|---|---|---|
| -1000 or shorter | 108 | -3.9% / -1.0% | -11% / -3% | -18% / -5% | -32% / -10% |
| -999 to -500 | 188 | -4.0% / -1.5% | -12% / -4% | -19% / -7% | -34% / -14% |
| -499 to -300 | 272 | -4.0% / -1.9% | -12% / -6% | -19% / -9% | -34% / -18% |
| -199 to -150 | 288 | -4.1% / -3.0% | -12% / -9% | -19% / -14% | -34% / -26% |
| -149 to -110 | 334 | -4.1% / -3.7% | -12% / -11% | -19% / -17% | -35% / -31% |
| -109 to +109 | 167 | -4.3% / -4.5% | -12% / -13% | -20% / -21% | -35% / -37% |
| +110 to +149 | 336 | -4.0% / -5.2% | -12% / -15% | -19% / -23% | -34% / -41% |
| +200 to +299 | 307 | -4.1% / -8.9% | -12% / -24% | -19% / -37% | -34% / -61% |

On the even split every leg costs about 4% at any price, so no price is cheap. **Heavy favorites only look cheap on the power method, and the results don't back it:** favorites of
-999 to -300 returned -5% to -8% a leg in explore, the consensus holdout and DraftKings alike, except -4% for -499 to -300 at DraftKings.

## Boosts

Profit boost needed to break even (even split / power). Every added leg raises it. Legs from -150 to +150 need about the least at 1 to 4 legs whichever method is right.

| Leg price | 1 leg | 2 | 3 | 4 | 6 | 10 |
|---|---|---|---|---|---|---|
| -1000 or shorter | 61% / 16% | 64% / 16% | 67% / 17% | 71% / 18% | 79% / 19% | 97% / 22% |
| -999 to -500 | 32% / 11% | 35% / 12% | 38% / 13% | 41% / 14% | 49% / 16% | 67% / 21% |
| -499 to -300 | 20% / 9% | 23% / 10% | 26% / 12% | 29% / 13% | 37% / 16% | 56% / 24% |
| -199 to -150 | 12% / 8% | 14% / 10% | 18% / 13% | 21% / 15% | 30% / 21% | 52% / 36% |
| -149 to -110 | 10% / 9% | 13% / 11% | 16% / 15% | 21% / 18% | 30% / 26% | 53% / 46% |
| -109 to +109 | 9% / 10% | 12% / 13% | 16% / 17% | 20% / 22% | 30% / 33% | 55% / 59% |
| +110 to +149 | 8% / 10% | 11% / 14% | 14% / 19% | 19% / 25% | 28% / 38% | 51% / 70% |
| +200 to +299 | 6% / 14% | 9% / 22% | 14% / 33% | 18% / 46% | 28% / 75% | 51% / 154% |

DraftKings favorites of -149 to -110 returned -11% (332 legs, give or take 10), worse than either method says. Luck can explain it (2026-12-23-parlay-boosts.md), but three of them with a 30% boost lost, so never build a ticket from favorites only.

What published offers are worth per unit staked on their best same-price ticket, by the worse of the two methods. The terms come from search extracts of the linked pages, which could not be
opened from here: check them in the app. Many were for other sports or have ended. Three legs reach +400 at about -140 each or longer.

| Offer | Best ticket | Wins | Worth |
|---|---|---|---|
| Stake back as a bonus bet on any loss, 3+ legs, +400 ([BetMGM, March 2025](https://sports.betmgm.com/en/blog/ncaab/march-matchups-no-sweat-parlay-bm03/); [FanDuel, Jan 2025](https://www.fanduel.com/research/fanduel-nba-promo-offer-no-sweat-sgp-for-tnt-tuesday-nba-games-1-7-25)) | 3 legs, -150 to +150 | 7% to 16% | +42% to +45% |
| 100% on any single bet, $25 at most (Caesars welcome offer, [third party, March 2026](https://wtop.com/sports/2026/03/caesars-sportsbook-promo-code-wtopdyw-claim-10-x-25-double-winnings-for-nba-cbb-games-friday/)) | one leg, +200 to +299 | 27% | +55% |
| 50% on any bet, -200 or longer ([FanDuel, NBA, Dec 18, 2026](https://www.fanduel.com/research/fanduel-nba-promo-50-profit-boost-for-today-dec-18)) | one leg, +200 to +299 | 27% | +23% |
| 50%, 3+ legs, +400 ([BetMGM token](https://sports.betmgm.com/en/blog/promotion-betmgm-any-sport-parlay-boost-token-bm03/), also 25% and 33%) | 3 legs, -150 to +150 | 7% to 16% | +24% to +25% |
| 30%, 3+ legs, +100 ([FanDuel, NBA, Nov 29, 2026](https://sportsbook.fanduel.com/promotions/LONBAPARPBT1129)) | 3 legs, -150 to +150 | 7% to 16% | +9% to +10% |
| Stake back as a bonus bet if exactly one leg loses, 4+ legs, +400 ([BetMGM, college football](https://sports.betmgm.com/en/blog/college-football/betmgm-promo-college-football-same-game-parlay-insurance-bm03/)) | 4 legs, -199 to -150 | 14% | +7% |
| 20%, 3+ legs, +300, $50 at most ([theScore Bet, WNBA](https://thescorebethelp.zendesk.com/hc/en-us/articles/36894719251853-20-WNBA-Parlay-Profit-Boost)) | 3 legs, -150 to +150 | 7% to 16% | +1% to +3%, about $1 |
| Stake back if one of 5+ legs loses, each -200 or longer (FanDuel, [third party](https://www.sportsbettingdime.com/guides/bonuses/parlay-insurance/)) | none | | -1.5% or worse |
| Growing with legs, 2.5% for 2 to 100% for 20 (bet365, [third party](https://sailgp.com/us-betting-promos/bet365-sportsbook/parlay-boost)) | none | | below zero at NBA favorites' real returns |

A bonus bet is counted at 64% of its size, which means spending it on one +200 to +299 underdog. Spent on a -500 to -150 favorite it is worth 20% to 35%.

**Do books trim a parlay across games?** Not by any rule found. [DraftKings](https://sportsbook.draftkings.com/help/how-to-bet-parlay) and
[BetMGM](https://sports.betmgm.com/en/blog/how-to-calculate-parlay-odds-payout/) publish plain multiplication. Same-game parlays are priced apart, and BetMGM may void related legs.
Limits: DraftKings may hold a ticket's net payout to $1,650,000 ([Massachusetts rules, Oct 7, 2026](https://massgaming.com/wp-content/uploads/DraftKings-House-Rules-10.7.26.pdf)),
FanDuel to $1 million ([2024 rules](https://massgaming.com/wp-content/uploads/FanDuel-House-Rules-6.6.24.pdf)).

## Parlays against the same legs bet alone

Exact arithmetic, not results: 480 legs that pay -200, one unit a leg, the same total money either way.

| A leg is worth | Tickets of | Expected | Typical swing | Chance of finishing ahead | Longest losing run (typical) | Best stake | Season's growth at best stake |
|---|---|---|---|---|---|---|---|
| -3% | 1 leg | -14u | 16u | 17% | 5 | 0 | 0 |
| -3% | 3 legs | -42u | 57u | 22% | 13 | 0 | 0 |
| -3% | 6 legs | -80u | 159u | 23% | 28 | 0 | 0 |
| 0% | 1 leg | 0 | 15u | 48% | 5 | 0 | 0 |
| 0% | 3 legs | 0 | 58u | 49% | 12 | 0 | 0 |
| 0% | 6 legs | 0 | 173u | 40% | 25 | 0 | 0 |
| +2% | 1 leg | +10u | 15u | 72% | 5 | 4.0% | +21% |
| +2% | 3 legs | +29u | 59u | 68% | 11 | 2.6% | +13% |
| +2% | 6 legs | +61u | 182u | 54% | 23 | 1.2% | +6% |
| +5% | 1 leg | +24u | 15u | 94% | 5 | 10.0% | +239% |
| +5% | 3 legs | +76u | 61u | 89% | 10 | 6.6% | +126% |
| +5% | 6 legs | +163u | 197u | 74% | 21 | 3.3% | +50% |

- With a losing leg, 3-leg tickets lose three times as much on average. They finish ahead a little more often only because their results are wilder.
- With a real edge, a parlay earns more per dollar staked, but a bankroll can safely hold much less of it. Singles grew faster at every edge and leg count tried.
- **A parlay beats singles in three cases:** a boost or refund is offered only on parlays; the book caps each bet and the singles are already at the cap (3 legs worth +5% make +0.150u as
  singles, and a ticket on top adds +0.158u); or money is short and swings don't matter. The last two need legs that win on their own.

**Verdict:** dead for test C. Stacking multiplies what a leg is worth and adds nothing to it. Bet a parlay only for a boost of 30% or more, or a refund on any loss: the fewest legs allowed (one, if the offer allows it), each
about -150 to +150, from different games, sides drawn at random and not all favorites, and only where the two sides' implied chances add to 106% or less. Stake the offer's maximum or a quarter of
the best stake (about 0.3% of the bankroll for a 30% boost), whichever is less. Checked on real results in [boosted parlays](2026-12-23-parlay-boosts.md): at DraftKings alone 3-leg boosts have not
shown an NBA profit (102 tickets), and three games in that price range came on only 41 of 238 days (107 at -200 to +200).

**Not checked:** most offers' maximum stakes (shown only after login), which offers the owner gets, and prices at any book but DraftKings.

**Hand-off:** none.
