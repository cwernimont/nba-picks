"""Who is out: does it explain the NBA line move? Pre-registered in lab/IDEAS.md.

ESPN's finished box scores list who sat, so what injury news is worth can be measured on 2026 and
2027 before any is collected. Seen = who sat in the team's last game before the opener posted.
Oracle = who sits in this game, known only afterwards: an upper bound, never a bet.

    python -m lab.studies.absences      # player boxes come from lab/fetched.py, a season to a file; only newer games are fetched
"""
import json
import random
import statistics as st
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from lab import fetched
from lab.studies import predicted_move as PM
from lab.studies.clv_value import boot, pct
from lab.studies.honest_opener import DK, eve
from quant.data import espn, gamelog, net

SEASONS = tuple(DK)
STATS = ["MIN", "PTS", "FG", "3PT", "FT", "REB", "AST", "TO", "STL", "BLK", "OREB", "DREB", "PF", "+/-"]  # a box line, in ESPN's order
REPLACEMENT, MIN_GAMES, MIN_MINUTES, LITTLE = .25, 3, 15.0, 3.0


def _fetch(gid: str):
    """{team: [[athlete id, name, starter, why he sat (None = he played, or ESPN gave no reason), box line in STATS order], ...]}"""
    try:
        teams = json.loads(net.get(espn.SUMMARY.format(id=gid)))["boxscore"]["players"]
        out = {}
        for t in teams:
            x = t["statistics"][0]
            if x["names"] != STATS:
                raise ValueError(f"box columns are {x['names']}")
            out[t["team"]["displayName"]] = [[a["athlete"]["id"], a["athlete"]["displayName"], bool(a.get("starter")),
                                              a.get("reason") if a.get("didNotPlay") else None, a.get("stats") or []] for a in x["athletes"]]
        if len(out) != 2:
            raise ValueError(f"{len(out)} teams")
        return gid, out
    except Exception as e:  # not saved, so it is tried again next run
        print(f"no player box for {gid}: {e}")
        return gid, None


def fetch(seasons=SEASONS) -> None:
    for s in seasons:
        have = fetched.load(f"players_{s}")
        todo = [r["game_id"] for r in gamelog.load(s) if r["game_id"] not in have]
        if todo:
            with ThreadPoolExecutor(8) as ex:
                have.update((g, p) for g, p in ex.map(_fetch, todo) if p)
            fetched.save(f"players_{s}", have)


def boxes(season: int) -> dict[str, dict[str, dict]]:
    """{game_id: {team: {player: (minutes, game score)}}}, played only."""
    fetch((season,))
    out = {}
    for gid, box in fetched.load(f"players_{season}").items():
        out[gid] = teams = {}
        for team, players in box.items():
            teams[team] = {}
            for pid, _, _, _, s in players:
                x = dict(zip(STATS, s))
                if not x or not x["MIN"].isdigit() or x["MIN"] == "0":
                    continue
                n = lambda k: float(x[k])  # noqa: E731
                (fg, fga), (ft, fta) = (map(float, x[k].split("-")) for k in ("FG", "FT"))
                teams[team][pid] = (n("MIN"), n("PTS") + .4 * fg - .7 * fga - .4 * (fta - ft) + .7 * n("OREB") + .3 * n("DREB")
                                    + n("STL") + .7 * n("AST") + .7 * n("BLK") - .4 * n("PF") - n("TO"))
    return out


def news(season: int) -> dict[str, dict[str, tuple[float, float]]]:
    """{game_id: {"h"|"a": (seen, oracle)}}: shortage minus the usual one, in Game Score points."""
    rows = sorted(gamelog.load(season), key=lambda r: (r["date"], r["game_id"]))
    B = boxes(season)
    games = defaultdict(list)                       # team -> [(date, {pid: ...})], in order
    log, home, out = defaultdict(list), {}, {}      # player -> [(minutes, score)]; player -> last team

    def value(pid):
        g = log[pid]
        m = sum(x for x, _ in g) / len(g)
        return max(0.0, sum(s for _, s in g) / len(g) - REPLACEMENT * m) if len(g) >= MIN_GAMES and m >= MIN_MINUTES else 0.0
    by_day = defaultdict(list)
    for r in rows:
        by_day[r["date"]].append(r)
    for day in sorted(by_day):
        for r in by_day[day]:
            x = {}
            for s, team in (("h", r["home"]), ("a", r["away"])):
                past = [g for g in games[team] if g[0] < day]
                now = B.get(r["game_id"], {}).get(team)
                known = [g for g in past if g[0] < eve(day)]
                if len(known) < 5 or not now:
                    continue
                roster = {p: v for p, t in home.items() if t == team and (v := value(p)) > 0}
                short = lambda played: sum(v for p, v in roster.items() if p not in played)  # noqa: E731
                usual = st.mean(short(g[1]) for g in known)
                x[s] = (short(known[-1][1]) - usual, short(now) - usual)
            if len(x) == 2:
                out[r["game_id"]] = x
        for r in by_day[day]:
            for team, played in B.get(r["game_id"], {}).items():
                games[team].append((day, played))
                for p, v in played.items():
                    log[p].append(v)
                    home[p] = team
    return out


