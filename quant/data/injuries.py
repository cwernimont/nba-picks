"""Who is out, and when we first saw it: a log of changes to ESPN's NBA injury list.

ESPN shows only the current list, so what it said before a line moved is lost unless we keep it. Each
desk step (every 10 to 15 minutes in season) reads the list and appends one row per player whose
status, injury or expected return changed. Who sits explains three times as much of the open-to-close
spread move as our model does (lab/findings/2026-12-22-absences.md); this log is what will show how
long DraftKings takes to react. Read by the lab only: no projection or bet uses it.
"""
import csv
import json
from datetime import date
from pathlib import Path

from quant import config as C
from quant.data import gamelog, net
from quant.data import snapshots as slate

URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries"
FIELDS = ["seen_at", "player_id", "player", "team", "status", "injury", "returns", "reported_at"]
WATCHED = ("team", "status", "injury", "returns")


def path(season: int) -> Path:
    return C.DATA / "injuries" / f"{season}.csv"


def parse(payload: dict, known: set[str]) -> dict[str, dict]:
    """{player_id: row} for players of our teams. An entry without an id, status or team is skipped."""
    out = {}
    for t in payload.get("injuries") or []:
        team = t.get("displayName")
        if team not in known:
            continue
        for i in t.get("injuries") or []:
            a, d = i.get("athlete") or {}, i.get("details") or {}
            pid = str(a.get("id") or next((x["href"].split("/id/")[1].split("/")[0] for x in a.get("links") or []
                                           if "/id/" in (x.get("href") or "")), ""))
            if pid and i.get("status"):
                out[pid] = {"player_id": pid, "player": a.get("displayName", ""), "team": team, "status": i["status"],
                            "injury": d.get("type") or "", "returns": d.get("returnDate") or "", "reported_at": i.get("date") or ""}
    return out


def standing(season: int) -> dict[str, dict]:
    """Each player's last row in the log."""
    p = path(season)
    if not p.exists():
        return {}
    with p.open(encoding="utf-8", newline="") as f:
        return {r["player_id"]: r for r in csv.DictReader(f)}


def record(today: date, known: set[str]) -> int:
    """Append what changed since the last look; returns how many rows. A player who left the list gets a
    row with an empty status. A list that lost more than half its players at once is a bad answer from
    ESPN, not a day of miracles, and is not recorded."""
    season = gamelog.season_for(today)
    now, before = parse(json.loads(net.get(URL)), known), standing(season)
    listed = {k for k, r in before.items() if r["status"]}
    if len(now) < len(listed) / 2:
        raise ValueError(f"injury list has {len(now)} players, had {len(listed)}")
    at = slate.now()
    rows = [{"seen_at": at, **r} for k, r in now.items() if any(r[f] != before.get(k, {}).get(f) for f in WATCHED)]
    rows += [{**before[k], "seen_at": at, "status": "", "injury": "", "returns": "", "reported_at": ""} for k in sorted(listed - now.keys())]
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
