"""The edge projection (NBA): the efficiency model plus what the schedule does to a game.

`core.project` knows each team's opponent-adjusted offense, defense and pace. In the NBA the
schedule moves results in ways those season averages can't see, so the edge model adds:

1. **Rest.** Days since each team's last game (0 = the second night of a back-to-back), from
   the season game log as of the morning. Tired teams score less and allow more; the margin
   and total terms are fit on results (`python -m lab.studies.model_edge fit`).
2. **Playoffs.** Playoff games run slower and lower-scoring than the regular season.
3. **The league's scoring.** Totals are pulled toward what the league is scoring now, not a fixed
   number, and corrected by how far recent totals missed (`recent_miss`).

margin = b_eff * efficiency margin + b_b2b * (away b2b - home b2b) + b_rest * (home rest - away rest, each capped at 3)
total  = league + c0 + c_eff * (efficiency total - league) + c_b2b * (b2b teams) + c_playoff * playoffs + recent miss
         (league = points in an average game: league efficiency x pace)

Coefficients were fit on 2019-2023 results only (never on lines); 2024-2027 grade them
(lab/findings/2026-12-20-model-edge.md, lab/findings/2026-12-23-league-level.md). Standard library only.
"""
from collections import defaultdict
from datetime import date

from quant import config as C
from quant.data import ratings as rt
from quant.data.ratings import League, Rating, possessions
from quant.model.core import project as efficiency

REST_CAP = 3
SHRINK_GAMES, ADJUST_SWEEPS = 5.0, 8  # 3P% shrinkage toward the league, opponent-adjustment passes
# Fit on 2019-2023 on ratings made with config.RATING_WEIGHTS, by `python -m lab.studies.rating_weights`
# (lab/findings/2026-12-23-rating-weights.md; the total's shape is 2026-12-23-league-level.md). A back-to-back is
# worth ~2.2 points of margin, each extra day of rest ~0.1; playoff totals run ~7 lower.
PARAMS = {
    "margin": (0.9472, 2.2301, 0.1057),            # efficiency margin; away b2b - home b2b; capped rest gap
    "total": (4.1001, 0.832, -0.3323, -7.4926),    # 1; efficiency total - league; b2b teams; playoffs
}
# The recent miss: this season's misses so far, a game's weight halving every MISS_HALF_LIFE days, shrunk
# as if MISS_SHRINK more games had missed by nothing. Both chosen on 2019-2023 (same finding).
MISS_HALF_LIFE, MISS_SHRINK = 10.0, 50.0
# The total before 2026-12-23, pulled toward a fixed ~240 points. Kept as `proj.old_total` for the paper rules
# that were tested on it, so each one's record stays one rule. It and LUCK_TOTAL read `old_ratings`, for the same reason.
OLD_TOTAL = (40.7495, 0.8303, -0.2034, -7.2509)


# The old total with 3-point luck as its own terms, fit on the same games by
# `python -m lab.studies.luck_factors`: about 80% of the points a team's (and its opponents') 3P%
# has added above the league's is taken back out. Shadow rule edge-luck-total-open only
# (lab/findings/2026-12-22-luck-totals.md).
LUCK_TOTAL = (12.3012, 0.9588, -0.1647, -7.0238, -0.7636, -0.8496)  # OLD_TOTAL's four; own 3P luck; opponents' 3P luck


def rest_days(rows: list[dict], team: str, day: str) -> int | None:
    """Days of rest before `day` (0 = played yesterday), from games before `day`; None = none yet."""
    last = max((r["date"] for r in rows if r["date"] < day and team in (r["home"], r["away"])), default=None)
    return None if last is None else (date.fromisoformat(day) - date.fromisoformat(last)).days - 1


def last_played(rows: list[dict], day: str) -> dict[str, str]:
    """Each team's last game date before `day` (one pass over the log)."""
    out = {}
    for r in rows:
        if r["date"] < day:
            for t in (r["home"], r["away"]):
                if r["date"] > out.get(t, ""):
                    out[t] = r["date"]
    return out


def rest_from(last: dict[str, str], team: str, day: str) -> int | None:
    d = last.get(team)
    return None if d is None else (date.fromisoformat(day) - date.fromisoformat(d)).days - 1


def features(margin: float, total: float, h_rest: int | None, a_rest: int | None,
             playoffs: bool) -> tuple[list[float], list[float]]:
    """(margin features, total features). Unknown rest (a team's first game) counts as rested."""
    hr = REST_CAP if h_rest is None else min(h_rest, REST_CAP)
    ar = REST_CAP if a_rest is None else min(a_rest, REST_CAP)
    hb, ab = float(h_rest == 0), float(a_rest == 0)
    return [margin, ab - hb, float(hr - ar)], [1.0, total, hb + ab, float(playoffs)]


