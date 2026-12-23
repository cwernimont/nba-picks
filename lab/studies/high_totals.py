"""Do unders win when the NBA total is very high? Pre-registered in lab/IDEAS.md (2026-12-23, #47).

    python -m lab.studies.high_totals
"""
from bisect import bisect_left, insort
from itertools import groupby

from lab.backtest import market_lines
from lab.studies.opening_week import THROUGH, show
from quant import config as C
from quant.betting import markets
from quant.data import gamelog

EXPLORE, HOLDOUT, SEEN = range(2016, 2020), (2020, 2021, 2022, 2023, 2026, 2027), 100


def unders(season: int) -> list[dict]:
    R = sorted((r for r in map(market_lines, gamelog.load(season)) if r["close_total"] is not None and r["date"] <= THROUGH), key=lambda r: r["date"])
    past, out = [], []
    for _, day in groupby(R, key=lambda r: r["date"]):
        day = list(day)
        for r in day if len(past) >= SEEN else []:
            price, res = int(r["close_under_price"] or C.DEFAULT_PRICE), markets.grade("total", "under", r["close_total"], r["h_pts"], r["a_pts"])
            out.append({"season": season, "date": r["date"], "rank": bisect_left(past, r["close_total"]) / len(past), "win": {"W": 1, "L": 0}.get(res),
                        "need": 1 / (1 + markets.payout(price)), "profit": {"W": markets.payout(price), "L": -1.0}.get(res, 0.0), "miss": r["h_pts"] + r["a_pts"] - r["close_total"]})
        for r in day:
            insort(past, r["close_total"])
    return out


def run(name: str, seasons) -> bool:
    print(name)
    R = [r for s in seasons for r in unders(s)]
    win, p, roi = show("top tenth", [r for r in R if r["rank"] >= .9])
    for label, cut in (("top twentieth", .95), ("top fifth", .8)):
        show(label, [r for r in R if r["rank"] >= cut])
    show("the rest", [r for r in R if r["rank"] < .9])
    for s in seasons:
        show(f"  {s}, tenth", [r for r in R if r["season"] == s and r["rank"] >= .9])
    return p < .05 and roi > 0


if __name__ == "__main__":
    ok = run("explore 2016-2019", EXPLORE) and run("holdout 2020-2023 and 2026-2027", HOLDOUT)
    print("PASS" if ok else "FAIL")
