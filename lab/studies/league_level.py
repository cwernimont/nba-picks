"""Do our NBA totals follow the league's scoring? Pre-registered in lab/IDEAS.md (2026-12-23, #22).

The live total pulls every game toward a fixed number (40.7 / (1 - 0.83), about 240 points) whatever
the league is scoring. Two fixes, both blind to betting lines:
  recent   add this season's average miss so far, weighted by age and shrunk toward zero
  center   pull toward the league's own rated scoring (efficiency x pace) instead of a fixed number

    python -m lab.studies.league_level            # choose a version on 2019-2023 (later seasons stay closed)
    python -m lab.studies.league_level holdout    # test 1: the chosen one against the live total, 2024-2027
    python -m lab.studies.league_level bets       # test 2: at DraftKings' openers, evening-before information
"""
import sys
from collections import defaultdict
from datetime import date

from lab.backtest import table
from lab.studies.clv_value import boot, pct
from lab.studies.honest_opener import eve, evening_proj
from lab.studies.model_edge import feats, solve
from quant import config as C
from quant.betting import markets, shadow

EXPLORE, HOLDOUT, DK = range(2019, 2024), range(2024, 2028), (2026, 2027)
GRID = [(h, k) for h in (10, 20, 40, 80) for k in (25, 50, 100, 200)]
GAP = 5


def level(r) -> float:
    """The league's rated scoring that morning: points in an average game."""
    return 2 * r["lg_eff"] * r["lg_tempo"] / 100


def fit(rows, center: bool) -> list[float]:
    X = [feats(r)[1] for r in rows]
    if center:
        return solve([[1.0, x[1] - level(r), *x[2:]] for r, x in zip(rows, X)], [r["total"] - level(r) for r in rows])
    return solve(X, [r["total"] for r in rows])


def total(r, b, center: bool, eff=None, lv=None) -> float:
    """Our total before any recent-miss correction. `eff`, `lv`: evening-before inputs."""
    x = feats(r)[1]
    x[1] = r["eff_total"] if eff is None else eff
    if center:
        lv = level(r) if lv is None else lv
        return lv + sum(c * v for c, v in zip(b, [1.0, x[1] - lv, *x[2:]]))
    return sum(c * v for c, v in zip(b, x))


def corrections(rows, base: dict, half: float, k: float, asof=lambda d: d) -> dict[str, float]:
    """{date: correction} for one season: the shrunk, age-weighted miss of the games before asof(date)."""
    by = defaultdict(lambda: [0.0, 0])
    for r in rows:
        by[r["date"]][0] += r["total"] - base[r["game_id"]]
        by[r["date"]][1] += 1
    days = {d: date.fromisoformat(d).toordinal() for d in by}
    out = {}
    for d in by:
        now = asof(d)
        t, s, n = date.fromisoformat(now).toordinal(), 0.0, 0.0
        for e, (miss, games) in by.items():
            if e < now:
                w = 0.5 ** ((t - days[e]) / half)
                s, n = s + w * miss, n + w * games
        out[d] = s / (n + k)
    return out


def predict(rows, b, center, recent=None) -> dict[str, float]:
    """{game_id: total} for one season's rows."""
    base = {r["game_id"]: total(r, b, center) for r in rows}
    if not recent:
        return base
    c = corrections(rows, base, *recent)
    return {r["game_id"]: base[r["game_id"]] + c[r["date"]] for r in rows}


def name(center, recent) -> str:
    return " + ".join(([] if not center else ["league center"]) + ([] if not recent else ["recent misses, half-life %dd, shrink %d" % recent])) or "live total"


def sq(rows, p) -> list[float]:
    return [(r["total"] - p[r["game_id"]]) ** 2 for r in rows]


def seasons(years) -> dict[int, list[dict]]:
    out = defaultdict(list)
    for r in table(range(2019, 2028)):
        if "eff_total" in r and r["season"] in years:
            out[r["season"]].append(r)
    return out


def choose(verbose=True):
    S = seasons(EXPLORE)
    coef = {(s, c): fit([r for y in S if y != s for r in S[y]], c) for s in S for c in (False, True)}
    res = []
    for center in (False, True):
        for recent in [None, *GRID]:
            e = {s: sq(S[s], predict(S[s], coef[s, center], center, recent)) for s in S}
            n = sum(map(len, e.values()))
            res.append((sum(map(sum, e.values())) / n, center, recent, {s: sum(v) / len(v) for s, v in e.items()}))
    live = next(r for r in res if not r[1] and not r[2])
    res.sort(key=lambda r: r[0])
    if verbose:
        print(f"Squared error on 2019-2023, each season graded by the other four ({sum(map(len, S.values()))} games). Change against the live total:")
        shown = res[:6] + [r for r in res[6:] if not r[2]]
        for mse, c, k, by in shown:
            print(f"  {name(c, k):<58}{mse:8.2f} {mse - live[0]:+6.2f}   " + " ".join(f"{s} {v - live[3][s]:+5.2f}" for s, v in by.items()))
        for c in (False, True):
            print("  fit on all five,", name(c, None) + ":", [round(x, 4) for x in fit([r for y in S for r in S[y]], c)])
    return res[0][1], res[0][2]


