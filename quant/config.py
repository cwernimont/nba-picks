"""Every tunable number, grouped by the division that owns it.

Change a number in a PR that names the evidence (usually a Research tab study
or a lab/ write-up). Defaults are deliberately conservative: public efficiency
ratings are already priced into lines, so the model is shrunk hard toward the
market and only bets when the remaining edge clears the vig.

This is the NBA desk of The Quant (QUANT.md). The NCAAB desk (cwernimont/ncaab-picks)
has the same layout and the same names for the same things.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIMEZONE = "America/New_York"  # the betting day, and ESPN's scoreboard dates

# === The Quant (umbrella; QUANT.md) ============================================
# This repository's sport, and every sport desk the dashboard's sport switcher links to.
# Keep the list identical in every desk's config (QUANT.md, "Sports").
SPORT = "nba"
SPORTS = [
    {"id": "ncaab", "label": "NCAAB", "name": "College basketball", "repo": "cwernimont/ncaab-picks",
     "url": "https://cwernimont.github.io/ncaab-picks/"},
    {"id": "nba", "label": "NBA", "name": "NBA", "repo": "cwernimont/nba-picks",
     "url": "https://cwernimont.github.io/nba-picks/"},
]

# === Data & Platform (quant/data, quant/pipeline.py) ==========================
TEAMS = ROOT / "quant" / "data" / "teams.csv"  # our team names <-> ESPN ids (the 30 NBA teams)
PRIORS = ROOT / "quant" / "data" / "priors"   # preseason ratings, one CSV per season
# Bot output. On GitHub this directory is a worktree of the `store` branch, so
# main's history stays code-only and `store` is the audit trail.
DATA = ROOT / "data"
LEDGER = DATA / "picks.csv"
RATINGS = DATA / "ratings.json"  # today's team profiles (our ratings + four factors)
GAMES = DATA / "games"            # season game logs: ESPN box scores, the ratings' input
SNAPSHOTS = DATA / "snapshots"
PENDING = DATA / "pending"        # lines seen before a day's snapshot exists (quant lines; docs/CONTRACTS.md)
LINES_AHEAD_DAYS = 2              # record lines for this many days past today (`quant lines`, and each run)
EARLY = DATA / "early"            # quotes seen before a day is LINES_AHEAD_DAYS away (each full run); research only
EARLY_DAYS = 7                    # how far ahead they are looked for
WAREHOUSE = ROOT / "warehouse" / "quant.db"  # SQL warehouse, rebuilt every run (never committed)
PREGAME_MINUTES = 60              # "pregame" line = the one on the board this long before tip
STALE_RATINGS_DAYS = 3            # if today's ratings fail, keep using saved ones this long
FETCH_WORKERS = 4                 # parallel ESPN requests when backfilling box scores
# Refetching a whole season's lines (check_lines, `quant history`): gentler, and gives up instead
# of grinding through a throttled feed. Misses are listed in games/<season>.unchecked and retried
# by the next `quant history` run.
REFETCH_WORKERS = 4
REFETCH_TIMEOUT = 10              # seconds per request (2 tries)
REFETCH_GIVE_UP = 40              # consecutive failures that end a season's refetch
# The game log scans these days. Seasons are named by the year they end; the normal window runs
# from the year before. The 2020 season finished in the Orlando bubble in October 2020 and the
# 2021 season started late (December 2020), so those two have their own windows.
SEASON_FIRST_DAY = (10, 1)        # (month, day), the year before the season's name
SEASON_LAST_DAY = (6, 30)
# The desk (`quant desk`, .github/workflows/pipeline.yml): one long job that keeps the pipeline
# going, because GitHub drops most scheduled runs (the NCAAB desk saw 5 of ~18 pipeline and 8 of
# ~35 lines runs fire 2026-12-19 12:00 to 2026-12-20 16:20 UTC). Times are ET. Kept in step
# with the NCAAB desk.
PARTIAL = 3  # exit code of a step that saved its work though part of it broke (quant/pipeline.py)
DESK_MINUTES = 340                # one desk job's loop; GitHub ends a job at 6 hours
DESK_FULL_HOURS = (10, 23)        # full `quant run` once an hour, 10 AM through the 11 PM hour
SITE_DAY_STARTS = 4               # the page shows last night until 4 AM, then the new day (pipeline.site_today)
DESK_FULL_MINUTE = 7              # ... at :07, as the old cron did
DESK_LINES_EVERY = 15             # minutes between `quant lines` passes
DESK_LINES_EVERY_EVENING = 3      # ... inside DESK_EVENING, when openers post: a phone alert is only as fast as our next look
DESK_EVENING = (15, 26)           # 3 PM to 2 AM ET (hours past 24 are the next morning)
SEASON_WINDOWS = {2020: ("2019-10-01", "2020-10-15"), 2021: ("2020-12-01", "2021-07-25")}
# ESPN's season type for an event: 1 preseason, 2 regular season, 3 playoffs, 5 play-in. Only these
# are collected, rated, projected and bet (preseason and the All-Star game are not).
SEASON_TYPES = {2: "regular", 3: "playoffs", 5: "play-in"}
# A minutes-played normaliser for pace: possessions per 48 minutes, each overtime 5 more.
GAME_MINUTES = 48
OT_MINUTES = 5
REGULATION_PERIODS = 4
# Ratings (quant/data/ratings.py). Tune with evidence from lab/ like any model number.
# The live weights, from lab/findings/2026-12-23-rating-weights.md (python -m lab.studies.rating_weights). edge.PARAMS was fit
# on ratings made with these: change both together.
RATING_WEIGHTS = {
    "recency": 45.0,           # offense and defense: a game's weight halves every 45 days
    "recency_tempo": 10.0,     # pace: every 10 days
    "prior_games": 30.0,       # the preseason prior counts as this many games ...
    "prior_half_life": 10.0,   # ... halving every 10 games the team has played
    "prior_games_tempo": 1.25, # the pace prior, which doesn't fade
    "schedule_power": 0.7,     # opponent adjustment: (league / opponent's rating) to this power
    "margin_cap": 25.0,        # points per 100 possessions beyond the expected margin that count; the rest is a blowout
    "opp_three_luck": 0.5,     # share of opponents' 3-point luck taken out of the points a team allowed
}
# The weights until 2026-12-23. They still build the preseason prior (python -m quant prior) and the ratings behind the
# paper rules' totals (edge.OLD_TOTAL, edge.LUCK_TOTAL), which were tested on them. lab/findings/2026-12-20-ratings-baseline.md
RECENCY = (30, 90, 0.5)        # full weight to 30 days old, sliding to 50% at 90 days and older
RECENCY_TEMPO = (30, 90, 0.5)  # the same curve, for pace only
PRIOR_GAMES = 10.0        # the preseason prior counts as this many games
OLD_RATING_WEIGHTS = {"recency": RECENCY, "recency_tempo": RECENCY_TEMPO, "prior_games": PRIOR_GAMES, "prior_half_life": None,
                      "prior_games_tempo": PRIOR_GAMES, "schedule_power": 1.0, "margin_cap": None, "opp_three_luck": 0.0}
PRIOR_REGRESS = 0.4       # last season's final rating is pulled 40% of the way to average

# === Model (quant/model) =======================================================
# Which projection annotate writes: "edge" (efficiency + back-to-backs, rest and playoffs;
# quant/model/edge.py) or "efficiency" (core.project alone). Edge beat efficiency on margin MAE
# (10.69 vs 10.73 explore 2019-23, 11.23 vs 11.24 holdout 2024-27) and total MAE (14.94 vs 15.16,
# 14.80 vs 14.87). lab/findings/2026-12-20-model-edge.md. Totals follow the league's scoring since 2026-12-23
# (holdout total MAE 14.81 to 14.71; lab/findings/2026-12-23-league-level.md).
PROJECTION = "edge"
HCA_EFF = 0.005  # home court: each side's offense/defense nudged by this (~1.1 pts/game; the NCAAB desk's 0.012 left NBA margins 3.6 pts home-heavy; lab/findings/2026-12-20-ratings-baseline.md)
# Each run fits one scale for margins and one for totals so the model matches the
# market's typical size across the day's slate, leaving game-specific disagreements.
# Clamped, and skipped on thin slates. NBA slates average 6 games and only ~1 day in 5 has
# 10+, so it mostly stays at 1.0; the edge model's own fit already scales margins (0.87x).
# Untested on NBA games: the NCAAB desk's evidence (its 2026-12-18-model-review.md) is a
# hypothesis here (lab/IDEAS.md).
CALIBRATE_MIN_GAMES = 10
CALIBRATE_BOUNDS = {"spread": (0.85, 1.35), "total": (0.92, 1.08)}
# Weight on the model's number vs the market's when forming a probability.
# 0.05 means "the market is right about 95% of any disagreement". NBA gap share (the part of
# an edge-model-vs-close gap that turns out real): spreads +0.04 [-0.05, +0.13] at the
# 2019-23 consensus close, -0.11 [-0.30, +0.07] at the 2026-27 DraftKings close; totals
# -0.09 and +0.02. Nothing to trust at the close. lab/findings/2026-12-20-model-edge.md
MODEL_WEIGHT = 0.05
SPREAD_SIGMA = 14.0  # SD of results around the DraftKings close, 2026-27 (14.2; 13.1 consensus 2019-23)
TOTAL_SIGMA = 18.0   # the same for totals (18.2; 18.4)

# === Betting desk (quant/betting) ==============================================
# Master switch. Paused: the model still projects every game and the dashboard shows
# its numbers, but no picks are locked. Paused from the NBA desk's first day: no edge at the
# close (lab/findings/2026-12-20-model-edge.md), and every desk paper-trades a rule before
# real money follows it (QUANT.md, "The road to real money").
PICKS_PAUSED = True
MIN_EV = 0.03  # expected return per unit risked
# A raw model-vs-market gap bigger than this almost always means missing info
# (injury, mismatched team, stale rating), not value. Skip those games.
# NBA: the edge model's gap to the close is under 6.2 (spreads) and 8.2 (totals) in 90% of
# 2026-27 games; past 7 / 10 the 2019-23 close record is 47-51% (lab/findings/2026-12-20-model-edge.md).
MAX_RAW_EDGE = {"spread": 7.0, "total": 10.0}
MAX_ABS_SPREAD = 20.0  # no spread bets past this (NBA closes past 17 are rare; the cap seldom binds)
MAX_PLAYS_PER_DAY = 8
# The card: the few bets one bankroll would follow (shadow.card), at most MAX_PLAYS_PER_DAY a day. Empty: no NBA rule
# is a candidate, so nothing here is worth following yet (QUANT.md, "The road to real money").
CARD_RULES: list[str] = []
DEFAULT_PRICE = -110  # used when the feed has a line but no price
BANKROLL_UNITS = 100.0
KELLY_FRACTION = 0.25
MIN_UNITS = 0.5
# Flat 1u until the model's probability is calibrated: Kelly on today's MODEL_WEIGHT
# sizes up the worst bets (the NCAAB desk's 2026-12-18-betting-strategy.md, section 6; the
# same holds by construction here, with the same MODEL_WEIGHT).
MAX_UNITS = 1.0
VOID_AFTER_DAYS = 3  # a pending pick whose game never went final gets voided
# Real picks from shadow rules (quant/betting/picker.rule_picks): ids from shadow.RULES whose
# picks go to picks.csv at flat MAX_UNITS, at the rule's entry line. Non-empty = these rules
# replace the EV picker (kept for the lab). Order is priority when two rules take the same game
# and market. Empty until the owner's PR adds ids that clear the go-live checklist
# (QUANT.md, "The road to real money"); PICKS_PAUSED still gates it.
LIVE_RULES: list[str] = []
# Shadow book (quant/betting/shadow.py): 1u paper trades on every R&D lead, posted even while
# PICKS_PAUSED, so each rule builds a forward record before any real money follows it.
SHADOW_LEDGER = DATA / "shadow.csv"                               # append-only, store branch
SHADOW_REPLAY = ROOT / "quant" / "betting" / "shadow_replay.json"  # python -m lab.studies.shadow_replay --publish
# A bet at the opener is written in the pass that sees the quote (`quant lines`, every 10-15
# minutes), and only while the quote is this fresh and has not moved, price included. Until
# 2026-12-22 the 10:07 AM run wrote them at a number posted the night before; half of those openers
# were gone within one to three hours (lab/findings/2026-12-22-honest-opener.md).
OPEN_POST_MINUTES = 45
# Issue #5 guard: flag a pick when the line moved this many points against its side between the
# book's open and our entry. Flagged picks are still posted so the guard is measured, not assumed.
SHADOW_VETO_MOVE = {"spread": 2.0, "total": 3.0}
# Whether shadow rules (and LIVE_RULES picks, which fire through them) see the slate-calibrated
# projection or the raw one. NBA: raw. The replay grades the raw edge model, and calibrating to
# the day's lines shrinks the gaps: edge-total-open at the DraftKings open falls from 54.1% (281)
# raw to 52.6% (232) calibrated, 2026-27 (lab/findings/2026-12-20-shadow-book.md).
SHADOW_CALIBRATED = False
# Promotion bar, forward shadow bets only (QUANT.md; the same bar on every desk): candidate when
# the CLV 99% interval clears 0 on clv_n+ bets, and so does what those moves are worth after the cut
# (lab/findings/2026-12-22-clv-value.md), or ROI > 0 on roi_n+ bets at real prices
# while the closing line doesn't disagree (shadow.sharpness).
SHADOW_PROMOTE = {"clv_n": 60, "roi_n": 200}
# 99%, not 95%: read after every slate, a break-even rule got past the 95% range 9.4% of the time and gets
# past this 3.4%; a true +3% rule passes as often, 94% (NCAAB replay, lab/findings/2026-12-22-bar-race.md).
SHADOW_PROMOTE_Z = 2.576
# History can block a rule, never promote it (lab/findings/2026-12-22-history-gate.md). A rule whose
# replay covers this many seasons must be profitable over all of them and over those after it was found; one with fewer faces
# double the forward bar, which passes 30% of coin flips on ROI instead of 47%, and still 98% of 55% winners.
SHADOW_HISTORY_SEASONS = 3
SHADOW_PROMOTE_SHORT = {"clv_n": 120, "roi_n": 400}
# Rules that bet the close are judged on profit alone, so it must beat break-even by this many
# standard errors: passes 13% of coin flips instead of 49%, and 95% of 55% winners
# (python -m lab.studies.promotion_bar; lab/findings/2026-12-22-spots.md).
SHADOW_CLOSE_SE = 1.0
# Higher confidence: a bet from these rules that we expected to return more than this after the cut when it was made. Its record
# starts at 0-0 on CONFIDENT_SINCE (lab/findings/2026-12-29-confidence.md). It is a record, not the card.
CONFIDENT_RULES, CONFIDENT_CUT, CONFIDENT_SINCE = ["predicted-move-total-open"], .02, "2026-12-29"
CONFIDENT_PAST = ROOT / "quant" / "betting" / "confidence_past.json"  # python -m lab.studies.confidence --publish
# The evaluator (quant/betting/evaluator.py): keep, watch or drop for every rule. Written before it was tested (lab/IDEAS.md, 2026-12-29).
# Change a number here only with a new version and its reason on the line below, never to flatter the bets it then grades.
# version 1, 2026-12-29: first thresholds. Never went live: it dropped good rules that bet the close, on its starting point alone.
# version 2, 2026-12-29: a drop also needs the rule's own bets to average below zero by drop_z standard errors.
# version 3, 2026-12-29: rules that bet in the last hour are judged on results, and results are never read as if they were as steady as lines.
EVALUATOR = {
    "version": 3, "keep": .95, "drop": .05, "drop_z": 2.58,  # chance that the rule's true return after the cut is above zero
    "min": 30, "alone": 60,                   # bets needed at all; bets needed this season without past seasons
    "noise": .113,                             # SD of one bet's return against the close (lab.studies.evaluator fit)
    "prior": {"open": {"mean": -.0455, "spread": .01, "drift": .0148}, "close": {"mean": -.0457, "spread": .01, "drift": .0377}},  # random rules, 2025-26 only
    "no_edge": -.045, "real_edge": .03,       # the made-up rules it must get right, and how often it may be wrong:
    "max_fooled": .05, "max_missed": .05,
}
EVALUATOR_LOG = DATA / "evaluator_log.csv"          # every verdict with its date, store branch
EVALUATOR_CONTROL = DATA / "evaluator_control.csv"  # what dropped rules would have bet: never shown as picks, only checks the verdicts
EVALUATOR_REPORT = DATA / "evaluator.json"
EVALUATOR_PAST = ROOT / "quant" / "betting" / "evaluator_past.json"    # python -m lab.studies.evaluator --publish
EVALUATOR_TESTS = ROOT / "quant" / "betting" / "evaluator_tests.json"  # the same
# Fewer bets with a close than this and nobody can be called sharp or not (shadow.sharpness).
SHARP_MIN = 20
# Spread of results around the closing line before 2026, in points: turns closing-line value into the
# profit it is worth (markets.value_at_close). The closing-line half of the bar
# asks that this clears zero too: a small move is real and still does not pay the cut.
# WORTH_FAIR: the markets whose close is fair enough after a move to take that number at face value
# (lab/findings/2026-12-22-clv-value.md). In the others it is a rough guide.
RESULT_SD = {"spread": 13.1, "total": 18.4}
WORTH_FAIR = ("total",)

# === Site (quant/site, web/) ===================================================
SITE = ROOT / "site"  # build output, deployed to GitHub Pages
WEB = ROOT / "web"    # dashboard source
