"""Replay every shadow-book rule on every logged NBA season, the way the live book would bet it.

Each game is seen as the live book sees it (`quant.betting.shadow.view`): the entry line, the
book's open, the model's margin and total, and both teams' context built only from games
before game day (`shadow.Teams`, the same object the live book uses). Entries:

  open     DraftKings' opener, with only what was known the evening before
           (lab/studies/honest_opener.py; 2026-2027 only: ESPN's feed has no older openers)
  first    a modelled first look half-way from the open to the close (2026-2027)
  pregame / close   the close (consensus 2019-2023, DraftKings 2026-2027; ESPN has no NBA lines
           for 2024-2025)

Model rules use the edge projection with coefficients fit walk-forward (`lab.studies.model_edge`
fit on every season before the one graded), so no season grades its own fit; `base` is the same
rule on the plain efficiency model. Prices are the book's where it has them, -110 otherwise.
Holdout = the replay seasons after the ones a rule was chosen on (`Rule.explore`).

    python -m lab.studies.shadow_replay             # print every rule
    python -m lab.studies.shadow_replay --publish   # also write quant/betting/shadow_replay.json

Write-up: lab/findings/2026-12-20-shadow-book.md.
"""
import argparse
import json
from collections import defaultdict
from datetime import date

from lab.backtest import close_ok, open_ok, table
from lab.studies.model_edge import fit, predict
from quant import config as C
from quant.betting import markets, shadow
from quant.data import gamelog

SEASONS = range(2019, 2028)


def _seasons(spec: str) -> set[int]:
    a, _, b = spec.partition("-")
    return set(range(int(a), int(b or a) + 1))


def _state(r: dict, when: str) -> dict:
    """A LineState-shaped dict from the game log: open, close, or the half-way first look."""
    if when == "first":
        o, c = _state(r, "open"), _state(r, "close")
        mid = lambda a, b: None if a is None or b is None else round((a + b) / 2 * 2) / 2  # noqa: E731
        return {"home_spread": mid(o["home_spread"], c["home_spread"]), "total": mid(o["total"], c["total"]),
                "home_price": o["home_price"], "away_price": o["away_price"],
                "over_price": o["over_price"], "under_price": o["under_price"]}
    ok = close_ok(r) if when == "close" else open_ok(r)
    tot_ok = r[f"{when}_total"] is not None and not (when == "open" and "open_total" in (r["line_flag"] or ""))
    p = lambda k: (int(r[k]) if r.get(k) is not None else None)  # noqa: E731
    return {"home_spread": r[f"{when}_spread"] if ok else None,
            "home_price": p(f"{when}_home_price") if ok else None, "away_price": p(f"{when}_away_price") if ok else None,
            "total": r[f"{when}_total"] if tot_ok else None,
            "over_price": p(f"{when}_over_price"), "under_price": p(f"{when}_under_price")}


def bets(rows_by_season: dict[int, list[dict]], params_by_season: dict, model: str = "edge", rules=None) -> dict[str, list]:
    """rule id -> [bet], each {season, date, month, result, profit, clv, move, vetoed}."""
    out = defaultdict(list)
    for season, rows in sorted(rows_by_season.items()):
        log = sorted(gamelog.load(season), key=lambda r: (r["date"], r["game_id"]))
        T, i = shadow.Teams(), 0
        params = params_by_season.get(season)
        for r in sorted(rows, key=lambda r: (r["date"], r["game_id"])):
            while i < len(log) and log[i]["date"] < r["date"]:
                T.add(log[i])
                i += 1
            if "eff_margin" not in r:
                continue
            if model == "edge" and params:
                m, t = predict(r, params)
            elif model == "eff":
                m, t = r["eff_margin"], r["eff_total"]
            else:
                m = t = None
            opened, close = _state(r, "open"), _state(r, "close")
            h, a = T.context(r["home"]), T.context(r["away"])
            for rule in rules or shadow.RULES:
                if rule.entry == "open":  # lab.studies.honest_opener bets these
                    continue
                entry = {"first": "first"}.get(rule.entry, "close")
                if entry != "close" and season < 2026:
                    continue
                state = _state(r, entry)
                g = shadow.view(day=r["date"], game_id=r["game_id"], home=r["home"], away=r["away"],
                                neutral=r["neutral"], entry=state, opened=opened,
                                m=m, t=t, h=h, a=a, h_conf=r["home_conf"], a_conf=r["away_conf"],
                                season_type=r["season_type"])
                side = shadow.fire(rule, g)
                if side is None:
                    continue
                line = shadow.side_line(state, rule.market, side)
                price = shadow.side_price(state, side) or C.DEFAULT_PRICE
                home_pts, away_pts = (r["total"] + r["margin"]) / 2, (r["total"] - r["margin"]) / 2
                res = markets.grade(rule.market, side, line, home_pts, away_pts)
                cl = shadow.side_line(close, rule.market, side)
                clv = None
                if cl is not None and entry != "close":
                    clv = line - cl if (rule.market == "spread" or side == "under") else cl - line
                elif entry == "close":
                    clv = 0.0
                mv = shadow.move_against(g, rule.market, side)
                out[rule.id].append({"season": season, "date": r["date"], "month": int(r["date"][5:7]),
                                     "rule": rule.id, "market": rule.market, "side": side, "line": line, "price": price,
                                     "game_id": r["game_id"], "m": m, "t": t, "result": res, "profit": {"W": markets.payout(price), "L": -1.0}.get(res, 0.0),
                                     "clv": clv, "worth": None if cl is None or entry == "close" else
                                     markets.value_at_close(rule.market, side, line, price, cl, shadow.side_price(close, side)), "move": mv, "vetoed": shadow.vetoed(mv, rule.market)})
    return out


