"""Ratings and home-court settings, graded walk-forward on every logged NBA season.

For each setting, every game is projected from that morning's ratings (lab.backtest) with the
plain efficiency model, and the projection is graded against the result: margin and total mean
absolute error, and the share of games where the projected winner won. Explore seasons tune;
holdout seasons are looked at once. The closing line's own error is printed alongside, as the
bar a model has to get near.

    python -m lab.studies.ratings_backtest              # the current config, per season
    python -m lab.studies.ratings_backtest --grid       # recency x prior x home court grid

Baseline and verdict: lab/findings/2026-12-20-ratings-baseline.md.
"""
import argparse
import itertools
import statistics as st

from lab.backtest import table
from quant import config as C

EXPLORE = range(2019, 2024)   # 2019 has no prior: ESPN's 2017-18 box scores are unusable (lab/findings/2026-12-20-history.md)
HOLDOUT = range(2024, 2028)


def grade(rows: list[dict], warmup: int = 0) -> dict:
    g = [r for r in rows if "eff_margin" in r and min(r["h_g"], r["a_g"]) >= warmup]
    if not g:
        return {"n": 0}
    m = st.mean(abs(r["margin"] - r["eff_margin"]) for r in g)
    t = st.mean(abs(r["total"] - r["eff_total"]) for r in g)
    wins = [(r["eff_margin"] > 0) == (r["margin"] > 0) for r in g if r["eff_margin"]]
    bias = st.mean(r["margin"] - r["eff_margin"] for r in g if not r["neutral"])
    lined = [r for r in g if r["close_spread"] is not None]
    line_m = st.mean(abs(r["margin"] + r["close_spread"]) for r in lined) if lined else None
    model_m = st.mean(abs(r["margin"] - r["eff_margin"]) for r in lined) if lined else None
    tl = [r for r in g if r["close_total"] is not None]
    return {"n": len(g), "margin_mae": m, "total_mae": t, "winner": sum(wins) / len(wins),
            "home_bias": bias, "n_lined": len(lined), "line_mae": line_m, "model_mae_lined": model_m,
            "line_total_mae": st.mean(abs(r["total"] - r["close_total"]) for r in tl) if tl else None}


def fmt(s: dict) -> str:
    if not s["n"]:
        return "n=0"
    line = (f" | close MAE {s['line_mae']:.2f} vs model {s['model_mae_lined']:.2f} (n={s['n_lined']})"
            if s["line_mae"] is not None else "")
    return (f"n={s['n']:<5} margin MAE {s['margin_mae']:.3f}  total MAE {s['total_mae']:.3f}  "
            f"winner {s['winner']:.1%}  home bias {s['home_bias']:+.2f}{line}")


def per_season(rows):
    for season in sorted({r["season"] for r in rows}):
        print(f"  {season}: {fmt(grade([r for r in rows if r['season'] == season]))}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", action="store_true")
    a = ap.parse_args(argv)
    seasons = list(EXPLORE) + list(HOLDOUT)
    if not a.grid:
        rows = table(seasons)
        print(f"config: RECENCY {C.RECENCY}, PRIOR_GAMES {C.PRIOR_GAMES}, PRIOR_REGRESS {C.PRIOR_REGRESS}, HCA_EFF {C.HCA_EFF}")
        per_season(rows)
        print("explore ", fmt(grade([r for r in rows if r["season"] in EXPLORE])))
        print("holdout ", fmt(grade([r for r in rows if r["season"] in HOLDOUT])))
        return
    grid = {
        "recency": [(40, 80, 0.6), (30, 90, 0.5), (20, 60, 0.4), (365, 366, 1.0)],
        "prior_games": [5.0, 10.0, 15.0],
        "prior_regress": [0.3, 0.4, 0.5],
        "hca": [0.004, 0.006, 0.008],
    }
    results = []
    for combo in itertools.product(*grid.values()):
        knobs = dict(zip(grid, combo))
        rows = table(list(EXPLORE), **knobs)
        s = grade(rows)
        results.append((s["margin_mae"], s["total_mae"], knobs))
        print(f"{knobs}: {fmt(s)}", flush=True)
    results.sort(key=lambda x: x[0])
    print("\nbest five on explore (margin MAE):")
    for m, t, k in results[:5]:
        print(f"  {m:.3f} / {t:.3f}  {k}")
    best = results[0][2]
    print(f"\nholdout, best explore setting {best}:")
    print("  ", fmt(grade(table(list(HOLDOUT), **best))))
    print("holdout, current config:")
    print("  ", fmt(grade(table(list(HOLDOUT)))))


if __name__ == "__main__":
    main()
