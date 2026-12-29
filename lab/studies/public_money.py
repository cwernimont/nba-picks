"""Do real public bet and money percentages point to NBA bets that pay? Pre-registered in lab/IDEAS.md (#77).

    python -m lab.studies.public_money --coverage     # what matched and how many bets each rule makes, no results
    python -m lab.studies.public_money

Data: "MGM Grand NBA betting data" by Casey Durfee, Kaggle, CC BY-SA 4.0
(https://www.kaggle.com/datasets/caseydurfee/mgm-grand-nba-betting-data): BetMGM's closing lines and prices with the share
of bets and of money on each side, October 2021 to 2026-02-12. Its author collected it from Yahoo's pages, so the file stays
in lab/out/ and is never republished: only totals are written up. Results are graded from our own game log.
"""
import csv
import io
import math
import sys
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np

from lab.backtest import table
from lab.studies.clv_value import boot, pct
from lab.studies.model_edge import fit, predict
from lab.studies.predicted_move import ridge
from quant import config as C
from quant.betting import markets, shadow
from quant.data import gamelog

URL = "https://www.kaggle.com/api/v1/datasets/download/caseydurfee/mgm-grand-nba-betting-data"
FILE = Path(__file__).resolve().parents[1] / "out" / "mgm_odds.csv"
EXPLORE, HOLDOUT = (2022, 2023, 2024), (2025, 2026)
FADE = {"spread": 30.0, "total": 12.0}    # back a side with at most this share of the bets
SHARP = {"spread": 10.0, "total": 5.0}    # back a side whose share of the money beats its share of the bets by this much
WORTH = .03                               # the combined model bets only where it expects this much a unit after the cut
P_BAR = .05 / 6                           # three rules, two markets
SIDES = {"spread": ("home", "away"), "total": ("over", "under")}


def odds() -> list[dict]:
    if not FILE.exists():
        FILE.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(URL, timeout=60) as r:
            FILE.write_bytes(zipfile.ZipFile(io.BytesIO(r.read())).read("all_odds.csv"))
    with FILE.open(newline="") as f:
        return list(csv.DictReader(f))


def games() -> list[dict]:
    """Every game in the file joined to our result, our walk-forward projection and both teams' context before that day."""
    seasons = EXPLORE + HOLDOUT
    rows = table(range(2019, max(seasons) + 1))
    params = {s: fit([r for r in rows if r["season"] < s]) for s in seasons}
    proj = {str(r["game_id"]): (*predict(r, params[r["season"]]), r["h_rest"], r["a_rest"]) for r in rows if r["season"] in seasons and "eff_margin" in r}
    got = {}
    for o in odds():
        n = lambda k: float(o[k]) if o[k] else None  # noqa: E731
        share = {k: n(f"{k}_percentage") for m, ss in (("spread", ("home", "away")), ("total", ("over", "under")), ("money", ("home", "away")))
                 for s in ss for k in (f"{m}_{s}_wager", f"{m}_{s}_stake")}
        got[o["game_date"][:10], o["home_team"], o["away_team"]] = {
            **share, "spread": n("spread_home_points"), "total": n("total_over_points"),
            **{f"{m}_{s}_price": int(n(f"{m}_{s}_odds") or C.DEFAULT_PRICE) for m, ss in SIDES.items() for s in ss}}
    cities = {h for _, h, _ in got}
    short = lambda t: "LA Lakers" if t == "Los Angeles Lakers" else next(c for c in cities if t.startswith(c))  # noqa: E731
    out = []
    for s in seasons:
        T, waiting, day = shadow.Teams(), [], None
        for r in sorted(gamelog.load(s), key=lambda r: (r["date"], r["game_id"])):
            if r["date"] != day:
                for w in waiting:
                    T.add(w)
                waiting, day = [], r["date"]
            o = got.get((r["date"], short(r["home"]), short(r["away"])))
            # ESPN has no lines for 2024-2025, so each team's record against the line uses this file's lines in every season
            waiting.append({**r, "close_spread": o["spread"], "close_total": o["total"], "line_flag": ""} if o else r)
            p = proj.get(str(r["game_id"]))
            if o and p and o["spread_home_wager"] is not None and o["total_over_wager"] is not None:
                out.append({**o, "season": s, "date": r["date"], "id": str(r["game_id"]), "h_pts": r["h_pts"], "a_pts": r["a_pts"], "m": p[0], "t": p[1], "rest": tuple(min(x if x is not None else 4, 4) for x in p[2:]),
                            "h": T.context(r["home"]), "a": T.context(r["away"]), "post": r["season_type"] == 3, "log_spread": r["close_spread"]})
    return out


def line(g, market, side):
    return -g["spread"] if side == "away" else g[market]


def bet(g, market, side) -> dict:
    price = g[f"{market}_{side}_price"]
    res = markets.grade(market, side, line(g, market, side), g["h_pts"], g["a_pts"])
    gap = (g["m"] + g["spread"]) if market == "spread" else (g["t"] - g["total"])
    return {"season": g["season"], "date": g["date"], "side": side, "res": res, "ours": (gap > 0) == (side in ("home", "over")),
            "pay": {"W": markets.payout(price), "L": -1.0}.get(res, 0.0)}


