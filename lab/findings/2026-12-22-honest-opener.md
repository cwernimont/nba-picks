# The NBA opener rules with only what was known when the opener posted

**Hypothesis:** the paper book bet DraftKings' opener at 10:07 AM ET with that morning's ratings,
but the opener posts the evening before. The rules may owe their record to the extra information,
or to a price nobody could still take (NCAAB desk issue #30).

**Data:** `python -m lab.studies.honest_opener`. 2026-27 DraftKings openers, edge model fit
walk-forward, raw projection. "Evening" = ratings and team context through the day before
yesterday; rest days still count tonight's game, because the schedule is public.

**Result**

- **The price was not there.** Of 25 opening numbers seen before the morning (2026-12-21 and 22),
  36% moved within an hour, 5 still showed at 10:07 AM and none at the same price. 20 of the
  35 paper bets so far were written that way.

| Rule at the opener | Morning information | Evening information | CLV [95%], evening |
|---|---|---|---|
| edge-total-open (gap 5+) | 284 · 53.5% · +2.1% | 279 · 53.8% · +2.6% | +0.47 [+0.13, +0.80] |
| edge-spread-open (gap 3+) | 444 · 50.2% · -4.3% | 445 · 50.1% · -4.4% | +0.29 [+0.11, +0.48] |
| b2b-fade-open | 74 · 51.4% · -2.1% | the same | +0.51 [+0.14, +0.89] |
| dog-10-open | 339 · 51.0% · -2.5% | the same | -0.07 |
| home-dog-open | 612 · 48.5% · -7.3% | the same | -0.06 |

- The total rule by gap, evening information: 3+ 53.6%, 4+ 53.0%, 5+ 53.8%, 6+ 56.0%, 7+ 52.8%.
  By season at 5+: 2026 +4.7%, 2027 -0.9%.

**Verdict:** evening information costs nothing, but **no NBA rule here has a proven edge**.
- `edge-total-open` stays a candidate; its ROI interval includes zero.
- Retired (nothing new is posted; the record stays): `home-dog-open` (-7.3% on 612),
  `edge-spread-open` (-4.4% on 445, both seasons negative; it wins closing-line value and still loses) and its
  morning twin `edge-spread-first` (-9%).
- Opener bets are now written by `quant lines` when the quote appears (`OPEN_POST_MINUTES`,
  `entry_at`), as at the NCAAB desk.

**Hand-off:** none. The better total is in 2026-12-22-luck-totals.md.
