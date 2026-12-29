"""Does a rule's bet win more often when the model sits on the same side? (pre-registered in lab/IDEAS.md)

Only rules that ignore the model can answer. Explore bets every one of them at the consensus close
of 2020-2023; confirm bets them as the shadow replay does in 2026-2027 (openers with evening
information). The edge projection is walk-forward and calibrated to each slate, as the Today tab
prints it (the rules themselves see it raw).

    python -m lab.studies.agreement            # explore and confirm
    python -m lab.studies.agreement forward    # the paper book so far

Write-up: lab/findings/2026-12-22-agreement.md.
"""
import math
import random
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

from lab import backtest as BT
from lab.studies import honest_opener as HO, shadow_replay as SR
from lab.studies.model_edge import fit, predict
from quant.betting import markets, shadow
from quant.model.core import calibrate

EXPLORE = range(2020, 2024)
RULES = [r for r in shadow.RULES if not r.id.startswith("edge")]
MATCH = 0.05  # the page calls anything closer than this a match


def edge(market: str, side: str, line: float, m, t) -> float | None:
    """Points the model sits toward `side`, from the number bet (web/js/advice.js, modelEdge)."""
    if (m if market == "spread" else t) is None:
        return None
    return {"home": lambda: line + m, "away": lambda: line - m, "over": lambda: t - line, "under": lambda: line - t}[side]()


def calibrated(bets: list[dict], rows: list[dict], proj: dict, when: str) -> list[dict]:
    """The bets with `edge` set, each slate's projection scaled to that slate's `when` lines."""
    slate = defaultdict(list)
    for r in rows:
        if r["game_id"] in proj:
            slate[r["date"]].append((*proj[r["game_id"]], SR._state(r, when)))
    cal = {d: calibrate([(m, -x["home_spread"]) for m, _, x in xs if x["home_spread"] is not None],
                        [(t, x["total"]) for _, t, x in xs if x["total"] is not None]) for d, xs in slate.items()}
    return [{**b, "edge": edge(b["market"], b["side"], b["line"], b["m"] * cal[b["date"]]["spread_scale"], b["t"] * cal[b["date"]]["total_scale"])}
            for b in bets if b["m"] is not None]


def samples() -> tuple[list[dict], list[dict]]:
    rows = BT.table(SR.SEASONS)
    params = {s: fit([r for r in rows if r["season"] < s]) for s in (*EXPLORE, *HO.DK)}
    proj = {r["game_id"]: predict(r, params[r["season"]]) for r in rows if r["season"] in params and "eff_margin" in r}
    pick = lambda seasons: {s: [r for r in rows if r["season"] == s] for s in seasons}  # noqa: E731
    flat = lambda d: [b for bs in d.values() for b in bs]  # noqa: E731
    first = flat(SR.bets(pick(EXPLORE), params, rules=[replace(r, entry="close") for r in RULES]))
    with ProcessPoolExecutor(2) as pool:
        late = {k: v for part in pool.map(HO.evening_proj, HO.DK) for k, v in part.items()}
    evening = {r["game_id"]: predict({**r, "eff_margin": late[r["game_id"]][0], "eff_total": late[r["game_id"]][1]}, params[r["season"]])
               for r in rows if r["game_id"] in late and "eff_margin" in r}
    opens = flat(HO.bets(rows, params, late, [r for r in RULES if r.entry == "open"], "evening"))
    closes = flat(SR.bets(pick(HO.DK), params, rules=[r for r in RULES if r.entry != "open"]))
    return calibrated(first, rows, proj, "close"), calibrated(opens, rows, evening, "open") + calibrated(closes, rows, proj, "close")


def once(bets: list[dict]) -> list[dict]:
    """One bet per game, market and side (the first rule's), however many rules made it."""
    return list({(b["game_id"], b["market"], b["side"]): b for b in reversed(bets)}.values())


def cell(bs: list[dict]) -> str:
    s = [b for b in bs if b["result"] in "WL"]
    if not s:
        return f"{'-':<34}"
    w = sum(b["result"] == "W" for b in s)
    be = sum(1 / (1 + markets.payout(b["price"])) for b in s) / len(s)
    return f"{f'{w}-{len(s) - w}':>10} {w / len(s):6.1%} ROI {sum(b['profit'] for b in s) / len(s):+6.1%} (BE {be:.1%})"


