# Boosted parlays: does the profit hold up on real results?

**Hypothesis:** the claim in [parlay mechanics](2026-12-23-parlay-mechanics.md) is wrong somewhere. It says parlays lose alone, but one with a 30% profit boost, or a refund on any loss, is worth betting.

**Everything here was made after the first run of that study.** Nothing was registered, and the holdout had been seen. It is a check, not a new test.

**Data:** `python -m lab.studies.parlay_boost_check offers|proof|ranges|favorites|dollars`, written from the raw prices and results without the study's code. Closing moneylines: ESPN's consensus 2018-23,
DraftKings 2026-27 to 2026-12-21. Every ticket a day allows, legs from -150 to +150 unless said, each from a different game. Tickets are counted as those sharing no leg. Ranges are 95%, whole days resampled.

## The offers, on real results

| Offer | Claimed | All seasons | DraftKings alone | From prices alone |
|---|---|---|---|---|
| 30%, 3 legs, +100 or longer | +9% to +10% | **+9% [+0%, +19%]**, 630 tickets | **-2% [-21%, +18%]**, 102 | +10.7% (at least +9.8%) |
| 50%, 3 legs, +400 or longer | +24% to +25% | +25% [+14%, +36%], 630 | +12% [-10%, +35%], 102 | +25.7% (at least +24.3%) |
| 50%, one +200 to +299 leg | +23% | +37% [+27%, +47%], 1,780 | +44% [+20%, +68%], 307 | no such figure |
| Refund on any loss, 3 legs, +400, bonus bet at 64% | +42% to +45% | +44% [+37%, +51%], 630 | +36% [+21%, +51%], 102 | +43.9% (at least +42.0%) |

Every claimed figure is inside what happened over all seasons, except that one +200 to +299 leg did better than claimed (NBA underdogs at that price did well; don't count on the extra). But DraftKings alone does not show a profit for either 3-leg boost: 102 tickets is too few, and that is noise either way. By season the 30% boost made -9% in 2026
[-29%, +12%] (65 tickets) and +10% in 2027 [-28%, +51%] (37). For the NBA the case rests on the price column, not on results.

**From prices alone** needs no guess about who should win. Draw each leg's side at random, with the chance its price implies. The leg then returns 1 / (1 + the book's cut) on average, whoever wins.
Across 335 DraftKings games with both sides from -150 to +150 the cut is 4.3%, so the boost's worth follows. "At least" is the case where every favorite wins.
It still assumes games are independent (tested in the mechanics finding), that the boost is paid in full, and DraftKings' prices.

The first check on real results gave +2% over all seasons and -12% at DraftKings. It kept one side of each game by a single coin. Sixty different coins give anything from -8% to +9%, and from -22% to +12% at
DraftKings. This check counts both sides, which takes the coin out.

## The favorites that lost

DraftKings favorites of -150 to -110 returned -11.7% (333 legs, give or take 9.5). They won 49.8% where the prices said 54.0%. The underdogs in the same games returned +4.2%.

- **Data problem? None found.** The closing price predicts winners better than the opener. The moneyline is out of line with its spread in 9 of 1,268 games. Dropping flagged lines leaves -10.3%. The desk's own
  pre-game record covers only 4 of these games, too few to use.
- **Luck? Quite possibly.** Of 14 price and season groups, luck alone makes one look this bad 74% of the time. The same band returned -5.8% in 2018-21 (1,093) and -0.9% in 2022-23 (686).

Three of them with a 30% boost returned -38% [-79%, +15%] on 42 tickets; three underdogs of +100 to +150 returned -18% [-72%, +48%] on 78. So the claim is safe only for a ticket that does not lean to one side. If favorites
are overpriced, their underdogs are underpriced by about as much, and a random draw of sides doesn't care. **Do not build it from favorites only.** Nor from underdogs only: that would be chasing this result.

## Which legs, how many

- **Range:** none of 8 tried is shown to be better. Legs of +150 to +300 did best in both halves with a 30% boost, but the later half is +31% [-17%, +83%], and college shows the opposite. -150 to +150 is supported by the prices, not by winning a search.
- **The advised ticket often can't be built.** Three games with both sides from -150 to +150 came on 41 of 238 NBA days. From -200 to +200 it is 107 days and costs almost nothing: 30% on 3 legs is still worth
  +10.6% (at least +9.0%). From -300 to +300, 155 days and +10.2% (at least +8.0%).
