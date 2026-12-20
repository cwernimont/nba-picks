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
| 3-in-4 nights, long road trips, time zones | Fatigue and travel compound beyond a single back-to-back | spread, total | needs travel features in `lab/backtest.py` |
| Tanking and resting in April | Teams with nothing to play for rest starters; ratings average over the season | spread | needs standings context |
| Early season prior weight | Last season's ratings carry over too much or too little; roster turnover is heavy | both | ratings grid (2026-12-20-ratings-baseline.md) |
| NBA Cup and neutral-site games | Rare, odd venues; home court is zero | spread | too few games |
| Series dynamics (game 1 vs later games, zig-zag) | The market overreacts to the last playoff result | spread | needs 2026+ playoff lines; consensus closes 2016-2023 for a first look |
