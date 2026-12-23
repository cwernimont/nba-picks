"""Model edge (NBA): does rest and the playoffs improve on the efficiency model, and does either
model carry information the market's line doesn't?

1. Fit `quant.model.edge` features by least squares on explore seasons (2019-2023), on
   results only, never on lines.
2. Grade on the holdout (2024-2027): margin / total MAE, efficiency vs edge.
3. Against the market: for every game with a usable line, regress the result's miss of the
   line on the model's gap from it (the *gap share*: 0 = the line already knows everything the
   model does, 1 = trust the model fully), and bet the model side at gap thresholds at the
   book's prices. Consensus closes 2019-2023; DraftKings opens and closes 2026-2027 (ESPN
   serves no NBA lines for 2024-2025).

    python -m lab.studies.model_edge          # report
    python -m lab.studies.model_edge fit      # print the margin (PARAMS) and old total (OLD_TOTAL) for quant/model/edge.py

Write-up: lab/findings/2026-12-20-model-edge.md.
"""
import math
import statistics as st
import sys

from lab.backtest import close_ok, open_ok, table
from quant.betting.markets import payout
from quant.model import edge

EXPLORE = range(2019, 2024)
HOLDOUT = range(2024, 2028)
DK = range(2026, 2028)


def solve(X: list[list[float]], y: list[float]) -> list[float]:
    """Ordinary least squares by the normal equations (small k), Gauss-Jordan."""
    k = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) for j in range(k)] + [sum(r[i] * v for r, v in zip(X, y))] for i in range(k)]
    for c in range(k):
        p = max(range(c, k), key=lambda i: abs(A[i][c]))
        A[c], A[p] = A[p], A[c]
        piv = A[c][c]
        A[c] = [v / piv for v in A[c]]
        for i in range(k):
            if i != c:
                f = A[i][c]
                A[i] = [a - f * b for a, b in zip(A[i], A[c])]
    return [A[i][k] for i in range(k)]


def feats(r):
    return edge.features(r["eff_margin"], r["eff_total"], r["h_rest"], r["a_rest"], r["season_type"] == 3)


def fit(rows):
    rows = [r for r in rows if "eff_margin" in r]
    m = solve([feats(r)[0] for r in rows], [r["margin"] for r in rows])
    t = solve([feats(r)[1] for r in rows], [r["total"] for r in rows])
    return {"margin": tuple(round(x, 4) for x in m), "total": tuple(round(x, 4) for x in t)}


def predict(r, params):
    m, t = feats(r)
    return sum(b * x for b, x in zip(params["margin"], m)), sum(b * x for b, x in zip(params["total"], t))


def mae(rows, params):
    g = [r for r in rows if "eff_margin" in r]
    e = [predict(r, params) for r in g]
    return {"n": len(g),
            "eff_margin": st.mean(abs(r["margin"] - r["eff_margin"]) for r in g),
            "edge_margin": st.mean(abs(r["margin"] - p[0]) for r, p in zip(g, e)),
            "eff_total": st.mean(abs(r["total"] - r["eff_total"]) for r in g),
            "edge_total": st.mean(abs(r["total"] - p[1]) for r, p in zip(g, e))}


def gap_share(pairs):
    """Slope of (result - line) on (model - line), with a 95% interval."""
    n = len(pairs)
    if n < 30:
        return None
    mx = st.mean(x for x, _ in pairs)
    my = st.mean(y for _, y in pairs)
    sxx = sum((x - mx) ** 2 for x, _ in pairs)
    b = sum((x - mx) * (y - my) for x, y in pairs) / sxx
    res = [y - my - b * (x - mx) for x, y in pairs]
    se = math.sqrt(sum(e * e for e in res) / (n - 2) / sxx)
    return {"n": n, "share": b, "lo": b - 1.96 * se, "hi": b + 1.96 * se}


