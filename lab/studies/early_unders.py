"""Are NBA totals set too high in a season's first two weeks? Pre-registered in lab/IDEAS.md.

    python -m lab.studies.early_unders
"""
import math
import statistics as st
from datetime import date

from lab import lines
from lab.studies.clv_value import boot, pct
from quant import config as C
from quant.betting import markets
from quant.data import gamelog

EXPLORE, HOLDOUT, DAYS = (2018, 2019, 2020, 2021), (2022, 2023, 2027), 14


def games(seasons):
    for s in seasons:
        rows = [r for r in map(lines.clean, gamelog.load(s)) if r["season_type"] == 2]
        first = date.fromisoformat(min(r["date"] for r in rows))
        for r in rows:
            if r["close_total"] is not None:
                yield s, (date.fromisoformat(r["date"]) - first).days, r


def unders(seasons):
    out = []
    for s, d, r in games(seasons):
        if d < DAYS:
            res = markets.grade("total", "under", r["close_total"], r["h_pts"], r["a_pts"])
            out.append({"season": s, "date": r["date"], "res": res,
                        "pay": {"W": markets.payout(r["close_under_price"] or C.DEFAULT_PRICE), "L": -1.0}.get(res, 0.0)})
    return out


def show(name, b):
    w, l = (sum(x["res"] == k for x in b) for k in "WL")
    p = w / (w + l)
    pv = .5 * math.erfc((p - .5) / math.sqrt(.25 / (w + l)) / math.sqrt(2))
    print(f"{name}: under {p:.1%} ({w + l}), p={pv:.3f}, ROI {pct(boot(b, lambda r: r['pay']))}   by season "
          + "  ".join(f"{s} {sum(x['res'] == 'W' for x in b if x['season'] == s)}-{sum(x['res'] == 'L' for x in b if x['season'] == s)}" for s in sorted({x["season"] for x in b})))
    return p > .5238 and pv < .05, p > .5238 and w + l >= 200


def main():
    for wk in range(8):
        v = [r["h_pts"] + r["a_pts"] - r["close_total"] for _, d, r in games(EXPLORE) if d // 7 == wk]
        print(f"  week {wk + 1}: result minus total {st.mean(v):+.1f} (se {st.stdev(v) / math.sqrt(len(v)):.1f}, {len(v)} games)")
    if show("explore", unders(EXPLORE))[0]:
        print("PASSES" if show("holdout", unders(HOLDOUT))[1] else "FAILS")
    else:
        print("FAILS explore, holdout not opened")


if __name__ == "__main__":
    main()
