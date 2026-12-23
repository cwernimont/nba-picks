"""The frozen fit behind the paper rule `predicted-move-total-open`. Registered in lab/IDEAS.md (#48).

    python -m lab.studies.total_move_fit

Makes every 2026-27 game's totals with the live model's own functions from what was known the evening before, fits the
opener's move on them, and checks that the live rule decides the same. Prints no win rate or return, on purpose.
"""
from concurrent.futures import ProcessPoolExecutor
from datetime import date

import numpy as np

from lab import backtest as BT
from lab.studies.honest_opener import eve
from lab.studies.predicted_move import ridge
from quant import config as C
from quant.betting import markets, shadow
from quant.data import gamelog, ratings as rt
from quant.model import edge

PARTS = ("gap", "luck")
FIT_THROUGH = "2026-12-22"


def evening(job) -> dict[str, tuple[float, float, float]]:
    """{game_id: (live total, old total, luck total)} for some days, as `annotate.first_look` makes them the evening before."""
    season, days = job
    log, prior = gamelog.load(season), BT.prior_for(season, {season - 1: gamelog.load(season - 1)})
    if not rt.load_prior(season):
        rt.load_prior = lambda *_: prior  # the edge functions read it by season
    out = {}
    for day in days:
        known = [r for r in log if r["date"] < eve(day)]
        prof = rt.compute(known, date.fromisoformat(eve(day)), rt.load_prior(season))
        luck = edge.shooting(known, day)
        if not prof or len(prof) < 30 or not luck:
            continue
        R = {t: rt.Rating(**{k: p[k] for k in rt.Rating.__dataclass_fields__}) for t, p in prof.items()}
        old, miss = edge.old_ratings(known, season, day), edge.recent_miss(known, season, day)
        lg, old_lg, last = rt.league(R), rt.league(old), edge.last_played(log, day)
        for r in (r for r in log if r["date"] == day):
            h, a = r["home"], r["away"]
            where = (r["neutral"], edge.rest_from(last, h, day), edge.rest_from(last, a, day), r["season_type"] == 3)
            out[r["game_id"]] = tuple(round(x, 2) for x in (
                edge.project(R[h], R[a], lg, *where, miss)[1], edge.old_total(old[h], old[a], old_lg, *where), edge.luck_total(old[h], old[a], old_lg, *where, luck)))
    return out


def main() -> None:
    rows = [r for s in (2026, 2027) for r in gamelog.load(s) if r["open_total"] is not None and "open_total" not in (r["line_flag"] or "") and r["date"] <= FIT_THROUGH]
    jobs = []
    for s in (2026, 2027):
        days = sorted({r["date"] for r in rows if gamelog.season_for(date.fromisoformat(r["date"])) == s})
        jobs += [(s, days[k::8]) for k in range(8)]
    with ProcessPoolExecutor(4) as pool:
        T = {k: v for part in pool.map(evening, jobs) for k, v in part.items()}
    games, X, y = [], [], []
    for r in rows:
        if r["game_id"] not in T:
            continue
        now, old, luck = T[r["game_id"]]
        n, over, under = r["open_total"], r["open_over_price"], r["open_under_price"]
        parts, late = (now - n, luck - old), float(int(r["date"][5:7]) <= 6)
        x = np.array([*parts, *(late * p for p in parts), markets.implied(over) - markets.implied(under) if over and under else 0.0, n])
        games.append((r, x, T[r["game_id"]]))
        if r["close_total"] is not None:
            X.append(x)
            y.append(r["close_total"] - n)
    f, b = ridge(np.array(X), np.array(y))
    b = [round(float(v), 5) for v in b]
    fit = {"const": round(f(np.zeros(len(b))), 5), "lean": b[4], "line": b[5], **{k: (b[i], b[i + 2]) for i, k in enumerate(PARTS)}}
    print(f"{len(y)} openers, {rows[0]['date']} to {max(r['date'] for r in rows)}\nMOVE_TOTAL = {fit}")
    if shadow.MOVE_TOTAL != fit:
        return print("the live rule holds a different fit")
    rule, same, bets, shadow.COUNTS_FROM = next(r for r in shadow.RULES if r.id == "predicted-move-total-open"), 0, 0, ""
    for r, x, (now, old, luck) in games:
        n, move, want = r["open_total"], fit["const"] + float(x @ b), None
        price = {"over": r["open_over_price"] or C.DEFAULT_PRICE, "under": r["open_under_price"] or C.DEFAULT_PRICE}
        w = {s: markets.value_at_close("total", s, n, p, n + move, C.DEFAULT_PRICE) for s, p in price.items()}
        if abs(now - n) <= C.MAX_RAW_EDGE["total"] and max(w.values()) > 0:
            want = max(w, key=w.get)
        line = {"total": n, "over_price": r["open_over_price"], "under_price": r["open_under_price"]}
        got = shadow.fire(rule, shadow.view(day=r["date"], game_id=r["game_id"], home=r["home"], away=r["away"], neutral=r["neutral"], entry=line, opened=line,
                                            m=None, t=old, h={}, a={}, h_conf="", a_conf="", season_type=r["season_type"], t_luck=luck, t_now=now))
        same, bets = same + (got == want), bets + (got is not None)
    print(f"the live rule decides the same on {same} of {len(games)} openers and bets {bets}")


if __name__ == "__main__":
    main()
