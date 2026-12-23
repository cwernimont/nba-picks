"""Write the model's view into a day's snapshot (the hand-off to the Betting desk)."""
from datetime import date, timedelta

from quant import config as C
from quant.data import gamelog, snapshots as slate
from quant.data.ratings import League, Rating, league, ratings_from_profiles
from quant.model import edge
from quant.model.core import Projection, calibrate, project, scaled

PLAYOFFS = 3  # ESPN season type


def _season_rows(snap: dict) -> list[dict]:
    """The season game log (finished games), or [] when there is none."""
    if not gamelog.path(snap["season"]).exists():
        return []
    return gamelog.load(snap["season"])


def annotate(snap: dict, fallback: dict | None = None) -> None:
    """Add `proj` to any game that lacks one (projections are frozen once made).

    `proj.rest` records each team's days of rest that morning (0 = second night of a
    back-to-back, null = no game yet this season), from the season game log."""
    lg = League(**snap["league"])
    todo = [rec for rec in snap["games"].values() if not rec.get("proj")]
    rows = _season_rows(snap) if todo else []
    last = edge.last_played(rows, snap["date"])
    for team, day in slate.scheduled(date.fromisoformat(snap["date"])).items():
        last[team] = max(day, last.get(team, ""))  # the evening before, tonight's games aren't in the log
    luck = edge.shooting(rows, snap["date"]) if todo and C.PROJECTION == "edge" else None
    miss = edge.recent_miss(rows, snap["season"], snap["date"]) if todo and C.PROJECTION == "edge" else 0.0
    old = edge.old_ratings(rows, snap["season"], snap["date"]) if todo else {}
    old_lg = league(old) if old else lg
    for rec in todo:
        h, a = Rating(**rec["ratings"]["home"]), Rating(**rec["ratings"]["away"])
        hr, ar = edge.rest_from(last, h.team, snap["date"]), edge.rest_from(last, a.team, snap["date"])
        playoffs = rec.get("season_type") == PLAYOFFS
        p = project(h, a, lg, rec["neutral"])
        if C.PROJECTION == "edge":
            margin, total = edge.project(h, a, lg, rec["neutral"], hr, ar, playoffs, miss)
            p = Projection((total + margin) / 2, (total - margin) / 2, p.poss)
        ho, ao = old.get(h.team, h), old.get(a.team, a)
        rec["proj"] = {"home_pts": round(p.home_pts, 2), "away_pts": round(p.away_pts, 2),
                       "poss": round(p.poss, 2), "margin": round(p.margin, 2), "total": round(p.total, 2),
                       "rest": {"home": hr, "away": ar},
                       "recent_miss": round(miss, 2), "old_total": round(edge.old_total(ho, ao, old_lg, rec["neutral"], hr, ar, playoffs), 2),
                       "luck_total": round(edge.luck_total(ho, ao, old_lg, rec["neutral"], hr, ar, playoffs, luck), 2) if luck else None}
    snap["calibration"] = slate_calibration(snap)
    if fallback:  # openers trickle in: until a market has a slate's worth, use the last slate's scale
        for n, keys in (("n_spread", ("spread_scale", "eff_spread_scale")), ("n_total", ("total_scale", "eff_total_scale"))):
            if snap["calibration"][n] < C.CALIBRATE_MIN_GAMES:
                snap["calibration"].update({k: fallback[k] for k in keys if k in fallback})


def first_look(pend: dict, profiles: dict[str, dict]) -> dict:
    """A day its first full run hasn't reached (`snapshots.load_pending`), projected with the ratings we already
    have (`profiles`: ratings.json `teams`). Never saved: the full run projects the day again."""
    snap, d = slate.evening_snapshot(pend, ratings_from_profiles(profiles)), date.fromisoformat(pend["date"])
    last = next((s for s in (slate.load(d - timedelta(days=n)) for n in range(1, 8)) if s and s.get("calibration")), {})
    annotate(snap, fallback=last.get("calibration"))
    return snap


def slate_calibration(snap: dict) -> dict:
    sp, tot = [], []
    for rec in snap["games"].values():
        lt = (rec.get("lines") or {}).get("latest") or {}
        if not rec.get("proj"):
            continue
        if lt.get("home_spread") is not None:
            sp.append((rec["proj"]["margin"], -lt["home_spread"]))
        if lt.get("total") is not None:
            tot.append((rec["proj"]["total"], lt["total"]))
    return calibrate(sp, tot)


def calibrated(rec: dict, cal: dict) -> Projection:
    p = rec["proj"]
    raw = Projection(p["home_pts"], p["away_pts"], p["poss"])
    return scaled(raw, cal["spread_scale"], cal["total_scale"])
