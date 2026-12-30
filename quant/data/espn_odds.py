"""ESPN's own chance that the home team wins, before tip-off: a log of each game's number and its changes.

ESPN drops the number from a game's page at tip-off, and the first win probability of the game itself doesn't match what
the page said that morning (1.1, 2.7 and 4.7 points off in the three games checked, issue #84), so it can't be looked up later. Each full run
reads it for games not yet started, today's and the days we record lines for, and appends one row per game whose
number changed. Read by the lab only: no projection or bet uses it.
"""
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from quant import config as C
from quant.data import espn, net
from quant.data import snapshots as slate

FIELDS = ["seen_at", "game_id", "tipoff", "home", "away", "home_win"]


def path(season: int) -> Path:
    return C.DATA / "espn_odds" / f"{season}.csv"


def parse(payload: dict, home_id: str, away_id: str) -> float | None:
    """The chance, in percent, of the team we call home; None when ESPN shows none. Read by team id, not by its
    home and away, which ESPN can swap at a neutral site."""
    p = payload.get("predictor") or {}
    by_id = {str(t.get("id")): t.get("gameProjection") for t in (p.get("homeTeam") or {}, p.get("awayTeam") or {})}
    if set(by_id) != {home_id, away_id}:
        return None
    try:
        win = float(by_id[home_id])
    except (TypeError, ValueError):
        return None
    return win if 0 < win < 100 else None


def standing(season: int) -> dict[str, dict]:
    """Each game's last row in the log."""
    p = path(season)
    if not p.exists():
        return {}
    with p.open(encoding="utf-8", newline="") as f:
        return {r["game_id"]: r for r in csv.DictReader(f)}


def record(season: int, games: list[espn.Game], cross: dict[str, str]) -> int:
    """Append what is new for `games` that haven't started; returns how many rows. One game's page failing skips that game."""
    before = standing(season)
    todo = [g for g in games if g.state == "pre" and g.status == "STATUS_SCHEDULED" and slate._ts(g.tipoff) > slate._ts(slate.now()) and g.home_id in cross and g.away_id in cross]

    def read(g):
        try:
            return parse(json.loads(net.get(espn.SUMMARY.format(id=g.id), retries=1, timeout=10)), g.home_id, g.away_id)
        except Exception:
            return None

    with ThreadPoolExecutor(C.FETCH_WORKERS) as pool:
        wins = list(pool.map(read, todo))
    if todo and not any(wins):
        raise ValueError(f"no pregame number for any of {len(todo)} games")
    at, rows = slate.now(), []
    for g, win in zip(todo, wins):
        home, away, was = cross[g.home_id], cross[g.away_id], before.get(g.id)
        # Read before tip-off, but a slow answer can land after it.
        if win is None or slate._ts(g.tipoff) <= slate._ts(at) or (was and (was["home"], float(was["home_win"])) == (home, win)):
            continue
        rows.append({"seen_at": at, "game_id": g.id, "tipoff": g.tipoff, "home": home, "away": away, "home_win": win})
    if rows:
        p = path(season)
        p.parent.mkdir(parents=True, exist_ok=True)
        new = not p.exists()
        with p.open("a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
            if new:
                w.writeheader()
            w.writerows(rows)
    return len(rows)