def market(rows, params, which: str, line: str):
    """Gap share and model-side bets for spreads and totals at `line` (open|close)."""
    out = {}
    for mkt in ("spread", "total"):
        pairs, bets = [], []
        for r in rows:
            if "eff_margin" not in r:
                continue
            pm, pt = predict(r, params) if which == "edge" else (r["eff_margin"], r["eff_total"])
            if mkt == "spread":
                ok = close_ok(r) if line == "close" else open_ok(r)
                L = r[f"{line}_spread"]
                if not ok or L is None:
                    continue
                gap, miss = pm + L, r["margin"] + L
                prices = (r[f"{line}_home_price"], r[f"{line}_away_price"])
            else:
                L = r[f"{line}_total"]
                if L is None or (line == "open" and "open_total" in (r["line_flag"] or "")):
                    continue
                gap, miss = pt - L, r["total"] - L
                prices = (r[f"{line}_over_price"], r[f"{line}_under_price"])
            pairs.append((gap, miss))
            if miss:
                bets.append((abs(gap), (gap > 0) == (miss > 0), prices[0] if gap > 0 else prices[1]))
        tiers = {}
        for cut in ((1, 2, 3, 4) if mkt == "spread" else (2, 3, 4, 6)):
            b = [x for x in bets if x[0] >= cut]
            if not b:
                continue
            w = sum(x[1] for x in b)
            prof = sum(payout(x[2] or -110) if x[1] else -1 for x in b)
            tiers[cut] = {"n": len(b), "win": w / len(b), "roi": prof / len(b)}
        out[mkt] = {"gap_share": gap_share(pairs), "bets": tiers}
    return out


def show_market(label, res):
    for mkt, v in res.items():
        g = v["gap_share"]
        gs = f"gap share {g['share']:+.2f} [{g['lo']:+.2f}, {g['hi']:+.2f}] n={g['n']}" if g else "n<30"
        tiers = "  ".join(f"{c}+: {t['win']:.1%} ({t['n']}) ROI {t['roi']:+.1%}" for c, t in v["bets"].items())
        print(f"  {label:<26} {mkt:<6} {gs}\n  {'':<26}        {tiers}")


def main(argv) -> None:
    rows = table(range(2019, 2028))
    explore = [r for r in rows if r["season"] in EXPLORE]
    params = fit(explore)
    if argv[:1] == ["fit"]:
        print(f'    "margin": {params["margin"]},\n    "total": {params["total"]},')
        return
    print("fit on 2019-2023:", params)
    for label, part in (("explore 2019-2023", explore), ("holdout 2024-2027", [r for r in rows if r["season"] in HOLDOUT])):
        s = mae(part, params)
        print(f"{label}: n={s['n']}  margin MAE eff {s['eff_margin']:.3f} -> edge {s['edge_margin']:.3f};  "
              f"total MAE eff {s['eff_total']:.3f} -> edge {s['edge_total']:.3f}")
    print("\nResults around the line (SD, for SPREAD_SIGMA / TOTAL_SIGMA):")
    for label, part, line in (("consensus close 19-23", explore, "close"), ("DK close 26-27", [r for r in rows if r["season"] in DK], "close"),
                              ("DK open 26-27", [r for r in rows if r["season"] in DK], "open")):
        ok = close_ok if line == "close" else open_ok
        sp = [r["margin"] + r[f"{line}_spread"] for r in part if r[f"{line}_spread"] is not None and ok(r)]
        tt = [r["total"] - r[f"{line}_total"] for r in part if r[f"{line}_total"] is not None
              and not (line == "open" and "open_total" in (r["line_flag"] or ""))]
        if sp and tt:
            print(f"  {label:<22} spread SD {st.pstdev(sp):.2f} (n={len(sp)}, MAE {st.mean(abs(x) for x in sp):.2f})  "
                  f"total SD {st.pstdev(tt):.2f} (n={len(tt)}, MAE {st.mean(abs(x) for x in tt):.2f})")
    print("\nAgainst the market (model side = where the model's number sits vs the line):")
    cons = [r for r in rows if r["season"] in EXPLORE]
    dk = [r for r in rows if r["season"] in DK]
    for which in ("eff", "edge"):
        show_market(f"{which} @ consensus close 19-23", market(cons, params, which, "close"))
        show_market(f"{which} @ DK close 26-27", market(dk, params, which, "close"))
        show_market(f"{which} @ DK open 26-27", market(dk, params, which, "open"))


if __name__ == "__main__":
    main(sys.argv[1:])
