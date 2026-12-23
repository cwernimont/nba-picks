"""Are NBA totals set too high in opening week? Pre-registered in lab/IDEAS.md (2026-12-23, #46).

    python -m lab.studies.opening_week
"""
import math
from datetime import date
from statistics import NormalDist

from lab.backtest import market_lines
from lab.studies.clv_value import boot, pct
from quant import config as C
from quant.betting import markets
from quant.data import gamelog

EXPLORE, HOLDOUT, THROUGH = range(2018, 2024), (2027,), "2026-12-22"


def unders(season: int) -> list[dict]:
    R = [market_lines(r) for r in gamelog.load(season) if r["season_type"] == 2 and r["date"] <= THROUGH]
    first, out = min(date.fromisoformat(r["date"]) for r in R), []
    for r in R:
        day = (date.fromisoformat(r["date"]) - first).days
        if r["close_total"] is not None and day < 28:
            price = int(r["close_under_price"] or C.DEFAULT_PRICE)
            res = markets.grade("total", "under", r["close_total"], r["h_pts"], r["a_pts"])
            out.append({"season": season, "date": r["date"], "week": day // 7 + 1, "win": {"W": 1, "L": 0}.get(res), "need": 1 / (1 + markets.payout(price)),
                        "profit": {"W": markets.payout(price), "L": -1.0}.get(res, 0.0), "miss": r["h_pts"] + r["a_pts"] - r["close_total"]})
    return out


def show(label: str, R: list[dict]) -> tuple[float, float, float]:
    d = [r for r in R if r["win"] is not None]
    if not d:
        return print(f"  {label:<14}    no totals logged") or (0.0, 1.0, 0.0)
    n, w, need = len(d), sum(r["win"] for r in d), sum(r["need"] for r in d)
    p = 1 - NormalDist().cdf((w - need) / math.sqrt(sum(r["need"] * (1 - r["need"]) for r in d)))
    t = boot(R, lambda r: r["profit"], 4000)
    print(f"  {label:<14}{n:>5} unders {w / n:6.1%} (needs {need / n:.1%})  return {pct(t)}  p {p:.3f}   final total minus the line {sum(r['miss'] for r in R) / len(R):+.2f}")
    return w / n, p, t[0]


def main() -> None:
    R = [r for s in EXPLORE for r in unders(s)]
    print("explore 2018-2023")
    win, p, _ = show("week 1", [r for r in R if r["week"] == 1])
    for w in (2, 3, 4):
        show(f"week {w}", [r for r in R if r["week"] == w])
    for s in EXPLORE:
        show(f"  {s}, week 1", [r for r in R if r["season"] == s and r["week"] == 1])
    if win <= .5238 or p >= .05:
        return print("FAIL; the holdout stays closed.")
    print("holdout 2027")
    print("PASS" if show("week 1", [r for r in unders(2027) if r["week"] == 1])[2] > 0 else "FAIL")


if __name__ == "__main__":
    main()
