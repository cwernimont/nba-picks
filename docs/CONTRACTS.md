# Contracts between divisions (NBA desk)

The shapes every division relies on. They match the NCAAB desk's field for field except where
this file says NBA; the sign conventions and the site JSON are shared by The Quant (`QUANT.md`). Change one only together with all its
consumers, in one PR (see CLAUDE.md, rule 1).

## Sign conventions (everyone)

- `margin` = home points − away points
- `home_spread` = market line for the home team; negative = home favored
- Home covers when `margin + home_spread > 0`
- A pick's `line` is from the **bettor's** side: away +3.5, home −6.5, over/under 224.5
- Prices are American odds (`-110`, `+105`)
- The betting day is the America/New_York date

## `data/snapshots/<YYYY-MM-DD>.json` (store branch)

Written by **Data** each run, annotated by **Model**, read by Betting, R&D, Site.

```jsonc
{
  "date": "2026-12-18", "season": 2027, "created": "<UTC ISO>",
  "league": {"eff": 114.8, "tempo": 99.6},            // Data: NBA means, frozen at creation
  "params": {"hca_eff", "model_weight", "spread_sigma", "total_sigma",
             "projection"},                              // Data: model settings at creation (audit); projection = C.PROJECTION
  "calibration": {"spread_scale": 1.13, "total_scale": 1.01,
                  "n_spread": 32, "n_total": 32},        // Model: refit every run
  "games": {
    "<espn event id>": {
      "id": "...", "tipoff": "<UTC ISO>", "neutral": false, "status": "STATUS_SCHEDULED",
      "home": "<team name>", "away": "<team name>",   // names from quant/data/teams.csv
      "season_type": 2,                                  // Data: ESPN's 2 regular, 3 playoffs, 5 play-in (NBA)
      "event": "East First Round - Game 1" | null,       // Data: ESPN's notes headline (series, cup), refreshed each run
      "ratings": {"home": Rating, "away": Rating},       // Data: frozen at first sight
      "proj": {"home_pts", "away_pts", "poss", "margin", "total",   // Model: raw, frozen once made
               "rest": {"home", "away"},                 // NBA: days of rest before the game (0 = back-to-back), null if unknown
               "recent_miss",                            // NBA, from 2026-12-23: points this season's totals have been missing by lately, already in `total` (edge.recent_miss)
               "old_total",                              // NBA, from 2026-12-23: the total before that change (edge.OLD_TOTAL, on ratings with the old weights, edge.old_ratings); edge-total-* rules read it, absent = `total`; predicted-move-total-open reads it with `total` and `luck_total`
               "luck_total"},                            // NBA: the old total with 3-point luck taken out (edge.luck_total), null early; edge-luck-total-open and predicted-move-total-open
      "lines": {                                         // Data
        "book": "DraftKings",                              // one spelling, whatever the feed says (espn.book_name)
        "open":   {"home_spread", "total"},              // book's opening line
        "first":  LineState,                             // first time we saw it (maybe the day before; below)
        "latest": LineState,                             // last pre-tip value = closing line
        "history": [LineState, ...],                     // every distinct line seen, oldest first; [0] = first
        "flag": "quote_side;open_side",                  // only when a spread was rejected (below)
        "rejected": [{"home_spread", "at", "why"}]       // the rejected spreads, for audit
      },
      "result": {"home_score", "away_score"} | null      // Data, once final; `home`/`away` keep the order first seen even if ESPN swaps them (snapshots.facing)
    }
  }
}
```

`proj.rest` (`quant.model.edge.rest_from`): days of rest since the team's last counted game in
the season game log (0 = played yesterday, a back-to-back; 1 = one day off); `null` before a team's first game of
the season, which the model reads as fully rested (`edge.REST_CAP`). Frozen with the projection.

`Rating` = `{team, conf, record, rank, adjoe, adjde, adjt, barthag}`: our own ratings,
computed by `quant/data/ratings.py` from the season game log (below).
`LineState` = `{home_spread, home_price, away_price, total, over_price, under_price, at}`.
`Rating.conf` is the team's conference (East/West, from `teams.csv`).
`event` is the first `headline` in ESPN's competition `notes`: a playoff series game, a play-in
game or an NBA Cup round; `null` for most regular-season games (read it with `.get`). It is a label,
not a parsed category: the model reads playoffs from `season_type`. Only `season_type` 2, 3 and 5
reach a snapshot (`espn.counted`); preseason (1) and the All-Star game are dropped.

