"""Does taking shooting luck and the four factors out of NBA ratings beat the edge model?

Why: at the NCAAB desk DraftKings' opener already holds an efficiency number like ours; what it
misses is the edge model's correction for 3-point luck and the four factors
(its lab/findings/2026-12-19-line-movement.md). Evidence never crosses sports (QUANT.md), so this
is a hypothesis here. The NBA edge model has no such terms (quant/model/edge.py).

Terms, all from games before the date, opponent-adjusted and shrunk like the NCAAB desk's:
  luck      points of a side's AdjO / AdjD that come from its 3P% (own, and allowed) differing
            from the league's; the fit decides how much to take out
  factors   eFG%, turnover, offensive-rebound and FT-rate gaps between the sides
  altitude  home games in Denver and Utah
  totals    luck, 3PA and FT rates, FT%, tempo gap

Protocol, fixed before the first run:
  1. choose a spec by leave-one-season-out MAE on 2019-2023 results (never lines)
  2. check it on 2024-2025 results: seasons with no lines at all
  3. only then bet DraftKings' 2026-27 openers with evening-before information
     (lab/studies/honest_opener.py), at the rules' existing gaps (3 spreads, 5 totals), fit walk-forward

    python -m lab.studies.luck_factors          # steps 1 and 2
    python -m lab.studies.luck_factors bets     # step 3
"""
import pickle
import statistics as st
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from lab import backtest as BT
from lab.studies.honest_opener import eve, evening_proj
from quant import config as C
from quant.data import gamelog

OUT = Path(__file__).resolve().parents[1] / "out"
EXPLORE, CHECK, DK = range(2019, 2024), (2024, 2025), (2026, 2027)
FACTORS = ("efg", "tov", "orb", "ftr", "tpar", "tp", "ft")
BOX = ("pts", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "orb", "drb", "to")
SHRINK, SWEEPS = 5.0, 8
HIGH = {"Denver Nuggets", "Utah Jazz"}


def _poss(r, s):
    return r[f"{s}_fga"] - r[f"{s}_orb"] + r[f"{s}_to"] + 0.44 * r[f"{s}_fta"]


def _rate(me, th, poss, f):
    return {"efg": (me[1] + .5 * me[3], me[2]), "tov": (me[9], poss), "orb": (me[7], me[7] + th[8]),
            "ftr": (me[6], me[2]), "tpar": (me[4], me[2]), "tp": (me[3], me[4]), "ft": (me[5], me[6])}[f]


def factors(season: int) -> dict:
    """{date: {team: {"g", "o_<f>", "d_<f>", "tpa_o", "tpa_d"}, "lg": {f: rate}}} before each date
    a game or the evening before one is played."""
    rows = [r for r in gamelog.load(season) if gamelog.has_box(r)]
    allrows = gamelog.load(season)
    teams = sorted({r["home"] for r in allrows})
    ix = {t: i for i, t in enumerate(teams)}
    n = len(teams)
    me, th, poss, g, A = np.zeros((10, n)), np.zeros((10, n)), np.zeros(n), np.zeros(n), np.zeros((n, n))
    dates = sorted({d for r in allrows for d in (r["date"], eve(r["date"]))})
    rows.sort(key=lambda r: r["date"])
    out, i = {}, 0
    for d in dates:
        while i < len(rows) and rows[i]["date"] < d:
            r = rows[i]
            i += 1
            h, a = ix[r["home"]], ix[r["away"]]
            hb, ab = (np.array([r[f"{s}_{b}"] or 0 for b in BOX], float) for s in "ha")
            p = (_poss(r, "h") + _poss(r, "a")) / 2
            for x, y, bx, by in ((h, a, hb, ab), (a, h, ab, hb)):
                me[:, x] += bx
                th[:, x] += by
                poss[x] += p
                g[x] += 1
                A[x, y] += 1
        if g.min() < 1:
            continue
        lg, O, D = {}, {}, {}
        for f in FACTORS:
            (no, do), (nd, dd) = _rate(me, th, poss, f), _rate(th, me, poss, f)
            lg[f] = L = no.sum() / do.sum()
            so = (no + SHRINK * L * do / g) / (do + SHRINK * do / g)
            sd = (nd + SHRINK * L * dd / g) / (dd + SHRINK * dd / g)
            o, q = so.copy(), sd.copy()
            for _ in range(SWEEPS):
                o, q = so - (A @ q / g - L), sd - (A @ o / g - L)
            O[f], D[f] = o, q
        out[d] = {"lg": lg, **{t: {"g": g[k], "tpa_o": me[4, k] / poss[k], "tpa_d": th[4, k] / poss[k],
                                   **{f"o_{f}": O[f][k] for f in FACTORS}, **{f"d_{f}": D[f][k] for f in FACTORS}}
                               for t, k in ix.items()}}
    return out


