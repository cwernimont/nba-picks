"""Do NBA winning and losing streaks beat the closing spread? Pre-registered in lab/IDEAS.md.

    python -m lab.studies.streaks
"""
import math
from collections import defaultdict

from lab.studies.clv_value import boot, pct
from quant import config as C
from quant.betting import markets
from quant.data import gamelog

EXPLORE, HOLDOUT, RUN = (2016, 2017, 2018, 2019, 2020, 2021), (2022, 2023, 2026, 2027), 4
MODEL_SITES = ("numberfire", "teamrankings")


def bets(seasons) -> list[dict]:
    out = []
    for s in seasons:
        streak, days = defaultdict(int), defaultdict(list)  # +n wins in a row, -n losses
        for r in gamelog.load(s):
            if r["season_type"] == 2:
                days[r["date"]].append(r)
        for d in sorted(days):
            for r in days[d]:
                h, a = streak[r["home"]], streak[r["away"]]
                want = {side for n, side in ((h, "home"), (-h, "away"), (a, "away"), (-a, "home")) if n >= RUN}
                if len(want) != 1 or r["close_spread"] is None or r["book"] in MODEL_SITES or "close_" in (r["line_flag"] or ""):
                    continue
                side = want.pop()
                res = markets.grade("spread", side, r["close_spread"] if side == "home" else -r["close_spread"], r["h_pts"], r["a_pts"])
                mine, other = (h, a) if side == "home" else (a, h)
                out.append({"season": s, "date": d, "res": res, "hot": mine >= RUN, "cold": other <= -RUN,
                            "pay": {"W": markets.payout(r[f"close_{side}_price"] or C.DEFAULT_PRICE), "L": -1.0}.get(res, 0.0)})
            for r in days[d]:
                won = r["h_pts"] > r["a_pts"]
                for t, w in ((r["home"], won), (r["away"], not won)):
                    streak[t] = max(streak[t], 0) + 1 if w else min(streak[t], 0) - 1
    return out


def show(name, b) -> tuple[bool, bool]:
    w, l = (sum(x["res"] == k for x in b) for k in "WL")
    p = w / (w + l)
    pv = .5 * math.erfc((p - .5) / math.sqrt(.25 / (w + l)) / math.sqrt(2))
    print(f"{name}: {p:.1%} of {w + l}, p={pv:.3f}, return {pct(boot(b, lambda r: r['pay']))}")
    return p > .5238 and pv < .05, p > .5238 and w + l >= 200


def parts(b) -> None:
    show("  backing a hot team", [x for x in b if x["hot"]])
    show("  fading a cold team", [x for x in b if x["cold"]])
    for s in sorted({x["season"] for x in b}):
        show(f"  {s}", [x for x in b if x["season"] == s])


def main() -> None:
    b = bets(EXPLORE)
    ok = show("explore", b)[0]
    parts(b)
    if not ok:
        return print("FAILS explore, holdout not opened")
    b = bets(HOLDOUT)
    print("PASSES" if show("holdout", b)[1] else "FAILS")
    parts(b)


if __name__ == "__main__":
    main()
