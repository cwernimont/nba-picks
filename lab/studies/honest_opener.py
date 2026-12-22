"""Do the NBA opener rules still win with only what was known when the opener posted?

DraftKings posts a game's opener the evening before (about 8 PM to midnight ET on 2026-12-20 and
21) and moves a quarter of them within half an hour. The replay, and the shadow book until
2026-12-22, bet that opener with the next morning's ratings, which include the previous
evening's games. Nobody could have placed those bets (NCAAB desk issue #30).

  morning   what the replay did: ratings and team context through yesterday
  evening   both through the day before yesterday. The schedule is public, so rest days still
            count tonight's game (a team playing tonight is on a back-to-back tomorrow).

Every rule is split by whether a team in the game played the evening the opener posted. The
projection is raw (config.SHADOW_CALIBRATED = False) and its fit walk-forward, as in the replay.
Then the edge total rule at every whole gap from 3 to 8, over and under apart.

    python -m lab.studies.honest_opener
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta

from lab import backtest as BT
from lab.studies import shadow_replay as SR
from lab.studies.model_edge import fit, predict
from quant import config as C
from quant.betting import markets, shadow
from quant.data import gamelog, ratings as rt
from quant.data.ratings import League, Rating
from quant.model.core import project

DK = (2026, 2027)


def eve(day: str) -> str:
    return (date.fromisoformat(day) - timedelta(days=1)).isoformat()


def evening_proj(season: int) -> dict[str, tuple[float, float]]:
    """{game_id: efficiency (margin, total)} from ratings as of the morning before game day."""
    rows = sorted(gamelog.load(season), key=lambda r: (r["date"], r["game_id"]))
    prior = BT.prior_for(season, {season - 1: gamelog.load(season - 1)})
    out, warm = {}, None
    for day in sorted({r["date"] for r in rows}):
        prof = rt.compute(rows, date.fromisoformat(eve(day)), prior, warm=warm)
        warm = prof or warm
        if not prof or len(prof) < 30:
            continue
        lg = League(eff=sum(p["adjoe"] for p in prof.values()) / len(prof), tempo=sum(p["adjt"] for p in prof.values()) / len(prof))
        R = {t: Rating(**{k: p[k] for k in Rating.__dataclass_fields__}) for t, p in prof.items()}
        for r in rows:
            if r["date"] == day:
                p = project(R[r["home"]], R[r["away"]], lg, r["neutral"])
                out[r["game_id"]] = (p.margin, p.total)
    return out


def edge_rule(market, gap, side=None):
    f = shadow._edge(market, gap)
    return lambda g: (lambda s: s if side in (None, s) else None)(f(g))


def bets(rows, params, late, rules, variant, model="edge", luck=None):
    """rule id -> its bets at DraftKings' opener. model "eff": the efficiency model's own numbers.
    luck: {game_id: luck-adjusted total} (luck_factors.evening_totals), for the rule that uses it."""
    out = defaultdict(list)
    for season in DK:
        log = sorted(gamelog.load(season), key=lambda r: (r["date"], r["game_id"]))
        played = defaultdict(set)
        for r in log:
            played[r["date"]] |= {r["home"], r["away"]}
        T, i = shadow.Teams(), 0
        for r in sorted((r for r in rows if r["season"] == season), key=lambda r: (r["date"], r["game_id"])):
            cut = r["date"] if variant == "morning" else eve(r["date"])
            while i < len(log) and log[i]["date"] < cut:
                T.add(log[i])
                i += 1
            if "eff_margin" not in r or r["game_id"] not in late:
                continue
            x = r if variant == "morning" else {**r, "eff_margin": late[r["game_id"]][0], "eff_total": late[r["game_id"]][1]}
            m, t = predict(x, params[season]) if model == "edge" else (x["eff_margin"], x["eff_total"])
            tonight = played[eve(r["date"])]
            h, a = T.context(r["home"]), T.context(r["away"])
            if variant != "morning":  # the schedule is known: a team playing tonight has zero days off
                h, a = (({**c, "last_date": eve(r["date"])} if c and team in tonight else c)
                        for c, team in ((h, r["home"]), (a, r["away"])))
            line, close = SR._state(r, "open"), SR._state(r, "close")
            g = shadow.view(day=r["date"], game_id=r["game_id"], home=r["home"], away=r["away"], neutral=r["neutral"],
                            entry=line, opened=line, m=m, t=t, h=h, a=a, h_conf=r["home_conf"], a_conf=r["away_conf"],
                            season_type=r["season_type"], t_luck=(luck or {}).get(r["game_id"]))
            for rule in rules:
                side = shadow.fire(rule, g)
                if side is None:
                    continue
                n = shadow.side_line(line, rule.market, side)
                price = shadow.side_price(line, side) or C.DEFAULT_PRICE
                res = markets.grade(rule.market, side, n, (r["total"] + r["margin"]) / 2, (r["total"] - r["margin"]) / 2)
                cl = shadow.side_line(close, rule.market, side)
                out[rule.id].append({"season": season, "date": r["date"], "month": int(r["date"][5:7]), "result": res, "side": side,
                                     "rule": rule.id, "market": rule.market, "line": n, "price": price, "game_id": r["game_id"], "m": m, "t": t,
                                     "move": 0.0, "vetoed": False,
                                     "eve_game": bool({r["home"], r["away"]} & tonight),
                                     "profit": {"W": markets.payout(price), "L": -1.0}.get(res, 0.0),
                                     "clv": None if cl is None else cl - n if side == "over" else n - cl,
                                     "worth": None if cl is None else markets.value_at_close(rule.market, side, n, price, cl, shadow.side_price(close, side))})
    return out


def show(label, bs):
    print(f"{label:<44} {SR.fmt(shadow.stats(bs)):<72} | " + " | ".join(
        f"{s}: " + (lambda x: f"{x['n']} {x['win'] or 0:.1%} {x['roi'] or 0:+.1%}")(shadow.stats([b for b in bs if b["season"] == s])) for s in DK))


def main() -> None:
    rows = BT.table(SR.SEASONS)
    params = {s: fit([r for r in rows if r["season"] < s]) for s in DK}
    with ProcessPoolExecutor(2) as pool:
        late = {k: v for part in pool.map(evening_proj, DK) for k, v in part.items()}
    rules = [r for r in shadow.RULES if r.entry == "open" and "luck" not in r.id]
    probes = [shadow.Rule(f"total-gap-{g}{'-' + s if s else ''}", "", "total", "open", edge_rule("total", g, s), "", "2026")
              for g in (3, 4, 5, 6, 7, 8) for s in (None, "over", "under")]
    res = {v: bets(rows, params, late, rules + probes, v) for v in ("morning", "evening")}
    for r in rules:
        for v in res:
            show(f"{r.id} {v}", res[v][r.id])
        show("   evening, a team played tonight", [b for b in res["evening"][r.id] if b["eve_game"]])
        show("   evening, both idle tonight", [b for b in res["evening"][r.id] if not b["eve_game"]])
    print("\nEdge total side at the opener, evening information, by gap:")
    for p in probes:
        show(p.id, res["evening"][p.id])


if __name__ == "__main__":
    main()