def terms(r: dict, F: dict | None, eff: tuple[float, float]) -> dict | None:
    """Every candidate feature of one game."""
    if not F:
        return None
    h, a, L = F[r["home"]], F[r["away"]], F["lg"]
    pace = r["eff_poss"] / 100
    w = lambda x: x["g"] / (x["g"] + C.PRIOR_GAMES)  # noqa: E731
    lo = lambda x: 300 * w(x) * (x["o_tp"] - L["tp"]) * x["tpa_o"] * pace  # noqa: E731  points of offense from 3P luck
    ld = lambda x: 300 * w(x) * (x["d_tp"] - L["tp"]) * x["tpa_d"] * pace  # noqa: E731  points allowed from it
    ex = lambda o, d, f: 100 * (o[f"o_{f}"] + d[f"d_{f}"] - L[f])  # noqa: E731
    b2b = lambda s: float(r[f"{s}_rest"] == 0)  # noqa: E731
    cap = lambda s: 3 if r[f"{s}_rest"] is None else min(r[f"{s}_rest"], 3)  # noqa: E731
    both = lambda f: ex(h, a, f) + ex(a, h, f)  # noqa: E731
    return {"one": 1.0, "m": eff[0], "t": eff[1], "b2b": b2b("a") - b2b("h"), "rest": float(cap("h") - cap("a")),
            "nb2b": b2b("h") + b2b("a"), "po": float(r["season_type"] == 3),
            "luck_o": lo(h) - lo(a), "luck_d": ld(a) - ld(h), "tluck_o": lo(h) + lo(a), "tluck_d": ld(h) + ld(a),
            **{f"g_{f}": ex(h, a, f) - ex(a, h, f) for f in ("efg", "tov", "orb", "ftr")},
            "alt": float(r["home"] in HIGH and not r["neutral"]),
            "tpar": both("tpar"), "ftr": both("ftr"), "ft": 100 * (h["o_ft"] + a["o_ft"] - 2 * L["ft"]),
            "tgap": abs(r["h_adjt"] - r["a_adjt"]), "early": float(min(h["g"], a["g"]) < 15)}


M0, T0 = ["m", "b2b", "rest"], ["one", "t", "nb2b", "po"]
MARGIN = {"edge (live)": M0, "+luck": M0 + ["luck_o", "luck_d"],
          "+factors": M0 + ["g_efg", "g_tov", "g_orb", "g_ftr"],
          "+luck+factors": M0 + ["luck_o", "luck_d", "g_efg", "g_tov", "g_orb", "g_ftr"],
          "+luck+altitude": M0 + ["luck_o", "luck_d", "alt"]}
TOTAL = {"edge (live)": T0, "+luck": T0 + ["tluck_o", "tluck_d"],
         "+luck+shape": T0 + ["tluck_o", "tluck_d", "tpar", "ftr", "ft", "tgap", "early"]}


def data() -> list[dict]:
    """backtest rows with morning terms ("x") and, for the DraftKings seasons, evening terms ("e")."""
    rows = [r for r in BT.table(range(2019, 2028)) if "eff_margin" in r]
    f = OUT / "luck_factors.pkl"
    if f.exists() and all(f.stat().st_mtime > gamelog.path(s).stat().st_mtime for s in range(2019, 2028)):
        F, late = pickle.loads(f.read_bytes())
    else:
        with ProcessPoolExecutor(4) as pool:
            F = dict(zip(range(2019, 2028), pool.map(factors, range(2019, 2028))))
            late = {k: v for part in pool.map(evening_proj, DK) for k, v in part.items()}
        f.write_bytes(pickle.dumps((F, late)))
    out = []
    for r in rows:
        S = F[r["season"]]
        x = terms(r, S.get(r["date"]), (r["eff_margin"], r["eff_total"]))
        if x is None:
            continue
        e = terms(r, S.get(eve(r["date"])), late[r["game_id"]]) if r["game_id"] in late else None
        out.append({**r, "x": x, "e": e})
    return out


