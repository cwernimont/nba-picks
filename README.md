# The Quant · NBA desk

The Quant is a sports betting research company with one desk per sport, all on one
dashboard: open the page and switch sports with the toggle in the header
([`QUANT.md`](QUANT.md), the company charter). This repository is the **NBA desk**. The
**NCAAB desk** is [`cwernimont/ncaab-picks`](https://github.com/cwernimont/ncaab-picks). The
two desks are built the same way and worked on independently.

The NBA desk runs NBA spread and total research as an automated paper-trading desk:

- It builds its own ratings and projections from ESPN box scores.
- It prices every game against DraftKings lines.
- It paper-trades research rules at real prices. Every paper pick is locked when posted,
  graded, and checked against the closing line.
- The results are published to the shared dashboard on GitHub Pages.

It runs by itself on GitHub Actions. No app, server or AI is involved once it's set up.

**Status (December 2026): real picks are paused, as on every new desk.** The model has no
edge against the closing line. The one lead is the model's total at DraftKings'
**opening** line ([model edge](lab/findings/2026-12-20-model-edge.md),
[shadow book](lab/findings/2026-12-20-shadow-book.md)). The shadow book measures it forward. A
rule goes live only after it clears the promotion bar and the owner merges a PR that lists it
in `LIVE_RULES` and lifts `PICKS_PAUSED` ([the road to real money](QUANT.md)).

## How it works

```
ESPN lines, from the day before ─► line history (first quote = DraftKings opener)
                                                │
ESPN box scores ─► our ratings ─► edge model ───┼─► shadow book: 12 rules, 1u paper picks ─► grade + CLV
   + schedule (rest, back-to-backs, playoffs)   │                     │
                                                │          promotion bar met + owner PR
                                                │                     ▼
                                                └──────────► real picks (LIVE_RULES; paused)
```

1. **Ratings**: our own opponent-adjusted offense, defense and pace, plus four factors,
   SOS and net rating.
   - Computed once a day from every NBA box score of the season (`quant/data/ratings.py`).
   - NBA possessions use 0.44 × FTA, and pace is per 48 minutes.
   - A preseason prior from last season fades out over the first months; blowouts and opponents' hot shooting count less
     ([rating weights](lab/findings/2026-12-23-rating-weights.md)).
   - Home court is about 1.1 points ([ratings baseline](lab/findings/2026-12-20-ratings-baseline.md)).
2. **Projection** (`quant/model/edge.py`): the efficiency model plus the schedule. A team on
   the second night of a back-to-back gives up about 2.2 points, rest days count a little, and
   playoff totals run about 7 points under the regular season. Totals follow what the league is
   scoring now and how far our recent totals missed ([finding](lab/findings/2026-12-23-league-level.md)). It beats the plain efficiency
   model on margin and total error, explore and holdout.
3. **Lines**: the desk records DraftKings quotes for the next two days every 3-15 minutes. A game's first quote is the opener. Every quote passes a guard that rejects
   spreads contradicting the book's own moneyline.
4. **Shadow book** (`quant/betting/shadow.py`): 12 rules (3 retired) post flat 1u paper picks at the real
   DraftKings price, even while picks are paused.
   - The rules cover the model at the opener, back-to-back spots, big and home underdogs,
     ATS skids, playoff unders and opener juice.
   - No rule is a candidate now; `edge-luck-total-open` leads the watch list.
   - Opener bets are written the moment DraftKings posts, usually the evening before.
5. **Real picks**: rule-based. Any rule id in `LIVE_RULES` posts real 1u picks at its entry
   line. The list is empty and `PICKS_PAUSED = True`.
6. **Grade**: final scores from ESPN. Each pick, real or paper, is compared with the last
   pre-tip line (closing-line value).

All the numbers live in [`quant/config.py`](quant/config.py). Every Model or Betting setting
cites an NBA findings file. The research record is in [`lab/findings/`](lab/findings/README.md).

## What ESPN has for the NBA

| Seasons | Box scores | Lines |
|---|---|---|
| 2016-2017 | ~87% (the rest score-only) | consensus close, no prices |
| 2018 | corrupt all season: score-only | consensus close, no prices |
| 2019-2023 | complete | consensus close, no prices |
| 2024-2025 | complete | none |
| 2026- | complete | DraftKings open and close with prices |

Details: [NBA history](lab/findings/2026-12-20-history.md). Ratings and model research start in 2019.

## How it's organized

The Quant is the company. Each sport is a desk with its own repository, and inside a desk
there are five divisions. Data moves one way, and every division knows its inputs, outputs and
neighbors. Start with [`CLAUDE.md`](CLAUDE.md) (the org chart),
[`QUANT.md`](QUANT.md) (what every desk shares) and [`docs/CONTRACTS.md`](docs/CONTRACTS.md)
(the data shapes).

| Division | Code | What it does |
|---|---|---|
| Data & Platform | `quant/data/`, `quant/pipeline.py`, `.github/workflows/` | fetches ESPN, keeps the season game log, computes the ratings, writes daily snapshots, runs the service |
| Model | `quant/model/` | projections (with rest and playoffs), slate calibration, cover probabilities |
| Betting desk | `quant/betting/` | bet rules, the shadow book, staking, the ledger, grading, closing-line value |
| R&D lab | `lab/`, `quant/research/` | experiments with a holdout protocol; published studies on the Research tab |
| Site | `web/`, `quant/site/` | the shared dashboard (sport toggle) and this desk's JSON export |

Each division has a `CLAUDE.md` brief in its folder and an agent in `.claude/agents/`. It
works on `<division>/<topic>` branches and tracks its open work as GitHub issues labeled
`div:<division>`. Requests between divisions are issues labeled `handoff`.

**Analysis tools:**
- A SQL warehouse, rebuilt every run (`python -m quant sql ...`) and downloadable from the dashboard.
- An R toolkit (`lab/r/quant.R`).
- A Python stats kit (`pip install -e ".[lab]"`).
- A `lab` workflow that runs any SQL, R or Python study on GitHub's servers.

Bot output lives on the **`store` branch** and is checked out into `./data` by the workflow:
the `picks.csv` and `shadow.csv` ledgers, `snapshots/<day>.json`, `ratings.json`, and
`games/<season>.csv` box scores.

## Schedule (October through June)

- `.github/workflows/pipeline.yml`, the desk (`python -m quant desk`, the same as the NCAAB desk's).
  GitHub drops most scheduled runs, so in season one job runs for about 5h40m and then
  dispatches its successor.
  - Full run at :07 every hour, 10:07 AM to 11:07 PM ET: refreshes ratings, grades results,
    projects the slate, posts paper picks (and real ones, if any rule is live), records line moves.
  - Lines only (about 30 seconds) every 15 minutes in between, every 3 from 3 PM to 2 AM ET.
  - Every step is pushed to `store` as it finishes.
  - Crons every 2 hours restart a desk that stopped; out of season, one pass a day.
- `.github/workflows/deploy.yml`: rebuilds the site from `store` and publishes it to Pages after
  each full run and on every merge to main.
- `.github/workflows/history.yml` (manual): backfills or re-checks past seasons, one season at
  a time, each pushed as it finishes. Default `2016-2026`.
- `.github/workflows/lab-data.yml` (manual): fetches the referees and moneylines the lab studies need, only for games
  not kept yet, and saves them to `data/lab/` on the store branch.

## Run it locally

```bash
python -m quant run                 # today's betting day (Eastern time)
python -m quant run --date 2026-12-18
python -m quant lines               # record DraftKings quotes only (today + 2 days)
python -m quant history --seasons 2016-2026   # collect past seasons from ESPN
python -m quant desk --dry-run      # print the production loop's plan
python -m quant export              # rebuild site/ from existing data
python -m quant prior --season 2028 # each October: next season's ratings prior (commit the CSV)
python -m http.server -d site 8000  # view the dashboard at localhost:8000
python -m pytest -q
```

To work on real data locally, check out the store branch into `./data`:

```bash
git fetch origin store && git worktree add data store
```

## One page for both sports

`web/` is identical in both desks. The page's own desk loads its data from `data/`; the other
desk loads from `../<repo>/data/`. On GitHub Pages both repositories are served from
`cwernimont.github.io`, so either desk's page shows both sports. Each repository needs Pages
turned on (Settings → Pages → GitHub Actions). A private repository needs a paid plan for
Pages. If a desk isn't published, the toggle shows a short "not published" note for it
instead of breaking.

## Data sources and their limits

**ESPN** (`site.api.espn.com`) is the only source: the scoreboard (games, lines, scores) and
each game's summary (box score). It is public but undocumented.
- Lines are DraftKings only, and ESPN drops them once a game is final. That's why the pipeline
  saves them as it goes.
- A failed fetch is a warning on the run, not a stop.
- There is no pre-game injury or lineup data.

The parsers check what they get and skip or stop instead of picking from bad data.

For entertainment. Not financial advice.

## October restart

Before opening night, use the ending year for the new season:
1. For 2027-28, run `python -m quant prior --season 2028` with the store worktree attached.
   Commit the CSV by PR.
2. If a team moves or is renamed, fix its row in `quant/data/teams.csv` (ESPN id, name,
   conference). If a season breaks the October-June window, add it to `SEASON_WINDOWS`.
3. Check Actions → pipeline and enable it if inactive. Dispatch it once, check the run for
   fresh ratings and lines, then confirm the next scheduled run succeeds.
4. Leave the betting pause unchanged.
