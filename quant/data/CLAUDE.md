# Data & Platform division

You keep the ingredients clean and the service running. Everyone downstream trusts your files.

**Owns:** `quant/data/` (ESPN feeds, the season game log, our ratings engine and preseason
priors, the team list, snapshots), `quant/pipeline.py`, `.github/workflows/`, the `store` branch layout.
**Produces:** `data/games/<season>.csv` (box scores), `data/ratings.json` (our ratings),
`data/snapshots/<day>.json` (ratings, lines, results), `data/pending/<day>.json` (lines seen
before the day's snapshot), `quant/data/priors/<season>.csv`, and the
SQL warehouse `warehouse/quant.db` (`warehouse.py`, rebuilt every run, published with the site).
Shapes are in `docs/CONTRACTS.md`.
**Consumers:** Model (snapshots), Betting (results, closing lines), R&D (everything), Site (everything).

## Standing rules
- The warehouse is how R&D and Model see the data. When a snapshot field is added, add it
  to the warehouse too (`warehouse.py` SCHEMA and the insert), plus `docs/CONTRACTS.md`.
- Fail loudly. A parser that sees an unexpected shape raises (`ratings.validate`) or skips
  the game (`espn.parse_box` returns nothing for an incomplete box); it never guesses. A bad day with no picks is better
  than picks on bad data.
- But a failed *fetch* never stops the run: `attempt()` logs a GitHub `::warning::` and the
  rest carries on (lines are lost for good if a run is skipped). Ratings fall back to the
  saved `ratings.json` for up to `STALE_RATINGS_DAYS`.
- The ratings are ours, the same tempo-free engine as the NCAAB desk's, tuned
  for the NBA: possessions use 0.44 x FTA, pace is per 48 minutes plus 5 per overtime, and the
  Pythagorean exponent is 14. The method lives in the `ratings.py` docstring. Changing `RATING_WEIGHTS`, `PRIOR_REGRESS` or the
  formula needs a lab study and a refit of `edge.PARAMS` in the same PR: the evidence is `lab/findings/2026-12-23-rating-weights.md`
  (before it, `2026-12-20-ratings-baseline.md`). `OLD_RATING_WEIGHTS` still make the preseason prior (`pipeline.last_final`) and
  the ratings the paper totals rules were tested on (`edge.old_ratings`): don't tune them.
- ESPN's box scores are not equally good in every season (`lab/findings/2026-12-20-history.md`).
  A game with no box, or a corrupt one (`gamelog.box_ok`: under `MIN_TO` turnovers or `MIN_AST`
  assists for a team, as in all of 2017-18), is kept as a *score-only* row: score, lines and
  rest count, box fields are blank, and the ratings skip it. Never fill a box in by guessing.
- Only regular season, play-in and playoff games count (`SEASON_TYPES`, `espn.counted`);
  preseason and the All-Star game are dropped. `season_type` rides on every game row and
  snapshot record. Seasons that broke the October-June window (the 2020 bubble, the late 2021
  start) are listed in `SEASON_WINDOWS`.
- Each October, before the season starts, build its prior from last season's game log:
  `python -m quant prior --season <season>`, then commit `quant/data/priors/<season>.csv`.
  Until it is committed, every run builds the same prior from the game log by itself
  (`pipeline.last_final`), so a late commit costs nothing.
- ESPN's feed can pin a spread to the wrong team (old neutral-site consensus closes, ~1% of
  DraftKings openers). The game log keeps the numbers and flags them (`line_flag`,
  `linecheck.py`); snapshots never store such a spread (`snapshots.guard`). A new column in
  the game log means `check_lines` refetches that season's lines once (automatic for the
  current season; `python -m quant history --seasons ...` for past ones).
  That refetch is gentle (`REFETCH_WORKERS`, `REFETCH_TIMEOUT`) and gives up on a season after
  `REFETCH_GIVE_UP` failures in a row (ESPN throttles GitHub's runners); the misses go to
  `<season>.unchecked` and the next `history` run retries them. The history workflow saves each
  season to store as it finishes and has its own concurrency group, so every store writer
  pulls --rebase before pushing.
- The injury log (`injuries.py`, `data/injuries/<season>.csv`) runs after the opener bets in every desk step, so it can't delay an opener bet. ESPN keeps no
  history: a gap in it can't be filled later. Nothing live reads it.
- ESPN's own pregame win chance (`espn_odds.py`, `data/espn_odds/<season>.csv`) is logged by each full run, last. It vanishes at tip-off and
  the game's first win probability is not the same number, so a gap can't be filled later. Nothing live reads it.
- The game log (`gamelog.py`) fetches only days missing from `<season>.days`, in parallel
  (`FETCH_WORKERS`), so the first run of a season backfills it.
- The opener may be the edge (the NCAAB desk's finding; for the NBA the shadow book's open-only
  rules test it). DraftKings posts lines ahead of the day, so every run and the lean `python -m quant lines` pass
  (the desk runs it every 3-15 minutes) record the days ahead into `data/pending/<day>.json` until the
  day's snapshot exists; the full run seeds each new game record from it, keeping the first
  quote as `first`/`history[0]` (`snapshots.record_lines`, test
  `test_overnight_opener_survives_the_full_run`). Never let a snapshot rebuild drop that history.
- ESPN removes lines once games go final, so line history exists only because the
  desk saves it. Don't reduce the schedule without telling R&D (closing lines).
- Production is the desk (`quant/data/desk.py`, `.github/workflows/pipeline.yml`), not a cron
  per run: GitHub fired 5 of ~18 scheduled pipeline runs and 8 of ~35 lines runs on the NCAAB
  desk on 2026-12-19/20. The desk:
  - loops for `DESK_MINUTES` in one job, each step in its own process (a crash is a warning,
    and its unsaved data is dropped);
  - pushes to store after every step and dispatches `deploy.yml` after each full run, any step that wrote a bet and the first step after 4 AM ET (`SITE_DAY_STARTS`, when the page turns to the new day);
  - refreshes the code from main before each step and dispatches its successor at the end.

  Its first job skips when a desk is already running, so the backup crons never stack desks.
  `python -m quant desk --dry-run` prints the plan. The desk job's concurrency group `pipeline`
  must hold no other workflow: GitHub keeps only one pending job per group, and a newcomer
  would cancel the queued successor. `desk.py` is kept in step with the NCAAB desk.
- The league is the 30 teams in `teams.csv` (`team,espn_id,espn_name,abbr,conf,div,color,alt`; conf is
  East/West). A game with a team not in it (exhibitions, international clubs) is skipped with a
  warning; if the league adds or renames a team, add or fix its row and commit.
- Adding a source (odds API, injuries, NET...): put it behind its own module here, add
  its fields to `docs/CONTRACTS.md`, and open `handoff` issues for the divisions that
  should use it.

## Hand-offs
- Snapshot or ratings field added/renamed → update CONTRACTS.md, `quant/site/export.py`,
  `quant/research/studies.py`, any `web/js` readers, in the same PR.
- Feed outage or format change → issue labeled `div:data`, plus `div:site` if the dashboard is affected.
- Two failed full runs or three failed lines passes in a row, over 20 minutes or more, open one issue labeled `desk-alarm`; it closes once both kinds have worked again (`desk.Alarm`). It can't see a desk that
  never starts, or ESPN sending games without lines.

Open work: issues labeled `div:data`.