def split(bs: list[dict]) -> tuple[list[dict], list[dict]]:
    return [b for b in bs if b["edge"] is not None and b["edge"] > MATCH], [b for b in bs if b["edge"] is not None and b["edge"] < -MATCH]


def gap(yes: list[dict], no: list[dict]) -> tuple[float, float, float]:
    """(win-rate difference, its 95% half-width, one-sided p)."""
    n = [[b["result"] == "W" for b in x if b["result"] in "WL"] for x in (yes, no)]
    if not all(n):
        return 0.0, 0.0, 1.0
    p = [sum(x) / len(x) for x in n]
    q = sum(map(sum, n)) / sum(map(len, n))
    d, se0 = p[0] - p[1], math.sqrt(q * (1 - q) * sum(1 / len(x) for x in n)) or 1.0
    return d, 1.96 * math.sqrt(sum(a * (1 - a) / len(x) for a, x in zip(p, n))), 0.5 * math.erfc(d / se0 / math.sqrt(2))


def by_day(bs: list[dict], sims: int = 2000) -> str:
    """After the fact: the gap's 95% range when whole days are resampled, so opposite sides of one game
    and shared slates can't make it look surer than it is."""
    days = defaultdict(lambda: [0, 0, 0, 0])
    for i, part in enumerate(split(bs)):
        for b in part:
            if b["result"] in "WL":
                days[b["date"]][2 * i] += b["result"] == "W"
                days[b["date"]][2 * i + 1] += 1
    rows, rng, out = list(days.values()), random.Random(1222), []
    for _ in range(sims):
        w, n, x, m = map(sum, zip(*rng.choices(rows, k=len(rows))))
        out.append(w / n - x / m)
    out.sort()
    return f"[{out[int(.025 * sims)]:+.1%}, {out[int(.975 * sims)]:+.1%}], above zero {sum(v > 0 for v in out) / sims:.1%}"


def show(name: str, bs: list[dict]) -> None:
    yes, no = split(bs)
    d, h, p = gap(yes, no)
    print(f"  {name:<34} agrees {cell(yes)}   disagrees {cell(no)}   gap {d:+.1%} ±{h:.1%} p {p:.3f}")


def forward_bets() -> list[dict]:
    """The paper book's own bets, by the model's view recorded when each was posted (on time, from 2026-12-23). Rules retired on
    2026-12-29 stopped posting that day, so from then on their bets come from the replay (lab/IDEAS.md, written before any read)."""
    free = {r.id for r in RULES}
    bets = [{"rule": p.rule, "market": p.market, "side": p.side, "game_id": p.game_id, "date": p.date, "result": p.result,
             "price": p.price, "profit": p.profit, "edge": p.model_edge}
            for p in shadow.load() if p.rule in free and p.model_edge is not None and not p.late and p.result in ("W", "L", "P")]
    have, gone = {(b["game_id"], b["rule"]) for b in bets}, {r.id for r in RULES if r.status == "retired"}
    return bets + [b for b in samples()[1] if b["rule"] in gone and b["date"] >= "2026-12-29" and (b["game_id"], b["rule"]) not in have]


def forward() -> None:
    bets = forward_bets()
    print(f"FORWARD: {len(bets)} graded bets with the model's view recorded")
    for m in ("spread", "total"):
        show(f"all model-free {m}s", once([b for b in bets if b["market"] == m]))


def main() -> None:
    if "forward" in sys.argv[1:]:
        return forward()
    for name, bets in zip(("EXPLORE: the consensus close", "CONFIRM: 2026-2027, as the paper book bets"), samples()):
        print(f"\n{name}: {len(bets)} rule bets")
        tests = [("1 all model-free spreads", once([b for b in bets if b["market"] == "spread"])),
                 ("2 all model-free totals", once([b for b in bets if b["market"] == "total"]))]
        for t in tests:
            show(*t)
        print("  gap by whole days: " + "   ".join(f"{label}: {by_day(bs)}" for label, bs in tests))
        print("  by how far the model agrees (or disagrees)")
        for label, bs in tests:
            print(f"  {label}: " + "  ".join(f"{c:+d}+ {cell([b for b in bs if b['edge'] is not None and b['edge'] * (1 if c > 0 else -1) >= abs(c)])}" for c in (-3, -1, 1, 2, 3)))
        by = defaultdict(list)
        for b in bets:
            by[b["rule"]].append(b)
        print("  each rule alone")
        for r in RULES:
            show(r.id, by[r.id])


if __name__ == "__main__":
    main()