def per_week(bs: list[dict]) -> tuple[float, dict]:
    by_season = defaultdict(list)
    for b in bs:
        by_season[b["season"]].append(b["date"])
    weeks = sum(max(1, (date.fromisoformat(max(d)) - date.fromisoformat(min(d))).days / 7) for d in by_season.values())
    months = defaultdict(int)
    for b in bs:
        months[b["month"]] += 1
    n_seasons = len(by_season) or 1
    # bets per week in each calendar month, averaged over the replay seasons (~4.35 weeks a month)
    return round(len(bs) / weeks, 2) if weeks else 0.0, {m: round(n / n_seasons / 4.35, 2) for m, n in sorted(months.items())}


def replay(bs: list[dict], rule) -> dict:
    s = shadow.stats(bs)
    pw, by_month = per_week(bs)
    hold = sorted({b["season"] for b in bs} - _seasons(rule.explore))
    hb = [b for b in bs if b["season"] in hold]
    return {**s, "seasons": sorted({b["season"] for b in bs}), "per_week": pw, "per_week_by_month": by_month,
            "by_season": {str(k): shadow.stats([b for b in bs if b["season"] == k]) for k in sorted({b["season"] for b in bs})},
            "holdout": {"seasons": hold, **shadow.stats(hb)} if hb else None,
            "veto": {"move": C.SHADOW_VETO_MOVE[rule.market], "kept": shadow.stats([b for b in bs if not b["vetoed"]]),
                     "vetoed": shadow.stats([b for b in bs if b["vetoed"]])}}


def fmt(s: dict) -> str:
    if not s or not s.get("n"):
        return "n=0"
    clv = f"  CLV {s['clv_mean']:+.2f} [{s['clv_lo']}, {s['clv_hi']}]" if s.get("clv_lo") is not None else ""
    return f"{s['w']}-{s['l']}-{s['p']} ({s['win']:.1%}) ROI {s['roi']:+.1%} n={s['n']}{clv}"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--publish", action="store_true")
    a = ap.parse_args(argv)
    rows = table(SEASONS)
    by_season = defaultdict(list)
    for r in rows:
        by_season[r["season"]].append(r)
    params = {s: fit([r for r in rows if r["season"] < s]) for s in SEASONS if s > 2019}
    edge_bets, eff_bets = bets(by_season, params, "edge"), bets(by_season, params, "eff")
    from lab.studies import honest_opener as HO, luck_factors  # both build on this module
    opens, late, luck = [r for r in shadow.RULES if r.entry == "open"], {}, luck_factors.evening_totals()
    for s in HO.DK:
        late.update(HO.evening_proj(s))
    edge_bets.update(HO.bets(rows, params, late, opens, "evening", luck=luck))
    eff_bets.update(HO.bets(rows, params, late, opens, "evening", model="eff"))
    model_rules = {"edge-spread-open", "edge-total-open", "edge-spread-first", "edge-total-first"}
    doc = {"made": date.today().isoformat(), "made_by": "python -m lab.studies.shadow_replay --publish",
           "note": "Open entries use only what was known the evening before. Consensus closes 2019-2023 (no prices: -110), DraftKings opens/closes 2026-2027; no NBA lines in ESPN's feed for 2024-2025.",
           "projection": "edge", "rules": {}}
    for rule in shadow.RULES:
        R = replay(edge_bets[rule.id], rule)
        if rule.id in model_rules:
            R["base"] = replay(eff_bets[rule.id], rule)
        doc["rules"][rule.id] = R
        print(f"{rule.id:<22} {rule.entry:<8} all {fmt(R)}")
        for k, v in R["by_season"].items():
            print(f"    {k}: {fmt(v)}")
        if R["holdout"]:
            print(f"    holdout {R['holdout']['seasons']}: {fmt(R['holdout'])}")
        if "base" in R:
            print(f"    efficiency-model base: {fmt(R['base'])}")
    if a.publish:
        C.SHADOW_REPLAY.write_text(json.dumps(doc, indent=1, sort_keys=True))
        print(f"wrote {C.SHADOW_REPLAY}")


if __name__ == "__main__":
    main()
