"""Is a team tired the game after an overtime? (pre-registered in lab/IDEAS.md, #111)

The holdout is counted but not read unless the bet passes explore.

    python -m lab.studies.overtime

Write-up: lab/findings/2026-12-30-overtime.md. Standard library only.
"""
import random

from lab.studies.spots import BREAK_EVEN, against, games, grade, p_value, record, when

HOLDOUT = {2022, 2023, 2026, 2027}
tired = against(lambda t, o: t["ot"] and t["since"] <= 2)
RULES = [("o-tired", "spread", tired), ("o-under", "total", when(tired, "under"))]


def passes(xs: list[int]) -> bool:
    return bool(xs) and sum(xs) / len(xs) > BREAK_EVEN and p_value(xs) < 0.05


def main() -> None:
    G = [g for g in games() if g["type"] == 2]
    for name, market, pick in RULES:
        bets = [(g["season"], x) for g in G if (market == "spread" or g["season"] >= 2018) and (s := pick(g)) and (x := grade(g, market, s)) is not None]
        e, h = [x for s, x in bets if s not in HOLDOUT], [x for s, x in bets if s in HOLDOUT]
        print(f"{name:<9}explore {record(e)}  p {p_value(e):.3f}   " + (f"PASSES; holdout {record(h)}" if passes(e) else f"fails; holdout ({len(h)} bets) not opened"))
        rng, pool = random.Random(1230), [g for g in G if g["season"] not in HOLDOUT and (market == "spread" or g["season"] >= 2018)]
        sides, rate = ("home", "away") if market == "spread" else ("over", "under"), len(e) / len(pool)
        print(f"{'':<9}random rules passing explore: {sum(passes([x for g in pool if rng.random() < rate and (x := grade(g, market, rng.choice(sides))) is not None]) for _ in range(200))} of 200")


if __name__ == "__main__":
    main()