def ols(rows, keys, y, ridge=10.0):
    X, Y = np.array([[r["x"][k] for k in keys] for r in rows]), np.array([r[y] for r in rows], float)
    return np.linalg.solve(X.T @ X + ridge * np.eye(len(keys)), X.T @ Y)


def pred(rows, keys, b, which="x"):
    return np.array([[r[which][k] for k in keys] for r in rows]) @ b


def mae(rows, keys, b, y):
    return np.abs(np.array([r[y] for r in rows]) - pred(rows, keys, b))


def evening_totals() -> dict[str, float]:
    """{game_id: "+luck" total} for the DraftKings seasons: evening information, walk-forward fit
    (shadow_replay's numbers for edge-luck-total-open)."""
    rows, keys, out = data(), TOTAL["+luck"], {}
    for s in DK:
        te = [r for r in rows if r["season"] == s and r["e"]]
        b = ols([r for r in rows if r["season"] < s], keys, "total")
        out.update(zip((r["game_id"] for r in te), map(float, pred(te, keys, b, "e"))))
    return out


def specs(rows) -> None:
    ex = [r for r in rows if r["season"] in EXPLORE]
    ck = [r for r in rows if r["season"] in CHECK]
    for y, table in (("margin", MARGIN), ("total", TOTAL)):
        print(f"\n{y}: MAE  leave-one-season-out 2019-23 (n={len(ex)})   then 2024-25 (n={len(ck)}), change vs live with 95% interval")
        base = None
        for name, keys in table.items():
            loo = np.concatenate([mae([r for r in ex if r["season"] == s], keys, ols([r for r in ex if r["season"] != s], keys, y), y) for s in EXPLORE])
            b = ols(ex, keys, y)
            c = mae(ck, keys, b, y)
            base = base or (loo, c)
            ci = lambda d: f"{d.mean():+.4f} ±{1.96 * d.std() / len(d) ** .5:.4f}"  # noqa: E731
            print(f"  {name:<16} {loo.mean():.4f} ({ci(loo - base[0])})   {c.mean():.4f} ({ci(c - base[1])})   "
                  + " ".join(f"{k}={v:+.3f}" for k, v in zip(keys, b)))


def main() -> None:
    rows = data()
    if "bets" not in sys.argv:
        return specs(rows)
    from lab.studies import shadow_replay as SR
    from lab.studies.honest_opener import show
    from quant.betting import markets, shadow
    for mkt, y, table, gaps in (("spread", "margin", MARGIN, (2, 3, 4)), ("total", "total", TOTAL, (4, 5, 6))):
        for name, keys in table.items():
            by = defaultdict(list)
            for s in DK:
                b = ols([r for r in rows if r["season"] < s], keys, y)
                b0 = ols([r for r in rows if r["season"] < s], table["edge (live)"], y)
                te = [r for r in rows if r["season"] == s and r["e"]]
                for r, p, p0 in zip(te, pred(te, keys, b, "e"), pred(te, table["edge (live)"], b0, "e")):
                    line, close = SR._state(r, "open"), SR._state(r, "close")
                    n = line["home_spread" if mkt == "spread" else "total"]
                    if n is None or (mkt == "spread" and abs(n) > C.MAX_ABS_SPREAD):
                        continue
                    e = p + n if mkt == "spread" else p - n
                    if abs(e) > C.MAX_RAW_EDGE[mkt]:
                        continue
                    side = ("home" if e > 0 else "away") if mkt == "spread" else ("over" if e > 0 else "under")
                    ln = shadow.side_line(line, mkt, side)
                    res = markets.grade(mkt, side, ln, (r["total"] + r["margin"]) / 2, (r["total"] - r["margin"]) / 2)
                    cl = shadow.side_line(close, mkt, side)
                    by["all"].append({"season": s, "gap": abs(e), "result": res, "extra": (1 if e > 0 else -1) * (p - p0),
                                      "profit": {"W": markets.payout(shadow.side_price(line, side) or -110), "L": -1.0}.get(res, 0.0),
                                      "clv": None if cl is None else cl - ln if side == "over" else ln - cl})
            for g in gaps:
                show(f"{mkt} {name} gap {g}+", [b for b in by["all"] if b["gap"] >= g])
            if name != "edge (live)":
                show(f"   gap {gaps[1]}+, 1+ of it from the new terms", [b for b in by["all"] if b["gap"] >= gaps[1] and b["extra"] >= 1])


if __name__ == "__main__":
    main()