def fade(g, market):
    return next((s for s in SIDES[market] if g[f"{market}_{s}_wager"] <= FADE[market]), None)


def sharp(g, market):
    return next((s for s in SIDES[market] if g[f"{market}_{s}_stake"] - g[f"{market}_{s}_wager"] >= SHARP[market]), None)


def inputs(g, market) -> list[float]:
    """Everything the combined model sees, toward home / over."""
    a, b = SIDES[market]
    num = lambda x: 0.0 if x is None else float(x)  # noqa: E731
    h, w = g["h"], g["a"]
    out = [g[f"{market}_{a}_wager"], g[f"{market}_{a}_stake"], g[f"{market}_{a}_stake"] - g[f"{market}_{a}_wager"],
           g["spread_home_wager"], g["total_over_wager"], num(g["money_home_wager"]), num(g["money_home_stake"]) - num(g["money_home_wager"]),
           markets.implied(g[f"{market}_{a}_price"]) - markets.implied(g[f"{market}_{b}_price"]),
           g["m"] + g["spread"], g["t"] - g["total"], g["spread"], abs(g["spread"]), g["total"], float(g["post"]), g["rest"][0] - g["rest"][1], g["rest"][0] + g["rest"][1]]
    for k in CONTEXT:
        out += [num(h.get(k)) - num(w.get(k)), num(h.get(k)) + num(w.get(k))]
    return out


CONTEXT: tuple = ()


def combined(rows, market, season) -> list[dict]:
    """Ridge on earlier seasons predicts how far the result lands past the line; bet a side when its price is worth it."""
    miss = lambda g: g["h_pts"] - g["a_pts"] + g["spread"] if market == "spread" else g["h_pts"] + g["a_pts"] - g["total"]  # noqa: E731
    past = [g for g in rows if g["season"] < season]
    X, y = np.array([inputs(g, market) for g in past]), np.array([miss(g) for g in past], float)
    f, _ = ridge(X, y)
    sd, out = float(np.std(y)), []
    for g in (g for g in rows if g["season"] == season):
        up = f(np.array(inputs(g, market)))
        for side, toward in zip(SIDES[market], (up, -up)):
            win = .5 * (1 + math.erf(toward / sd / math.sqrt(2)))
            if win * (1 + markets.payout(g[f"{market}_{side}_price"])) - 1 >= WORTH:
                out.append((g, side))
    return out


RULES = {"fade the crowd": fade, "follow the big money": sharp}


def picks(rows, name, market, seasons):
    if name == "everything combined":
        return [x for s in seasons if s > min(EXPLORE) for x in combined(rows, market, s)]
    return [(g, s) for g in rows if g["season"] in seasons and (s := RULES[name](g, market))]


def show(name, b):
    w, l = (sum(x["res"] == k for x in b) for k in "WL")
    if w + l < 2:
        print(f"    {name:<26}{w + l} bets")
        return 0, 1, w + l, 0
    p, r = w / (w + l), boot(b, lambda x: x["pay"])
    pv = .5 * math.erfc((p - .5) / math.sqrt(.25 / (w + l)) / math.sqrt(2))
    print(f"    {name:<26}{p:.1%} of {w + l:<5} p={pv:.4f}  return {pct(r)}")
    return p, pv, w + l, r[0]


def main(argv) -> None:
    global CONTEXT
    rows = games()
    CONTEXT = tuple(sorted(k for k, v in rows[-1]["h"].items() if isinstance(v, (int, float)) and not isinstance(v, bool)))
    names = (*RULES, "everything combined")
    if "--coverage" in argv:
        n = defaultdict(int)
        for g in rows:
            n[g["season"]] += 1
        both = [g for g in rows if g["log_spread"] is not None]
        print("games", dict(n), " | our logged close within 1.5 of BetMGM's:", f"{np.mean([abs(g['log_spread'] - g['spread']) <= 1.5 for g in both]):.1%} of {len(both)}")
        print("team context:", CONTEXT)
        for m in SIDES:
            for name in names:
                b = picks(rows, name, m, EXPLORE)
                print(m, name, len(b), "explore bets;", {s: sum(x == s for _, x in b) for s in SIDES[m]})
        return
    for m in SIDES:
        for name in names:
            print(f"{m}: {name}")
            b = [bet(g, m, s) for g, s in picks(rows, name, m, EXPLORE)]
            p, pv, _, _ = show("explore 2022-2024", b)
            for s in EXPLORE:
                show(f"  {s}", [x for x in b if x["season"] == s])
            show("  our number agrees", [x for x in b if x["ours"]])
            show("  our number disagrees", [x for x in b if not x["ours"]])
            if not (p > .5238 and pv < P_BAR):
                print("    FAILS explore, holdout not opened")
                continue
            b = [bet(g, m, s) for g, s in picks(rows, name, m, HOLDOUT)]
            p, _, n, ret = show("holdout 2025-2026", b)
            for s in HOLDOUT:
                show(f"  {s}", [x for x in b if x["season"] == s])
            print("    PASSES" if p > .5238 and n >= 200 and ret > 0 else "    FAILS")


if __name__ == "__main__":
    main(sys.argv[1:])