**Rejected spreads.** A spread ESPN attached to the wrong team is never stored: Data blanks
`home_spread`/`home_price`/`away_price` in that `LineState` (the total stays) or blanks
`open.home_spread`, and records it in `rejected` with `why`: `quote_side` (the quote's favourite
is the same book's moneyline underdog), `open_side` (the same for the opener), `quote_mirror`
(no moneyline; the quote mirrors an earlier quote or the opener, and our ratings' projection
backs the other side or can't tell; with nothing to compare, its favourite is the
projection's underdog by 2.5+). An earlier quote, the first observation included, can be
blanked after the fact. `flag` lists the `why`s. Consumers need do nothing: a blanked spread is
`null` like a missing one. (`quant/data/snapshots.py: guard`, issue #24.)

**Pending lines (`data/pending/<YYYY-MM-DD>.json`, store branch).** DraftKings posts most of a
day's lines the day before, long before the day's snapshot exists (it is created by the first
full run of the day, 10:07 ET). So every full run records the next `LINES_AHEAD_DAYS` (2) days'
quotes, and `python -m quant lines [--days N]` (run by the desk, `quant/data/desk.py`: every 15
minutes, every 3 from 3 PM to 2 AM ET, October-June) records today's and the next N
days' quotes, then bets the openers among them (shadow book, and real picks once `LIVE_RULES` is set and unpaused; no ratings, grading, warehouse or site).
A game already in its day's snapshot is updated there (lines, `tipoff`, `status`); any other NBA
game with a line goes to the day's pending file, `{date, season, games: {<id>: {id, tipoff,
neutral, status, event, home, away, lines, result}}}`, the snapshot's game shape without `ratings` or
`proj`, `lines` exactly as above and guarded the same way. When the full run creates the game's
snapshot record it starts from that `lines`, so `first` and `history[0]` are the first quote
ever seen and later quotes append. The run then drops pending games its snapshot now holds
and pending files for past days. Nothing but the pipeline reads `data/pending/`: consumers keep
reading snapshots only. Lines-only runs are idempotent (the same feed changes no file).

**Early quotes (`data/early/<YYYY-MM-DD>.json`, store branch).** DraftKings opens some big games before
a day is `LINES_AHEAD_DAYS` away. Each full run logs the quotes it finds up to `EARLY_DAYS` (7) days out, in the
pending file's shape, and never deletes them. `lines.first.at` is within about an hour of the posting time from 10 AM to 11 PM ET.
Research only: no bet, snapshot or export reads it, and `first` above is still the first quote *inside* the window.

Derived from `history` (`snapshots.pregame_line`, `snapshots.held_line`): the **pregame** line is
the one on the board `PREGAME_MINUTES` (60) before tip, what you'd see making picks an hour or
two out; the **held** line is the one that stood longest before tip. Judge the model by these,
not by last-second moves.

## `data/picks.csv` (store branch): the ledger

Owned by **Betting**. Append-only; once locked, only `result`, scores, `profit`
and `close_line` change. A bet is first graded from the day's snapshot; from the next morning every grade, score and closing line in both ledgers is held against the
game log by team name and corrected if it differs (`ledger.recheck`), so `close_line` ends as the book's close in ESPN's after-game record. Columns, in order:

`pick_id` (`<game id>-<market>`), `date`, `made_at`, `tipoff`, `game_id`, `away`, `home`,
`neutral`, `market` (spread|total), `side` (home|away|over|under), `line`, `price`, `book`,
`model_line` (calibrated fair line, bettor's side), `raw_edge` (points), `prob`, `ev`,
`units`, `result` (pending|W|L|P|void), `away_score`, `home_score`, `profit` (units),
`close_line` (bettor's side), `rule` (the shadow rule that made the pick, `""` for the EV picker
and for rows written before the column existed).

Who makes picks (`picker.make_picks`): nothing while `PICKS_PAUSED`. Otherwise, when
`config.LIVE_RULES` lists shadow rule ids, those rules make every pick (`picker.rule_picks`) and the
EV picker is idle: flat `MAX_UNITS` at the rule's entry line and price (as the shadow book would post
it, `open_only` respected), one pick per game and market (first listed rule wins; rules on opposite
sides skip the game-market), at most `MAX_PLAYS_PER_DAY` a day. For a rule pick `model_line`,
`raw_edge`, `prob` and `ev` are the model's view of that bet, not what selected it. With
`LIVE_RULES` empty the EV picker (`select`) makes picks as before.

Closing-line value: spreads `line − close_line`; overs `close_line − line`; unders `line − close_line`.

## `data/evaluator_log.csv`, `data/evaluator_control.csv` (store branch): the evaluator's memory

The log is append-only, a row when a rule's verdict is new or changes, or a new version judges it: `date, version, id, n, worth, chance, verdict`. The control file has the shadow book's columns and holds what `retired`
rules would have bet. It checks that dropping them was right and must never be shown or counted as picks.

## `data/shadow.csv` (store branch): the shadow book

Owned by **Betting** (`quant/betting/shadow.py`). Paper trades: 1 unit at DraftKings' actual
price on every rule in `shadow.RULES` (R&D's leads), posted every run even while
`PICKS_PAUSED` is set. Append-only like `picks.csv`: once posted, only `result`, scores,
`profit`, `close_line` and `close_price` change. One row per (game, rule). Columns, in order:

`shadow_id` (`<game id>-<rule id>`, plus `-<date>` when a postponed game is bet again on its new day), `rule`, `date`, `posted_at` (UTC), `entry_at` (UTC: when the entry quote was seen), `tipoff`, `game_id`, `away`,
`home`, `neutral`, `market` (spread|total), `side`, `entry` (open|first|pregame|close), `line` (bettor's
side), `price`, `book`, `open_line` (the book's opener, bettor's side), `move` (points the line moved
against `side` from the open to entry; + = against us), `vetoed` (True when `move` ≥
`SHADOW_VETO_MOVE`, the #5 guard; still posted so the guard can be measured), `units` (1.0),
`result` (pending|W|L|P|void), `away_score`, `home_score`, `profit` (units), `close_line`,
`close_price`, `model_edge` (points the calibrated projection sat toward `side` from `line` when the bet was posted; blank before 2026-12-23; recorded for `lab.studies.agreement forward`, read by no rule), `predicted` (the return after the cut we expected when it was posted, 0.031 = +3.1%, for rules that predict the line move; blank for the rest and before 2026-12-29). A bet is higher confidence (`Paper.confident`) when its rule is in `CONFIDENT_RULES`, `predicted` is above `CONFIDENT_CUT` and it isn't late. CLV is computed as for picks (spreads and unders `line − close_line`, overs
`close_line − line`).

No rule fires on a game the snapshot marks `proj.minor_post` (an NCAAB-desk flag; NBA snapshots never set it).

Entry points. `open` posts at the first quote we ever saw (`lines.first`), in the pass that sees it:
usually `quant lines` the evening before (`pipeline.post_openers`), with the ratings already saved in
`ratings.json`, tonight's games counted as rest but not as results. It posts only while that quote
stands: seen in the last `OPEN_POST_MINUTES` (45), number and both prices unmoved. An `open_only` rule also needs it
to be the book's opener (`lines.open`) for its market. `first` posts in the run that creates the day's
snapshot (10:07 ET) at the line then on the board. `pregame` and `close` post within `PREGAME_MINUTES`
of tip at the latest line. Nothing posts after tip. Each rule sees only team context built from games
before game day. A game that leaves the schedule voids its bets after `VOID_AFTER_DAYS`.

**Late rows.** Until 2026-12-22 the 10:07 run wrote `open` and `first` bets at a quote from the night
before, which was usually gone (lab/findings/2026-12-22-honest-opener.md). A row whose `posted_at` is more
than `OPEN_POST_MINUTES` after its `entry_at` is *late*: it stays in the ledger and on the site
(`late: true`, `live_late`), and is left out of `live`, the promotion bar and readiness.

`quant/betting/shadow_replay.json` (main, committed; `python -m lab.studies.shadow_replay --publish`):
`{made, made_by, note, projection, rules: {<rule id>: Replay}}`, where `Replay` = `Stats` plus `seasons`,
`per_week` (bets per week, each season's first to last bet), `per_week_by_month: {<month 1-12>: bets
per week in that calendar month}` (absent in files made before 2026-12-19),
`by_season: {<season>: Stats}` (what the history check reads: `shadow.history`), `holdout: {seasons, ...Stats} | null` (the replay seasons after
the ones the rule was found on), `veto: {move, kept: Stats, vetoed: Stats}`, and, for rules that
use the model, `base: Replay` (the same rule on the efficiency model; the main numbers use
`projection`, fit walk-forward on earlier seasons only). Replay entries: `open` = DraftKings'
open, `first` = a modelled first look half-way from the open to the close, `pregame`/`close` = the close.
`Stats` = `{n, w, l, p, units, roi, win, clv_n, clv_mean, clv_lo, clv_hi, beat, tied, behind, worth, worth_lo, worth_hi}` (`beat`, `tied`, `behind`: bets whose number was better than, the same as or worse than the close; absent from the saved replay file. ROI per unit risked at the
book's prices; intervals are 95%; `worth` = expected profit per unit if the close was fair, `markets.value_at_close`, null in replays of rules that bet the close; `C.WORTH_FAIR` lists the markets where it can be taken at face value).

## Phone alerts (`quant/betting/alerts.py`, `.github/workflows/alerts.yml`)

After a step is saved to `store`, the desk runs `quant alerts --since <step start, UTC>`. If a rule the site calls `candidate` (or `live`) posted an
`open` bet since then, it starts the `alerts` workflow with the input `message`, a JSON string:
`{title, body, url, tag, at, stood}`, and the input `at`. `at` is when the desk first saw the price and `stood` when it last found it unmoved, in the step
that made the bet (UTC): the phone adds "Price seen 40 seconds ago" to the body, and past 10 minutes "still there 20 seconds ago" too, and `quant alerts --speed` reads it back from the runs' titles, split into the wait until the desk sent it (long when the bet came after its price) and the sending itself. The body starts with the worst price still worth taking (`shadow.Rule.slip`), and the strongest rule comes first
(replay `worth`). `url` is a page of the site as a hash (`#matchup?game=…&sport=…` for one bet, `#paper?sport=…` for several). Late bets and
games under way are left out, and two rules on one side of a game are one bet. The message is public, like everything in this repository.

