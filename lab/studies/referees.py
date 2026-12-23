"""Is the referee crew in the closing line? Pre-registered in lab/IDEAS.md.

    python -m lab.studies.referees      # the first run reads ~9,500 game summaries from ESPN (a few minutes)
"""
import json
import math
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from lab.studies.clv_value import boot, pct
from quant import config as C
from quant.betting import markets, shadow
from quant.data import gamelog, net

CREWS = Path(__file__).resolve().parents[1] / "out" / "crews.json"
URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={}"
SEASONS, EXPLORE, HOLDOUT = range(2019, 2028), (2020, 2021, 2022), (2023, 2026, 2027)
SHRINK, MIN_TEAM = 60, 5


def crews() -> dict[str, list[str]]:
    got = json.loads(CREWS.read_text()) if CREWS.exists() else {}
    todo = [r["game_id"] for s in SEASONS for r in gamelog.load(s) if r["game_id"] not in got]

    def one(gid):
        try:
            info = json.loads(net.get(URL.format(gid))).get("gameInfo") or {}
            return gid, [o["fullName"] for o in info.get("officials") or [] if o.get("fullName")]
        except Exception as e:
            print(f"  {gid}: {type(e).__name__}")
            return gid, None
    CREWS.parent.mkdir(parents=True, exist_ok=True)
    for i in range(0, len(todo), 500):
        with ThreadPoolExecutor(12) as pool:
            got.update({g: c for g, c in pool.map(one, todo[i:i + 500]) if c is not None})
        CREWS.write_text(json.dumps(got))
        print(f"  crews: {min(i + 500, len(todo))} of {len(todo)}", flush=True)
    return got


def table() -> list[dict]:
    """Every game with its crew's two numbers as of that morning."""
    who, refs, out = crews(), defaultdict(lambda: [0, 0.0, 0.0]), []
    for s in SEASONS:
        teams, days = defaultdict(lambda: [0, 0.0, 0.0]), defaultdict(list)  # games, own fouls, fouls drawn
        for r in gamelog.load(s):
            days[r["date"]].append(r)
        for d in sorted(days):
            done = []
            for r in days[d]:
                crew, h, a = (who.get(r["game_id"]) or [])[:3], teams[r["home"]], teams[r["away"]]
                if r["h_pf"] is None or r["a_pf"] is None:
                    continue
                if len(crew) == 3 and min(h[0], a[0]) >= MIN_TEAM:
                    # a side's expected fouls: halfway between its own average and what its opponent draws
                    eh, ea = ((x[1] / x[0] + y[2] / y[0]) / 2 for x, y in ((h, a), (a, h)))
                    fouls, lean = r["h_pf"] + r["a_pf"] - eh - ea, (r["a_pf"] - r["h_pf"]) - (ea - eh)
                    num = [sum(refs[c][k] / (refs[c][0] + SHRINK) for c in crew) / 3 for k in (1, 2)]
                    out.append({**r, "season": s, "fouls": fouls, "lean": lean, "crew_fouls": num[0], "crew_lean": num[1]})
                    done.append((crew, fouls, lean))
            for r in days[d]:
                if r["h_pf"] is not None and r["a_pf"] is not None:
                    for t, own, drew in ((r["home"], r["h_pf"], r["a_pf"]), (r["away"], r["a_pf"], r["h_pf"])):
                        teams[t] = [teams[t][0] + 1, teams[t][1] + own, teams[t][2] + drew]
            for crew, f, ln in done:
                for c in crew:
                    refs[c] = [refs[c][0] + 1, refs[c][1] + f, refs[c][2] + ln]
    return out


def bets(rows, market, key, lo, hi) -> list[dict]:
    out = []
    for r in rows:
        v = r[key]
        if lo < v < hi or r["close_total" if market == "total" else "close_spread"] is None:
            continue
        if market == "spread" and "close_" in (r["line_flag"] or ""):
            continue
        side = ("over", "under")[int(v <= lo)] if market == "total" else ("home", "away")[int(v <= lo)]
        line = {"home_spread": r["close_spread"], "total": r["close_total"], "home_price": r["close_home_price"], "away_price": r["close_away_price"],
                "over_price": r["close_over_price"], "under_price": r["close_under_price"]}
        res = markets.grade(market, side, shadow.side_line(line, market, side), r["h_pts"], r["a_pts"])
        pay = {"W": markets.payout(shadow.side_price(line, side) or C.DEFAULT_PRICE), "L": -1.0}.get(res, 0.0)
        out.append({"season": r["season"], "date": r["date"], "res": res, "pay": pay, "side": side})
    return out


def record(b) -> tuple[float, float, int]:
    w, l = (sum(x["res"] == k for x in b) for k in "WL")
    p = w / (w + l)
    return p, .5 * math.erfc((p - .5) / math.sqrt(.25 / (w + l)) / math.sqrt(2)), w + l


def main() -> None:
    rows = table()
    ex = [r for r in rows if r["season"] in EXPLORE]
    print(f"{len(rows)} games with a crew and team averages, {len(ex)} in explore")
    print("CHECK, 2020-2022: does the crew's number predict the whistle?")
    for key, real in (("crew_fouls", "fouls"), ("crew_lean", "lean")):
        x, y = np.array([r[key] for r in ex]), np.array([r[real] for r in ex])
        b = np.polyfit(x, y, 1)[0]
        se = np.std(y - b * x) / np.std(x) / math.sqrt(len(x))
        print(f"  {key:<11} spread of the number {x.std():.2f}, correlation {np.corrcoef(x, y)[0, 1]:+.3f}, slope {b:+.2f} (se {se:.2f})")
    for name, market, key in (("A, totals", "total", "crew_fouls"), ("B, spreads", "spread", "crew_lean")):
        lo, hi = np.quantile([r[key] for r in ex], [.2, .8])
        b = bets(ex, market, key, lo, hi)
        p, pv, n = record(b)
        sides = "  ".join(f"{s} {record([x for x in b if x['side'] == s])[0]:.1%} ({record([x for x in b if x['side'] == s])[2]})" for s in sorted({x["side"] for x in b}))
        ok = p > .5238 and pv < .05
        print(f"TEST {name}: explore {p:.1%} ({n}), p={pv:.3f}, ROI {pct(boot(b, lambda r: r['pay']))}   {sides}   {'to the holdout' if ok else 'FAILS explore, holdout not opened'}")
        if ok:
            b = bets([r for r in rows if r["season"] in HOLDOUT], market, key, lo, hi)
            p, _, n = record(b)
            by = "  ".join(f"{s} {record([x for x in b if x['season'] == s])[0]:.1%} ({record([x for x in b if x['season'] == s])[2]})" for s in HOLDOUT)
            print(f"  holdout {p:.1%} ({n}), ROI {pct(boot(b, lambda r: r['pay']))}   {by}   {'PASSES' if p > .5238 and n >= 200 else 'FAILS'}")
    mv = [(r["crew_fouls"], r["close_total"] - r["open_total"]) for r in rows if r["season"] in (2026, 2027) and None not in (r["open_total"], r["close_total"])
          and "open_total" not in (r["line_flag"] or "")]
    print(f"SHOWN: crew fouls against the 2026-27 move of the total: correlation {np.corrcoef(*zip(*mv))[0, 1]:+.3f} ({len(mv)} games)")


if __name__ == "__main__":
    main()
