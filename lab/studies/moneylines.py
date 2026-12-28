"""NBA opening moneylines that disagree with their own spread. Pre-registered in lab/IDEAS.md (2026-12-23, #39).

The college desk's test B (ncaab-picks lab/studies/moneylines.py) on NBA games, with the prices the parlay studies collected:

    python -m lab.studies.parlay_data fetch    # only for games newer than the kept copy
    python -m lab.studies.moneylines
"""
from statistics import NormalDist

import numpy as np

from lab import lines
from lab.studies import parlay_data
from lab.studies.clv_value import boot, pct
from quant import config as C
from quant.betting import markets

THROUGH, PRICED, CURVE_EDGE = "2026-12-22", 500, 0.02
N = NormalDist()


def fair(price: int, other: int) -> float:
    """The chance a price implies once the cut is out, by the power method (it takes more from the longshot)."""
    a, b, lo, hi = markets.implied(price), markets.implied(other), 0.5, 3.0
    for _ in range(50):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if a ** k + b ** k > 1 else (lo, k)
    return a ** lo


def worth(p: float, price: int) -> float:
    return p * markets.payout(price) - (1 - p)


def side(g: dict, s: str) -> dict:
    """One side's opening moneyline: what it was worth at the close, and what it paid."""
    o, price, won = "away" if s == "home" else "home", g["open"][s], g["won"] == s
    p0, p1 = fair(price, g["open"][o]), fair(g["close"][s], g["close"][o])
    return {"season": g["season"], "date": g["date"], "price": price, "worth": worth(p1, price),
            "real": markets.payout(price) if won else -1.0, "miss": won - p1, "move": p1 - p0}


def center(spread, home_price, away_price) -> float:
    """The home margin a spread and its two prices point to."""
    a, b = (markets.implied(x or C.DEFAULT_PRICE) for x in (home_price, away_price))
    return -spread + C.RESULT_SD["spread"] * N.inv_cdf(a / (a + b))


def curve(G) -> np.ndarray:
    """Win chance (as a z-score) from the margin a spread points to, fit on 2026's closing pairs."""
    m = np.array([[center(g["close_spread"], g["close_home_price"], g["close_away_price"]), N.inv_cdf(fair(g["close"]["home"], g["close"]["away"]))]
                  for g in G if g["season"] == 2026 and g["close_spread"] is not None and lines.close_ok(g)])
    X = np.column_stack([m[:, 0], m[:, 0] * np.abs(m[:, 0])])
    b, *_ = np.linalg.lstsq(X, m[:, 1], rcond=None)
    off = [abs(N.cdf(x) - N.cdf(y)) for x, y in zip(X @ b, m[:, 1])]
    print(f"  curve on {len(m)} closing pairs of 2026: misses the moneyline's chance by {np.mean(off):.2%} on average")
    return b


def report(label: str, rows: list[dict], k: str) -> list[tuple]:
    out = [boot(R, lambda r: r[k], 4000) for R in ([r for r in rows if r["season"] == 2026], [r for r in rows if r["season"] == 2027], rows)]
    n = [sum(r["season"] == s for r in rows) for s in (2026, 2027)] + [len(rows)]
    print(f"  {label:<34}" + "  ".join(f"{c:>5} {pct(t)}" for c, t in zip(n, out)))
    return out


def main() -> None:
    G = [g for g in parlay_data.games("DraftKings") if g["season"] in (2026, 2027) and g["open"] and g["date"] <= THROUGH]
    sides = [side(g, s) for g in G for s in ("home", "away") if abs(g["open"][s]) <= PRICED]
    print(f"{len(G)} games with all four moneylines, {len(sides)} sides priced -{PRICED} to +{PRICED}\n{'':<36}{'2026':<33}{'2027':<33}both")
    up = [r for r in sides if r["move"] > 0]
    print("Yardstick: the side whose moneyline shortened, wins minus the close's chance")
    y = report("all", up, "miss")[2]
    report("favorites", [r for r in up if r["price"] < 0], "miss")
    report("underdogs", [r for r in up if r["price"] > 0], "miss")
    print("Any opening moneyline, worth at the close")
    report("favorites", [r for r in sides if r["price"] < 0], "worth")
    report("underdogs", [r for r in sides if r["price"] > 0], "worth")
    print("The test: opening moneylines their own spread calls 2%+ too long")
    b, picks = curve(G), []
    for g in G:
        if g["open_spread"] is not None and lines.open_ok(g):
            m = center(g["open_spread"], g["open_home_price"], g["open_away_price"])
            home = N.cdf(b[0] * m + b[1] * m * abs(m))
            picks += [side(g, s) for s, p in (("home", home), ("away", 1 - home)) if abs(g["open"][s]) <= PRICED and worth(p, g["open"][s]) >= CURVE_EDGE]
    w = report("worth", picks, "worth")
    report("real", picks, "real")
    report("won minus the close's chance", picks, "miss")
    ok = y[1] <= 0 <= y[2] and w[1][1] > 0 and w[0][0] > 0 and sum(r["season"] == 2027 for r in picks) >= 100
    print("yardstick", "holds" if y[1] <= 0 <= y[2] else "FAILS", "|", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    main()