- **One leg beats three when the offer allows it.** A 30% boost on one near-even leg is worth +9.5% (at least +8.4%), about the same as on three, with far smaller swings. 50% on one is worth +18.6%.
- **Prices matter more than legs.** Add the two sides' implied chances. At 104.5% a 30% boost on 3 legs is worth +10%; at 106%, +5%; at 107%, +2%; at 108% it loses. A 50% boost still makes +13% at 108%.

## The bonus bet

Spent on one +200 to +299 leg, a bonus bet really kept 72% of its size [66%, 77%] on 1,780 legs, and 75% [63%, 87%] at DraftKings (307). The 64% is safe, even a little low. It still loses about 7 times in 10. Spent on a near-even leg it keeps about 45%, and the refund offer is then worth +27.3%.

## In dollars

One offer a day, sides drawn at random, at DraftKings' prices. "Behind" is the same at any stake. The swing is the middle 90% after 100 bets at $25.

| Offer | Wins | 30 bets at $10 / $25 / $50 | Behind after 30 | After 100 | Swing |
|---|---|---|---|---|---|
| 30%, 3 legs | 13% | +$32 / +$80 / +$159 | 45% | 37% | -$890 to +$1,512 |
| 50%, 3 legs, +400 | 13% | +$77 / +$193 / +$385 | 37% | 23% | -$671 to +$2,063 |
| 30%, one near-even leg | 50% | +$28 / +$71 / +$142 | 32% | 19% | -$212 to +$691 |
| 50%, one near-even leg | 50% | +$56 / +$139 / +$279 | 20% | 6% | -$23 to +$952 |
| Refund, 3 legs, +400 | 13% | +$132 / +$329 / +$658 | 15% | 3% | +$153 to +$2,090 |

This is pocket money, and only if the offer comes every day. A quarter of the best stake is about 0.35% of the bankroll on the 30%, 3-leg ticket ($25 needs about $7,000) and 2% on the single leg ($25 needs about $1,300).

## The small print

From search extracts; the pages could not be opened from here. Check the app.

- **Pages say:** FanDuel's December 2026 NBA tokens ([30% on 3+ legs](https://fanduel.com/research/fanduel-nba-promo-30-sgp-profit-boost-for-today-dec-16), [50% at -200 or longer](https://fanduel.com/research/fanduel-nba-promo-50-profit-boost-for-today-dec-18))
  have a maximum stake that is shown only after login. BetMGM's [parlay token](https://sports.betmgm.com/en/blog/promotion-betmgm-any-sport-parlay-boost-token-bm03/) needs 3 legs and +400 and runs out in 24 hours. Caesars boosts only the
  [part of the stake under the cap](https://www.caesars.com/sportsbook-and-casino/ks/betting/profit-boost). Action Network says cashing out at DraftKings [loses the boost](https://www.actionnetwork.com/online-sports-betting/reviews/draftkings/odds-boost).
- **Pages say, on limits:** a FanDuel Massachusetts promotion's terms let it refuse promotions to anyone "based on your wagering patterns". Betting guides say accounts that only use boosts get noticed. No book was found
  saying it limits them for that.
- **We infer:** stake no more than the cap; never cash out; a void leg can drop a ticket under the minimum and cost the token (one FanDuel promotion says a token is not given back on a void bet); the offers may stop for an account that only bets boosts.

**Verdict:** the claim holds for the NBA on prices, not on results. At DraftKings the 3-leg boosts have not shown a profit (102 tickets). The refund and the single-underdog boost are ahead there too,
on a few hundred bets. The ticket: the fewest legs the offer allows, different games, both sides of each game from -150 to +150 (to 200 if short of games), sides drawn at random by price and not all favorites, the two chances adding to 106% or
less, stake at the offer's cap at most.

**Not checked:** any book's prices but DraftKings'; whether boosted bets get the same price as the main board; real stake caps; how often the owner gets an offer; void and cash-out rules at each book.

**Hand-off:** none.