def holdout() -> None:
    center, recent = choose(False)
    print("Chosen on 2019-2023:", name(center, recent))
    if not center and not recent:
        return print("The live total won. Dead; 2024-2027 not opened.")
    ex = [r for v in seasons(EXPLORE).values() for r in v]
    b0, b1 = fit(ex, False), fit(ex, center)
    S, rows = seasons(HOLDOUT), []
    for s, R in S.items():
        p0, p1 = predict(R, b0, False), predict(R, b1, center, recent)
        rows += [{"season": s, "date": r["date"], "a": r["total"] - p0[r["game_id"]], "b": r["total"] - p1[r["game_id"]], "line": r.get("close_total"), "t": r["total"], "p0": p0[r["game_id"]], "p1": p1[r["game_id"]]} for r in R]
    print(f"{'':<22}{'games':>6}  {'live bias':>10}{'new bias':>10}{'live MSE':>10}{'new MSE':>9}   change in squared error [95%]")
    show = [(str(s), [r for r in rows if r["season"] == s]) for s in S] + [("all", rows), ("without 2027", [r for r in rows if r["season"] != 2027])]
    m = lambda R, f: sum(map(f, R)) / len(R)  # noqa: E731
    for label, R in show:
        d = boot(R, lambda r: r["b"] ** 2 - r["a"] ** 2)
        print(f"  {label:<20}{len(R):>6}  {m(R, lambda r: r['a']):>+10.2f}{m(R, lambda r: r['b']):>+10.2f}{m(R, lambda r: r['a'] ** 2):>10.1f}{m(R, lambda r: r['b'] ** 2):>9.1f}   {d[0]:+.2f} [{d[1]:+.2f}, {d[2]:+.2f}]")
    print("Our total minus the closing line, 2026-27:", *(f"{s}: live {m(R, lambda r: r['p0'] - r['line']):+.2f}, new {m(R, lambda r: r['p1'] - r['line']):+.2f};" for s in DK for R in [[r for r in rows if r["season"] == s and r["line"]]]))


def bets() -> None:
    from lab.studies.shadow_replay import _state
    center, recent = choose(False)
    S, out = seasons(range(2019, 2028)), defaultdict(list)
    for s in DK:
        R, late, past = S[s], evening_proj(s), [r for y in S if y < s for r in S[y]]
        lv = {r["date"]: level(r) for r in R}
        for label, c, k in (("live total", False, None), (name(center, recent), center, recent)):
            b = fit(past, c)
            fix = corrections(R, predict(R, b, c), *k, asof=eve) if k else defaultdict(float)
            for r in R:
                line, close = _state(r, "open"), _state(r, "close")
                if line["total"] is None or close["total"] is None or r["game_id"] not in late:
                    continue
                # With no game the evening before, that evening knew what this morning knows.
                t = total(r, b, c, late[r["game_id"]][1], lv.get(eve(r["date"]), level(r))) + fix[r["date"]]
                gap = t - line["total"]
                if not GAP <= abs(gap) <= C.MAX_RAW_EDGE["total"]:
                    continue
                side = "over" if gap > 0 else "under"
                price = shadow.side_price(line, side) or C.DEFAULT_PRICE
                g = markets.grade("total", side, line["total"], (r["total"] + r["margin"]) / 2, (r["total"] - r["margin"]) / 2)
                out[label].append({"season": s, "date": r["date"], "side": side, "res": g, "real": {"W": markets.payout(price), "L": -1.0}.get(g, 0.0),
                                   "clv": (close["total"] - line["total"]) * (1 if side == "over" else -1),
                                   "exp": markets.value_at_close("total", side, line["total"], price, close["total"], shadow.side_price(close, side))})
    print(f"DraftKings openers, evening-before information, gap {GAP}+")
    for label, B in out.items():
        print(" ", label)
        for part, X in (("2026", [b for b in B if b["season"] == 2026]), ("2027", [b for b in B if b["season"] == 2027]), ("both", B), ("  overs", [b for b in B if b["side"] == "over"]), ("  unders", [b for b in B if b["side"] == "under"])):
            if X:
                w, l = (sum(b["res"] == k for b in X) for k in "WL")
                print(f"    {part:<9} {w}-{l:<5} move {sum(b['clv'] for b in X) / len(X):+.2f}  expected {pct(boot(X, lambda b: b['exp']))}  real {pct(boot(X, lambda b: b['real']))}")


if __name__ == "__main__":
    {"holdout": holdout, "bets": bets}.get((sys.argv[1:] or [""])[0], choose)()