`PHONE_ALERTS` (repository secret, read only by that workflow): one code per phone, separated by spaces or new lines. A code is unpadded base64url of
`{endpoint, p256dh, auth, key}`: the phone's push subscription and the private half (32 raw bytes, base64url) of the key pair the subscription was
made with. `web/js/alerts.js` makes it on the phone; `web/sw.js` shows the message. Never print a code or an endpoint.

## `data/ratings.json` (store branch)

Owned by **Data**. `{date, season, weights, teams: {<team name>: Profile}}` (`weights` = the `RATING_WEIGHTS` they were made with; a change recomputes the day), where a Profile is the
`Rating` fields plus `games` (games rated: box-score games only), `sos`, `net` (adjoe − adjde),
`conf_record` (record against the team's own conference) and the four factors/shooting:
`efg_o efg_d to_o to_d orb_o orb_d ftr_o ftr_d tp_o tp_d twp_o twp_d ft_o ft_d tpr_o tpr_d ast_o ast_d`
(percentages, e.g. 55.5). `orb_d` = opponents' offensive rebound rate (lower is better).

## `data/games/<season>.csv` (store branch): the season game log

Owned by **Data** (`quant/data/gamelog.py`); the input to our ratings. One row per finished
regular-season, play-in or playoff game between two of the 30 teams in `teams.csv`, from ESPN box
scores (`summary?event=<id>`). Seasons are named by the year they
end. Columns, in order:

`date`, `game_id` (ESPN event id), `neutral`, `conf_game` (same conference), `periods` (4 = regulation,
5 = one OT), `season_type` (2 regular, 3 playoffs, 5 play-in), `home`, `away`, `home_conf`, `away_conf`
(East/West), `h_pts`, `a_pts`, then for each side (`h_`, `a_`): `fgm fga tpm tpa ftm fta orb drb to ast`
(all blank on a **score-only** row, below), then the book's numbers as ESPN keeps
them after the game (`pickcenter`, DraftKings): `book`, `open_spread`, `open_home_price`,
`open_away_price`, `close_spread`, `close_home_price`, `close_away_price` (spreads from the home
side), `open_total`, `open_over_price`, `open_under_price`, `close_total`, `close_over_price`,
`close_under_price`. Blank when ESPN has no line: all of 2024 and 2025, and 2026 before
2025-11-21. Before 2026 the book is ESPN's consensus: closes only, no real prices, totals from
2018 (lab/findings/2026-12-20-history.md). Then the box-score
extras for each side (`h_`, `a_`: `stl blk pf tech fbp paint pts_off_to lead`, blank when ESPN
lacks them) and `line_flag`.

**Score-only rows** (NBA): a game whose box ESPN never published (about 13% of 2016-2017) or
whose box fails `gamelog.box_ok` (fewer than `MIN_TO` turnovers or `MIN_AST` assists for a side:
all of 2018) is kept with its score, lines and flags and blank box fields. Ratings skip it; rest,
records and line studies use it. Test with `h_fga` blank (`gamelog.has_box`).

`line_flag` (`quant/data/linecheck.py`): `""` when the logged lines passed every check, else
`;`-joined codes. The numbers are kept as ESPN sent them, except that a non-DraftKings close
flagged `close_side` is stored re-signed onto the team the moneyline (or the other providers)
favour, prices swapped; ESPN's number was `-close_spread`. Filter on the flag.

| Code | Meaning | Drop it from |
|---|---|---|
| `close_side` | closing spread favours the same book's moneyline underdog (or, with no moneyline, the team most other providers make the underdog): ESPN's pre-2026 consensus at neutral sites | anything using the close |
| `close_model` | a non-DraftKings neutral-site closing spread 10+ points from our pre-game ratings projection (both teams rated) | anything using the close |
| `open_side` | opening spread contradicts the opening moneyline | anything using the open |
| `open_flip` | open spread moved 7+ to the close, or mirrors it (sign flipped, 3+ points) | anything using the open |
| `open_total` | opening total 8+ points from the close | anything using the open total |

A season logged before the checks existed reads `line_flag` as missing (`None`; NULL in SQL)
until `python -m quant history --seasons <season>` (or the next run, for the current season)
rewrites the file and checks it, refetching each game's lines from ESPN.

`data/games/<season>.days` lists the dates already collected in full; each run fetches only
the missing ones.
`data/games/<season>.unchecked` (only while non-empty) lists games whose lines ESPN wouldn't serve
for the feed checks: their `line_flag` holds the number checks only. `python -m quant history`
retries them.

## `data/injuries/<season>.csv` (store branch): the injury log

Owned by **Data** (`quant/data/injuries.py`); NBA only (ESPN's college list is empty). Append-only, one row each time a player's
entry on ESPN's injury list changes, checked at every desk step: `seen_at` (UTC, when we saw it), `player_id`, `player`, `team`, `status` (`Out`,
`Day-To-Day`; empty = left the list), `injury`, `returns` (ESPN's expected date), `reported_at` (ESPN's own time). The first rows
are the list as it stood when logging began. Read by the lab only.

## `data/espn_odds/<season>.csv` (store branch): ESPN's pregame win chance

Owned by **Data** (`quant/data/espn_odds.py`); NBA only. Append-only, one row each time a game's number changes, checked at every full run for games
not yet started, up to `LINES_AHEAD_DAYS` ahead: `seen_at` (UTC, when we saw it), `game_id`, `tipoff`, `home`, `away`, `home_win` (percent, for the team in `home`).
ESPN removes it at tip-off. Read by the lab only.

## `data/lab/<name>.json.gz` (store branch): games fetched for studies

Written by the `lab-data` workflow only (run by hand; `python -m lab.fetched`, `lab/fetched.py`), read by the **R&D** lab only. One JSON object by ESPN game id. `crews`: the referees' full names, 2019 on.
`parlay_lines`: `{book: [home open, away open, home close, away close]}`, American moneylines, null where blank, 2016 on.
`players_2026`, `players_2027`: `{team: [[athlete id, name, starter, why he sat, box line], ...]}`, the box line in the order of `STATS` in `lab/studies/absences.py` and empty when he
didn't play, the reason null when he played; one file a season, so a finished season is saved once. A game with no answer from ESPN is left out and asked for again next time.
A study run on its own fetches only the games newer than the copy and keeps those in `lab/out/`.

## `quant/data/priors/<season>.csv` (main)

Owned by **Data**. Preseason starting point for `<season>`: the previous season's final ratings,
computed without that season's own prior (a data-only final) and with `OLD_RATING_WEIGHTS`; `ratings.load_prior` pulls it
`PRIOR_REGRESS` toward average when read (`python -m quant prior --season <season>`; built on the spot while the file is missing). Columns:
`team, conf, adjoe, adjde, adjt`. NBA: 2020 onward (2018's boxes can't build a 2019 prior).

## `quant/research/outliers.json` (main): the published outlier board

Owned by **R&D**. The NCAAB desk's shape (`{updated, break_even, made_by, noise: [...], rows: [...]}`,
documented in its CONTRACTS.md); the NBA desk has no scan yet, so the file is
`{updated: null, noise: [], rows: []}` and the Research tab shows the board as empty.

