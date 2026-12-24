"""Does scaling our numbers to the day's lines help? Pre-registered in lab/IDEAS.md (2026-12-23, #38).

    python -m lab.studies.slate_scale

Live ratings and formula, live's own `calibrate`, slates of CALIBRATE_MIN_GAMES+ usable lines. Explore 2019-2023 at the consensus
close, each season projected by a formula fit on the other four; holdout 2026-2027 at DraftKings' opener with the live formula.
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from math import sqrt

from lab.backtest import close_ok, market_lines, open_ok
from lab.studies.clv_value import boot
from lab.studies.league_level import corrections
from lab.studies.model_edge import solve
from quant import config as C
from quant.data import gamelog, ratings as rt
from quant.data.ratings import Rating
from quant.model import edge
from quant.model.core import calibrate

EXPLORE, HOLDOUT, THROUGH = range(2019, 2024), (2026, 2027), "2026-12-22"


def season_rows(season: int) -> list[dict]:
    """Every rated game with the live features of its own morning (as edge.recent_miss builds them)."""
    rows = [market_lines(r) for r in sorted(gamelog.load(season), key=lambda r: (r["date"], r["game_id"])) if r["date"] <= THROUGH]
    prior, by, last, warm, played, out = rt.load_prior(season), defaultdict(list), {}, None, defaultdict(int), []
    for r in rows:
        by[r["date"]].append(r)
    for day in sorted(by):
        warm = rt.compute(rows, date.fromisoformat(day), prior, warm=warm) or warm
        if warm and len(warm) >= 30:
            T = {t: Rating(**{k: p[k] for k in Rating.__dataclass_fields__}) for t, p in warm.items()}
            lg = rt.league(T)
            for r in by[day]:
                # with no prior (2019), wait until both teams have played 10, as the rating study did
                if r["home"] not in T or r["away"] not in T or not prior and min(played[r["home"]], played[r["away"]]) < 10:
                    continue
                p, league = edge.efficiency(T[r["home"]], T[r["away"]], lg, r["neutral"]), 2 * lg.eff * lg.tempo / 100
                m, t = edge.features(p.margin, p.total, edge.rest_from(last, r["home"], day), edge.rest_from(last, r["away"], day), r["season_type"] == 3)
                t[1] -= league
                out.append({**r, "season": season, "margin": r["h_pts"] - r["a_pts"], "total": r["h_pts"] + r["a_pts"], "m": list(m), "t": list(t), "league": league})
        for r in by[day]:
            for x in (r["home"], r["away"]):
                last[x], played[x] = day, played[x] + 1
    return out


def fit(rows: list[dict]) -> dict:
    return {"margin": solve([r["m"] for r in rows], [r["margin"] for r in rows]), "total": solve([r["t"] for r in rows], [r["total"] - r["league"] for r in rows])}


def project(rows: list[dict], P: dict) -> None:
    dot = lambda b, x: sum(p * q for p, q in zip(b, x))  # noqa: E731
    base = {r["game_id"]: r["league"] + dot(P["total"], r["t"]) for r in rows}
    miss = corrections(rows, base, edge.MISS_HALF_LIFE, edge.MISS_SHRINK)
    for r in rows:
        r["pm"], r["pt"] = dot(P["margin"], r["m"]), base[r["game_id"]] + miss[r["date"]]


def pairs(rows: list[dict], when: str) -> dict[str, list[dict]]:
    """{market: [{date, season, raw, scaled}]}: squared errors on slates big enough for live to scale."""
    by, out = defaultdict(list), {"margin": [], "total": []}
    for r in rows:
        by[r["date"]].append(r)
    for d, rs in by.items():
        S = [r for r in rs if (close_ok(r) if when == "close" else open_ok(r) and r["book"] == "DraftKings")]
        T = [r for r in rs if r[f"{when}_total"] is not None and (when == "close" or r["book"] == "DraftKings" and "open_total" not in (r["line_flag"] or ""))]
        k = calibrate([(r["pm"], -r[f"{when}_spread"]) for r in S], [(r["pt"], r[f"{when}_total"]) for r in T])
        for name, R, p, s in (("margin", S, "pm", k["spread_scale"]), ("total", T, "pt", k["total_scale"])):
            if len(R) >= C.CALIBRATE_MIN_GAMES:
                out[name] += [{"date": d, "season": r["season"], "k": s, "raw": (r[name] - r[p]) ** 2, "scaled": (r[name] - s * r[p]) ** 2} for r in R]
    return out


def main() -> None:
    years = [*EXPLORE, *HOLDOUT]
    with ProcessPoolExecutor(4) as pool:
        S = dict(zip(years, pool.map(season_rows, years)))
    P = fit([r for s in EXPLORE for r in S[s]])
    print("formula refit on 2019-2023 (should be the live one):", {k: [round(x, 4) for x in v] for k, v in P.items()}, "\n  live:", edge.PARAMS)
    for s in EXPLORE:
        project(S[s], fit([r for y in EXPLORE if y != s for r in S[y]]))
    for s in HOLDOUT:
        project(S[s], edge.PARAMS)
    sets = {"explore 2019-2023, consensus close": pairs([r for s in EXPLORE for r in S[s]], "close"),
            "holdout 2026-2027, DraftKings opener": pairs([r for s in HOLDOUT for r in S[s]], "open")}
    kept = {"margin": True, "total": True}
    for name, by in sets.items():
        print(name)
        for m, R in by.items():
            for label, x in [("all", R)] + [(str(s), [r for r in R if r["season"] == s]) for s in sorted({r["season"] for r in R})]:
                d, n = boot(x, lambda r: r["scaled"] - r["raw"], 4000), len(x)
                ks = sorted({r["date"]: r["k"] for r in x}.values())
                print(f"  {m:<7}{label:<5}{n:>5} games, {len(ks):>3} slates, scale {ks[len(ks) // 10]:.3f} to {ks[-1 - len(ks) // 10]:.3f} (middle {ks[len(ks) // 2]:.3f})  typical miss "
                      f"{sqrt(sum(r['raw'] for r in x) / n):.3f} -> {sqrt(sum(r['scaled'] for r in x) / n):.3f}   squared error {d[0]:+.2f} [{d[1]:+.2f}, {d[2]:+.2f}]")
                if label == "all":
                    kept[m] &= d[0] < 0
    print("Keep the scale:", ", ".join(f"{m} {'YES' if v else 'NO'}" for m, v in kept.items()))


if __name__ == "__main__":
    main()
