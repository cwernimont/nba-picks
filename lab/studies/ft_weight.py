"""How much of a free throw ends a possession? Walk-forward projection error by weight.

Each weight rebuilds the whole chain (priors, daily ratings, the plain efficiency projection)
through lab.backtest and is graded on the result.

    python -m lab.studies.ft_weight

Write-up: lab/findings/2026-12-22-spots.md, section 2.
"""
import statistics as st

from lab.backtest import table
from lab.studies.ratings_backtest import EXPLORE, HOLDOUT
from quant.data import ratings as rt

WEIGHTS = (0.40, 0.44, 0.475, 0.51)


def errors(w: float) -> dict:
    """{(season, game): (margin error, total error)}. The pool's workers inherit the weight by fork."""
    rt.FTA_POSS = w
    return {(r["season"], r["game_id"]): (abs(r["margin"] - r["eff_margin"]), abs(r["total"] - r["eff_total"]))
            for r in table([*EXPLORE, *HOLDOUT], cache=False) if "eff_margin" in r}


def main() -> None:
    live = rt.FTA_POSS
    err = {w: errors(w) for w in WEIGHTS}
    print(f"error vs {live}, points per game (negative = better), with 95% paired intervals")
    for name, seasons in (("explore 2019-2023", EXPLORE), ("holdout 2024-2027", HOLDOUT)):
        base = {k: v for k, v in err[live].items() if k[0] in seasons}
        print(f"\n{name}: {len(base)} games, margin MAE {st.mean(v[0] for v in base.values()):.3f}, total MAE {st.mean(v[1] for v in base.values()):.3f}")
        for w in WEIGHTS:
            cells = []
            for i in (0, 1):
                d = [err[w][k][i] - v[i] for k, v in base.items() if k in err[w]]
                cells.append(f"{st.mean(d):+.4f} ±{1.96 * st.stdev(d) / len(d) ** .5:.4f}")
            print(f"  {w:<6} margin {cells[0]}   total {cells[1]}")


if __name__ == "__main__":
    main()
