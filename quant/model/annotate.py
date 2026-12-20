"""Write the model's view into a day's snapshot (the hand-off to the Betting desk)."""
from quant import config as C
from quant.data import gamelog
from quant.data.ratings import League, Rating
from quant.model import edge
from quant.model.core import Projection, calibrate, project, scaled

PLAYOFFS = 3  # ESPN season type


def _season_rows(snap: dict) -> list[dict]:
    """The season game log (finished games), or [] when there is none."""
    if not gamelog.path(snap["season"]).exists():
        return []
    return gamelog.load(snap["season"])


def annotate(snap: dict) -> None:
    """Add `proj` to any game that lacks one (projections are frozen once made).

    `proj.rest` records each team's days of rest that morning (0 = second night of a
    back-to-back, null = no game yet this season), from the season game log."""
    lg = League(**snap["league"])
    todo = [rec for rec in snap["games"].values() if not rec.get("proj")]
    last = edge.last_played(_season_rows(snap), snap["date"]) if todo else {}
    for rec in todo:
        h, a = Rating(**rec["ratings"]["home"]), Rating(**rec["ratings"]["away"])
        hr, ar = edge.rest_from(last, h.team, snap["date"]), edge.rest_from(last, a.team, snap["date"])
        playoffs = rec.get("season_type") == PLAYOFFS
        p = project(h, a, lg, rec["neutral"])
        if C.PROJECTION == "edge":
            margin, total = edge.project(h, a, lg, rec["neutral"], hr, ar, playoffs)
            p = Projection((total + margin) / 2, (total - margin) / 2, p.poss)
        rec["proj"] = {"home_pts": round(p.home_pts, 2), "away_pts": round(p.away_pts, 2),
                       "poss": round(p.poss, 2), "margin": round(p.margin, 2), "total": round(p.total, 2),
                       "rest": {"home": hr, "away": ar}}
    snap["calibration"] = slate_calibration(snap)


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