def r2(X: np.ndarray, y: np.ndarray) -> tuple[float, np.ndarray]:
    X = np.column_stack([np.ones(len(y)), X])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    return 1 - ((y - X @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum(), b


def resampled(days: list[str], f, sims: int = 300) -> tuple[float, float, float]:
    """f(row indices), with a 95% range by whole days."""
    by = defaultdict(list)
    for i, d in enumerate(days):
        by[d].append(i)
    k, rng = list(by.values()), random.Random(1222)
    s = sorted(f([i for d in rng.choices(k, k=len(k)) for i in d]) for _ in range(sims))
    return f(range(len(days))), s[int(.025 * sims)], s[int(.975 * sims)]


def main() -> None:
    games, today = PM.games()
    N = {k: v for s in DK for k, v in news(s).items()}
    for which, i in (("seen", 0), ("oracle", 1)):
        for g in games:
            n = N.get(g["game_id"])
            g[which] = None if n is None else {"spread": n["a"][i] - n["h"][i], "total": -(n["h"][i] + n["a"][i])}
    have = [g for g in games if g["oracle"]]
    print(f"{len(have)} of {len(games)} games with news for both teams; size of one team's news: "
          f"seen {st.pstdev(N[g['game_id']]['h'][0] for g in have):.1f}, oracle {st.pstdev(N[g['game_id']]['h'][1] for g in have):.1f} Game Score points")
    fmt = lambda t: f"{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]"  # noqa: E731
    for market in PM.SIDES:
        rows = [(g, PM.inputs(g, market), PM.moved(g, market)) for g in have]
        rows = [r for r in rows if r[1] is not None and r[2] is not None]
        base, y, days = np.array([x for _, x, _ in rows]), np.array([m for *_, m in rows]), [g["date"] for g, *_ in rows]
        print(f"\n{market.upper()}S, {len(rows)} games. 1. SHARE OF THE MOVE EXPLAINED")
        print(f"  the predicted-move inputs alone     {r2(base, y)[0]:.3f}")
        for which in ("seen", "oracle"):
            z = np.array([g[which][market] for g, *_ in rows])
            add = lambda ix: r2(np.column_stack([base, z])[list(ix)], y[list(ix)])[0] - r2(base[list(ix)], y[list(ix)])[0]  # noqa: E731
            slope = lambda ix: r2(np.column_stack([base, z])[list(ix)], y[list(ix)])[1][-1]  # noqa: E731
            print(f"  {which:<8} adds {fmt(resampled(days, add))}   points of move per point of news {fmt(resampled(days, slope))}")
        side = lambda g: g["h_pts"] - g["a_pts"] if market == "spread" else g["h_pts"] + g["a_pts"]  # noqa: E731
        over = lambda g, w: side(g) + g[w]["home_spread"] if market == "spread" else side(g) - g[w]["total"]  # noqa: E731
        for w in ("open", "close"):
            res = np.array([over(g, w) for g, *_ in rows])
            for which in ("seen", "oracle"):
                z = np.array([[g[which][market]] for g, *_ in rows])
                print(f"  2. result minus the {w:<5} per point of {which:<7} news: {fmt(resampled(days, lambda ix: r2(z[list(ix)], res[list(ix)])[1][-1]))}")
    print("\n3. THE PREDICTED-MOVE MODEL WITH WHAT WAS SEEN (walk-forward; same games with and without)")
    for g in have:
        g["plain"] = g["gaps"]
    for label, on in (("without", False), ("with", True)):
        for g in have:
            g["gaps"] = {m: (*p, g["seen"][m]) if on else p for m, p in g["plain"].items()}
        for market in PM.SIDES:
            # the guardrail is about the model's gap, so news must not count toward it
            keep, PM.allowed = PM.allowed, lambda g, m: keep({**g, "gaps": g["plain"]}, m)
            P, _ = PM.predict(sorted(have, key=lambda g: (g["date"], g["game_id"])), market)
            PM.allowed = keep
            print(f"  {market} {label} seen news: correlation with the real move {np.corrcoef([p['toward'] for p in P], [p['move'] or 0 for p in P])[0, 1]:+.3f}")
            for cut in PM.CUTS:
                PM.line(f"  worth > {cut:.0%}" + ("  MAIN" if not cut else ""), [p for p in P if p["pred"] > cut])
    print("\n4. THE TOTALS RULES BY SEEN NEWS")
    by = {g["game_id"]: g for g in have}
    for rid, bs in today.items():
        bs = [b for b in bs if b["market"] == "total" and b["game_id"] in by and b["worth"] is not None]
        if not bs:
            continue
        little = lambda b: all(abs(N[b["game_id"]][s][0]) < LITTLE for s in "ha")  # noqa: E731
        for name, part in (("little news", [b for b in bs if little(b)]), ("the rest", [b for b in bs if not little(b)])):
            print(f"  {rid:<24}{name:<12}{len(part):>4}  worth {pct(boot(part, lambda b: b['worth']))}  real {pct(boot(part, lambda b: b['profit']))}")


if __name__ == "__main__":
    main()