## Site JSON (`site/data/*.json`, built by `quant/site/export.py`)

| File | Shape | Consumers |
|---|---|---|
| `meta.json` | `{sport, sports, generated, today, picks_paused, params, display_names, looks, preview}`; `sport` = `{id, label, name}` of this desk (`"nba"`), `sports` = `quant/config.py` `SPORTS` (every desk: `{id, label, name, repo, url}`), which the page's sport toggle uses; `params` = `{hca_eff, model_weight, spread_sigma, total_sigma, min_ev, kelly_fraction, max_units, max_plays_per_day, max_raw_edge: {spread, total}}` from `quant/config.py` | every tab (Rubric: the betting rules; Paper trades: sizing on the go-live checklist) |
| `meta.json` details | `today` is the day the page shows: it turns over at `SITE_DAY_STARTS` (4 AM ET, `pipeline.site_today`), not midnight. `display_names` maps internal team keys to ESPN labels for browser rendering only. `looks` maps each team key to `[abbr, color, alt]` from `quant/data/teams.csv` (ESPN's abbreviation and hex colors without `#`, either color may be empty), for the team crests. `preview` lists tomorrow's scheduled NBA games as `{id,date,tipoff,home,away,neutral,first:{home_spread,home_price,away_price,total,over_price,under_price}\|null}` (`first` null until the book posts a spread or total), empty on fetch failure or offline export (`quant export` without `--preview`; the deploy workflow passes it). Excluded from snapshots and grading. | Matchup (game picker, market line) |
| `games_table.json` | list of games as a table, `{cols, rows}` with key names once (`export.as_table`, read by `untable` in `web/js/util.js`; a nested object is a column `[name, cols]`). About 390 bytes a game, so a full NCAAB season is near 2.5 MB. Before the day's first full run, today's games are a `first_look: true` row each (absent otherwise): the pending lines projected with the saved ratings (`export.first_look`), never saved as a snapshot. Each game: snapshot game fields flattened + `date`, `season`, `season_type`, `event` (when present), `hr`/`ar` (ratings incl. record/conf), `first`, `close`, `model: {home_line, total}` (calibrated), `proj_source` (`"edge"` \| `"efficiency"` \| `"unknown"`: which model froze `proj`; the snapshot's `params.projection` when present, else inferred by re-running the efficiency model on the snapshot's ratings and `params.hca_eff`) | Today, Games, Pick history drill-downs, Matchup (frozen projection + its label) |
| `model.json` | NBA: the live projection's inputs, for projecting any two teams in the browser: `{sport: "nba", projection, asof, hca_eff, rest_cap, coef: {margin: [b_eff, b_b2b, b_rest], total: [c_0, c_eff, c_b2b, c_playoffs], old_total: [same four]} \| null, old: {league: {eff, tempo}, teams: {<team>: {adjoe, adjde, adjt}}} \| null, recent_miss, rule: {spread, total, maxSpread, maxGap: {spread, total}}}` (`coef` = `edge.PARAMS` plus `edge.OLD_TOTAL`, the total the paper-rule panel reads; `old` = this morning's ratings with the weights of before 2026-12-23 (`edge.old_ratings`), which `old_total` reads; `recent_miss` = that morning's correction, in points; `rule` = the shadow book's model-rule gaps `shadow.EDGE_GAP`, `MAX_ABS_SPREAD` and `MAX_RAW_EDGE`, for Matchup's paper-rule panel, which falls back to the NCAAB desk's 3 / 4 / 20 without it; `coef` null when `PROJECTION` isn't `"edge"`, and the tab then shows the efficiency model). `web/js/stats.js` `edgeProject()` reads `sport` to pick the formula (the NCAAB desk's model.json carries team factors instead) and must match `edge.project` to 0.01 points (`python -m quant.site.parity`). | Matchup |
| `moves.json` | `{game id: [[minutes since 1970, home spread, total], ...]}` (`export.moves_doc`): every DraftKings number we saved before tip-off, a row where the spread or total changed, prices left out; waiting games included | Matchup, "How the line moved" (fetched when a game is opened, `D.moves()`) |
| `picks.json` | ledger rows + `selection`, `clv` | Today, Performance, Pick history (`rule` labels a rule pick and links to it on the Scoreboard; its `ev` and `raw_edge` show as "model view") |
| `teams.json` | copy of `ratings.json` | Matchup, Teams, Rubric |
| `research.json` | `quant.research.report()` output | Research |
| `shadow.json` (`evaluator`) | `data/evaluator.json`, written by `evaluator.update` in every full run (`evaluator.current` works it out on a page built before the first; null if it fails): `{date, version, keep, drop, verdicts, check, outcomes, tests, slipping, since}`. `verdicts` is keyed by rule id plus `card` and `confident`: `{verdict: keep/watch/drop/early, chance, likely, n, live_n}` (`chance` that the true return after the cut is above zero, `likely` that return). `check.open` and `check.close`: mistakes on made-up rules (`fooled, even, missed, found, needs, ok`). `outcomes`: `{n, worth, lo, hi}` of the bets made after each verdict. `slipping`: reasons not to trust the verdicts, empty when fine | Scoreboard (Are the picks good?), `desk.evaluator_issue` |
| `shadow.json` | `quant.betting.shadow.report()` plus `replay_projection` (export adds the replay file's `projection`, the model behind the main replay numbers of model rules; their `replay.base` is the efficiency model; null when there's no replay file): `{updated, veto_move, promote, promote_short, history_seasons, replay_made, replay_projection, sharp: {min (SHARP_MIN), all, spread, total: `Stats` over every bet once, without late bets and rules that bet the close}, confidence: {cut, rules, since, min, all, spread, total: `Stats` over the higher-confidence bets, past: {made, seasons, all, spread, total: {n, w, l, roi, worth, worth_lo, worth_hi}} \| null (what the definition did in past seasons, `quant/betting/confidence_past.json`; null = nothing shown to work yet)}, rules: [{id, name, market, entry, source, explore, evidence (replay\|walk-forward\|forward-only: forward-only = no replay number that isn't its own fit or selection season), open_only, status (watch\|candidate\|live\|retired: posts nothing new), bar: {clv (closing-line value and its `worth` both clear zero), roi, ready, sharp (sharp\|leaning\|short\|against\|few\|na: `shadow.sharpness`, the rule against the closing line; short or against keeps a watch rule from becoming a candidate on roi), history (held\|failed\|short: SHADOW_HISTORY_SEASONS+ replay seasons and profitable over all of them and over `replay.holdout` when it has bets, or not, or fewer seasons; failed is never ready), clv_n, roi_n (the forward bets this rule needs), units_min (the profit a rule that bets the close needs at its current count; null for the rest)}, live: Stats (late rows left out), live_late: Stats (only them), live_kept: Stats (vetoed picks left out), replay: Replay \| null}], readiness: Readiness, card: {rules: [rule id], per_day} (`CARD_RULES` and `MAX_PLAYS_PER_DAY`; no rules = this desk has no card yet), worth_fair: [market], pick_table: {cols, rows} (the picks below, column names once; `web/js/app.js` turns it back into `picks`), picks: [{date, game_id, matchup, rule, market, card (bool: one of the few bets a bankroll would follow, `shadow.card`), side, entry, line, price, posted_at, entry_at, late, tipoff, open_line, move, vetoed, close_line, close_price, model_edge, predicted, confident, clv, worth, result, profit}], expected: [{date, game_id, rule, market, side, entry, line, price}]}` (`expected`: today's bets still to come, what each pregame or close rule would bet if the current line held (`shadow.expected`); display only, never in the ledger. `picks` newest first; shapes in the shadow book section above). `Readiness` (`shadow.readiness`, the go-live view; absent from the empty fallback) = `{asof, picks_paused, live_rules, season_end, opener: {days, spread: {n, at_open}, total: {n, at_open}} (share of the last 7 slates' first looks still at DraftKings' opener), rules: [{id, market, entry, status, listed (in LIVE_RULES), posted, pending, first_posted, per_week (expected bets this week), rate_from (forward\|replay), n, units, roi, win, clv_n, clv_mean, clv_lo, clv_hi, worth, worth_lo, worth_hi, bar, need: {clv, roi} (bets still short of SHADOW_PROMOTE), eta: {clv, roi, ready} (date the bet counts are reached at that pace; null if not within 400 days), after_season}]}`, one row per candidate or live rule. Export writes `{updated: null, rules: [], pick_table: {cols: [], rows: []}}` when the module is missing or `report()` fails (a run-page warning). | Bets (the card, results) and Scoreboard (`sharp`, `bar.sharp`, `worth`; readiness: the "Road to live picks" panel; rules: status, entry, evidence, open_only, live, live_kept, live_late, replay + holdout + base, bar; picks, `late` ones listed but never totalled), Today (what the paper trader would bet: the card's `picks`, or candidate and live rules' `picks` and `expected` where the desk has no card, highlighted on tickets, game cards and the gap board; watch rules as a quiet note; the last slate's record, first readiness ETA) |
| `outliers.json` | copy of `quant/research/outliers.json` (above); `{updated: null, noise: [], rows: []}` when missing or unreadable | Research (Positive outliers board) |

