"""The edge projection (NBA): the efficiency model plus what the schedule does to a game.

`core.project` knows each team's opponent-adjusted offense, defense and pace. In the NBA the
schedule moves results in ways those season averages can't see, so the edge model adds:

1. **Rest.** Days since each team's last game (0 = the second night of a back-to-back), from
   the season game log as of the morning. Tired teams score less and allow more; the margin
   and total terms are fit on results (`python -m lab.studies.model_edge fit`).
2. **Playoffs.** Playoff games run slower and lower-scoring than the regular season.

margin = b_eff * efficiency margin + b_b2b * (away b2b - home b2b) + b_rest * (home rest - away rest, each capped at 3)
total  = c0 + c_eff * efficiency total + c_b2b * (b2b teams) + c_playoff * playoffs

Coefficients were fit on 2019-2023 results only (never on lines); 2024-2027 grade them
(lab/findings/2026-12-20-model-edge.md). Standard library only.
"""
from datetime import date

from quant.data.ratings import League, Rating
from quant.model.core import project as efficiency

REST_CAP = 3
# Fit by `python -m lab.studies.model_edge fit` on 2019-2023, 6,247 games (lab/findings/2026-12-20-model-edge.md):
# a back-to-back is worth ~2.2 points of margin, each extra day of rest ~0.1; playoff totals run ~7 lower.
PARAMS = {
    "margin": (0.8741, 2.1907, 0.1275),             # efficiency margin; away b2b - home b2b; capped rest gap
    "total": (40.7495, 0.8303, -0.2034, -7.2509),   # 1; efficiency total; b2b teams; playoffs
}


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


def project(home: Rating, away: Rating, lg: League, neutral: bool, h_rest: int | None,
            a_rest: int | None, playoffs: bool = False, params: dict | None = None) -> tuple[float, float]:
    """(margin, total) from the edge model."""
    params = params or PARAMS
    p = efficiency(home, away, lg, neutral)
    m, t = features(p.margin, p.total, h_rest, a_rest, playoffs)
    return (sum(b * x for b, x in zip(params["margin"], m)), sum(b * x for b, x in zip(params["total"], t)))