def shooting(rows: list[dict], asof: str) -> dict[str, dict] | None:
    """{team: {"g", "o", "d", "tpa_o", "tpa_d"}}: 3P% above the league's, made and allowed (shrunk
    SHRINK_GAMES games, opponent-adjusted), and 3PA per possession, from box-score games before
    `asof`. None until every team has a game."""
    n = {}
    for r in rows:
        if r["date"] >= asof or r.get("h_fga") is None:
            continue
        poss = (possessions(r, "h") + possessions(r, "a")) / 2
        for me, them, s, o in ((r["home"], r["away"], "h", "a"), (r["away"], r["home"], "a", "h")):
            t = n.setdefault(me, {"m": 0.0, "a": 0.0, "dm": 0.0, "da": 0.0, "poss": 0.0, "opps": []})
            t["m"] += r[f"{s}_tpm"]
            t["a"] += r[f"{s}_tpa"]
            t["dm"] += r[f"{o}_tpm"]
            t["da"] += r[f"{o}_tpa"]
            t["poss"] += poss
            t["opps"].append(them)
    if len(n) < 30:
        return None
    lg = sum(t["m"] for t in n.values()) / sum(t["a"] for t in n.values())
    shrunk = lambda made, att, g: (made + SHRINK_GAMES * lg * att / g) / (att + SHRINK_GAMES * att / g) - lg  # noqa: E731
    so = {k: shrunk(t["m"], t["a"], len(t["opps"])) for k, t in n.items()}
    sd = {k: shrunk(t["dm"], t["da"], len(t["opps"])) for k, t in n.items()}
    o, d = dict(so), dict(sd)
    for _ in range(ADJUST_SWEEPS):
        o, d = ({k: so[k] - sum(d[x] for x in t["opps"]) / len(t["opps"]) for k, t in n.items()},
                {k: sd[k] - sum(o[x] for x in t["opps"]) / len(t["opps"]) for k, t in n.items()})
    return {k: {"g": len(t["opps"]), "o": o[k], "d": d[k], "tpa_o": t["a"] / t["poss"], "tpa_d": t["da"] / t["poss"]}
            for k, t in n.items()}


def luck_total(home: Rating, away: Rating, lg: League, neutral: bool, h_rest: int | None, a_rest: int | None,
               playoffs: bool, shoot: dict[str, dict]) -> float:
    """The edge total with both teams' 3-point luck taken out (`shoot` = `shooting`)."""
    p = efficiency(home, away, lg, neutral)
    own = allowed = 0.0
    for t in (shoot[home.team], shoot[away.team]):
        w = 3 * p.poss * t["g"] / (t["g"] + C.PRIOR_GAMES)  # points per point of 3P%, by the season's share of the rating
        own += w * t["o"] * t["tpa_o"]
        allowed += w * t["d"] * t["tpa_d"]
    x = features(p.margin, p.total, h_rest, a_rest, playoffs)[1] + [own, allowed]
    return sum(b * v for b, v in zip(LUCK_TOTAL, x))


def project(home: Rating, away: Rating, lg: League, neutral: bool, h_rest: int | None,
            a_rest: int | None, playoffs: bool = False, miss: float = 0.0) -> tuple[float, float]:
    """(margin, total) from the edge model. `miss`: that morning's `recent_miss`."""
    p, league = efficiency(home, away, lg, neutral), 2 * lg.eff * lg.tempo / 100
    m, t = features(p.margin, p.total, h_rest, a_rest, playoffs)
    t[1] -= league
    return (sum(b * x for b, x in zip(PARAMS["margin"], m)), league + miss + sum(b * x for b, x in zip(PARAMS["total"], t)))


def old_total(home: Rating, away: Rating, lg: League, neutral: bool, h_rest: int | None, a_rest: int | None,
              playoffs: bool = False) -> float:
    p = efficiency(home, away, lg, neutral)
    return sum(b * x for b, x in zip(OLD_TOTAL, features(p.margin, p.total, h_rest, a_rest, playoffs)[1]))


def old_ratings(rows: list[dict], season: int, asof: str) -> dict[str, Rating]:
    """The ratings as the desk made them until 2026-12-23 (`C.OLD_RATING_WEIGHTS`): what the paper rules' totals were tested on."""
    prof = rt.compute(rows, date.fromisoformat(asof), rt.load_prior(season), weights=C.OLD_RATING_WEIGHTS)
    return {t: Rating(**{k: p[k] for k in Rating.__dataclass_fields__}) for t, p in prof.items()}


def recent_miss(rows: list[dict], season: int, asof: str) -> float:
    """How many points this season's totals have been missing by lately: actual minus ours over the games
    before `asof`, each projected again from the ratings of its own morning. 0 when the season starts."""
    by, last, warm = defaultdict(list), {}, None
    for r in rows:
        if r["date"] < asof:
            by[r["date"]].append(r)
    prior, today, missed, weight = rt.load_prior(season), date.fromisoformat(asof), 0.0, MISS_SHRINK
    for day in sorted(by):
        d = date.fromisoformat(day)
        warm = rt.compute(rows, d, prior, warm=warm) or warm
        if warm and len(warm) >= 30:
            # Not `ratings_from_profiles`: its sanity check is for tonight's games, and one odd October day must not stop a run.
            teams = {t: Rating(**{k: p[k] for k in Rating.__dataclass_fields__}) for t, p in warm.items()}
            lg, w = rt.league(teams), 0.5 ** ((today - d).days / MISS_HALF_LIFE)
            for r in by[day]:
                if r["home"] in teams and r["away"] in teams:
                    rest = (rest_from(last, r["home"], day), rest_from(last, r["away"], day))
                    ours = project(teams[r["home"]], teams[r["away"]], lg, r["neutral"], *rest, r["season_type"] == 3)[1]
                    missed, weight = missed + w * (r["h_pts"] + r["a_pts"] - ours), weight + w
        last.update({t: day for r in by[day] for t in (r["home"], r["away"])})
    return missed / weight