Live scores are not part of this contract. While games are on, the page reads ESPN's public
scoreboard in the visitor's browser (`web/js/score.js`) for display only; `games_table.json` results
stay the only source for grading and records, and the page works without the feed.

## SQL warehouse (`warehouse/quant.db`, published as `site/data/quant.db`)

Built by **Data** (`quant/data/warehouse.py`) from the store branch on every run; never
committed. Read by R&D, Model, and anyone with R, Python, DuckDB or a SQL client.

| Object | Grain | Notes |
|---|---|---|
| `games` | one row per (date, game_id) | snapshot flattened: `home_/away_` rank, adjoe, adjde, adjt, barthag; `proj_*` (raw; `proj_rest_home`, `proj_rest_away` days of rest, NULL when unknown); `model_home_line`, `model_total` (calibrated); `open_*`, `first_*`, `pregame_*`, `held_*`, `close_*` lines and prices; scores; `line_flag` (snapshot `lines.flag`, NULL when nothing was rejected); `event` (snapshot `event`) |
| `calibration` | one row per date | `spread_scale`, `total_scale`, `n_spread`, `n_total` |
| `team_ratings_daily` | (date, team) | morning ratings of every team that played: a season-long trend |
| `teams` | one row per team | latest full profile (four factors, shooting, SOS, net), `as_of` date |
| `picks` | one row per pick | the ledger plus `selection`, `clv` |
| `v_games` | view on `games` | adds `actual_margin/total`, `spread_edge_home`, `total_edge_over`, `home_vs_close`, `total_vs_close`, `home_vs_pregame`, `total_vs_pregame`, `spread_move`, `total_move`, `spread/total_model_side_won` (1/0, NULL on push or no line), `line_ok` (0 when a spread quote was rejected live or the game log flags the close `close_*`; NULL with no spread) |
| `v_picks` | view on `picks` | adds `won` (1/0) |
| `box_scores` | one row per game, every season | the game log above (`season_type`, `line_flag` and score-only rows included), plus `season` |
| `v_box_scores` | view on `box_scores` | adds `close_ok`, `open_ok` (spread), `open_total_ok`: 1 usable, 0 flagged (for `close_ok` also a `book` that is another site's model, `numberfire` or `teamrankings`), NULL when there's no such line or the season isn't checked yet |
| `v_team_games` | (game, team) | each team's side of every game: `pts`, `opp_pts`, `poss`, `off_eff`, `def_eff`, `efg`, `venue`, `won` (possessions use 0.44 x FTA; box columns NULL on score-only rows) |

Adding a column is a contract change: update this table and `lab/r/quant.R` helpers if they rely on it.

## Python interfaces

| Division | Public interface |
|---|---|
| Data | `espn.fetch_scoreboard`, `espn.fetch_game`, `espn.counted`, `gamelog.update/load/check_lines/has_box/box_ok`, `linecheck.flags`, `ratings.compute/load_prior/make_prior/ratings_from_profiles`, `teams.load`, `snapshots.load/save/update/pregame_line/held_line/record_lines/load_pending/prune_pending`, `warehouse.build/query` |
| Model | `quant.model`: `project`, `annotate(snap, fallback=None)` (`fallback`: last slate's scales, for an evening's first openers), `first_look(pend, profiles)` (a day before its first full run, never saved), `calibrated(rec, cal)`, `cover_prob(raw_edge, market)`; `quant.model.edge.project(home, away, lg, neutral, h_rest, a_rest, playoffs, miss)`, `edge.recent_miss(rows, season, asof)`, `edge.old_total`, `edge.features`, `edge.last_played(rows, day)` / `edge.rest_from(last, team, day)` (the `proj.rest` days) |
| Betting | `markets.spread_options/total_options/is_bet/grade/payout`, `picker.make_picks/rule_picks/settle`, `ledger.load/save/summarize`, `shadow.update/load/card/report/fires/expected/readiness` |
| R&D | `quant.research.load_rows()`, `quant.research.report()` |
| Site | `quant.site.export.write(ledger, today, preview=None)` |

### Rubric weight export

**Rubric → Export weights** downloads `{version: 1, cats: [{weight, factors: {<stats.js stat>: 0-100}}]}`
(missing factors are excluded before normalization; nothing is sent anywhere). The NCAAB desk
scores it with `lab/studies/rubric.py`; the NBA desk has no rubric study yet.
