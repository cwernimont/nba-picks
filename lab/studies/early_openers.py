"""Does the replay count openers posted weeks before the game? Registered in lab/IDEAS.md (#53).

The replay bets DraftKings' opener with evening-before information. NBA Cup nights, Christmas and opening nights look
like games whose number went up long before that. Which games are early is read from the schedule, never from the move.
Write-up: lab/findings/2026-12-25-early-openers.md.

    python -m lab.studies.early_openers
"""
import json
import statistics as st
from concurrent.futures import ProcessPoolExecutor

from lab.studies.clv_value import boot, pct
from quant import config as C
from quant.betting import shadow
from quant.data import gamelog, net

URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={}&limit=100"


def cup_games(days: list[str]) -> set[str]:
    """Game ids ESPN tags "NBA Cup" on these days, kept in lab/out so a second run asks nothing."""
    path = C.ROOT / "lab" / "out" / "nba_cup.json"
    held = json.loads(path.read_text()) if path.exists() else {}
    for d in days:
        if d not in held:
            events = json.loads(net.get(URL.format(d.replace("-", ""))))["events"]
            held[d] = [e["id"] for e in events if any("NBA Cup" in (n.get("headline") or "") for n in e["competitions"][0].get("notes") or [])]
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(held))
    return {g for ids in held.values() for g in ids}


def main() -> None:
    from lab import backtest as BT
    from lab.studies import honest_opener as HO, luck_factors as LF, shadow_replay as SR
    from lab.studies.model_edge import fit
    rows = BT.table(SR.SEASONS)
    params = {s: fit([r for r in rows if r["season"] < s]) for s in HO.DK}
    with ProcessPoolExecutor(2) as pool:
        late = {k: v for part in pool.map(HO.evening_proj, HO.DK) for k, v in part.items()}
    dk = [r for r in rows if r["season"] in HO.DK and (r["open_total"] is not None or r["open_spread"] is not None)]
    # the Cup runs from the end of October to mid-December
    cup = cup_games(sorted({r["date"] for r in dk if r["date"][5:7] in ("10", "11", "12")}))
    opening = {d for s in HO.DK for d in sorted({r["date"] for r in gamelog.load(s)})[:2]}
    kind = lambda r: "Cup" if r["game_id"] in cup else "Christmas" if r["date"][5:] == "12-25" else "opening nights" if r["date"] in opening else None  # noqa: E731
    early = {r["game_id"]: kind(r) for r in dk if kind(r)}
    print(f"{len(dk)} games with a DraftKings opener, {min(r['date'] for r in dk)} to {max(r['date'] for r in dk)}; early by the schedule: "
          + ", ".join(f"{k} {sum(v == k for v in early.values())}" for k in ("Cup", "Christmas", "opening nights")))

    print("\n1. AVERAGE SIZE OF THE OPEN-TO-CLOSE MOVE, points")
    for key, ok in (("spread", BT.open_ok), ("total", lambda r: "open_total" not in (r["line_flag"] or ""))):
        moved = [{"date": r["date"], "early": r["game_id"] in early, "m": abs(r[f"close_{key}"] - r[f"open_{key}"])}
                 for r in dk if r[f"open_{key}"] is not None and r[f"close_{key}"] is not None and ok(r)]
        for name, flag in (("early", True), ("the rest", False)):
            b = [r for r in moved if r["early"] is flag]
            m, lo, hi = boot(b, lambda r: r["m"])
            print(f"  {key + ', ' + name:<20}{len(b):>5}  {m:.2f} [{lo:.2f}, {hi:.2f}]")

    print("\n2. EVERY OPENER RULE, evening information, all games against without the early ones")
    rules = [r for r in shadow.RULES if r.entry == "open"]
    bets = HO.bets(rows, params, late, rules, "evening", luck=LF.evening_totals())
    for r in rules:
        b = [x for x in bets[r.id] if x["worth"] is not None]
        if not b:
            print(f"  {r.id} ({r.status}): no replay bets")
            continue
        for name, part in (("all", b), ("without early", [x for x in b if x["game_id"] not in early]), ("early only", [x for x in b if x["game_id"] in early])):
            if len(part) < 2:
                continue
            w, l = (sum(x["result"] == k for x in part) for k in "WL")
            print(f"  {r.id + ' (' + r.status + ')':<38}{name:<15}{len(part):>5}  {w / max(1, w + l):.1%}  move {st.mean(x['clv'] for x in part):+.2f}  "
                  f"expected {pct(boot(part, lambda x: x['worth']))}  real {pct(boot(part, lambda x: x['profit']))}")


if __name__ == "__main__":
    main()
