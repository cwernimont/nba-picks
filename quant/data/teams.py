"""The NBA team list (quant/data/teams.csv): our team name <-> ESPN team id, plus conference.

Only games between two teams on this list are rated, projected and bet. Columns:
`team` (our key: ESPN's display name), `espn_id`, `espn_name`, `abbr`, `conf` (East/West),
`div`. ESPN keeps a franchise's id through renames, so the game log stays continuous.
"""
import csv
from pathlib import Path


def load(path: Path) -> dict[str, str]:
    """ESPN team id -> our team name."""
    with path.open() as f:
        return {r["espn_id"]: r["team"] for r in csv.DictReader(f)}


def profiles(path: Path) -> dict[str, dict]:
    """Our team name -> {abbr, conf, div}."""
    with path.open() as f:
        return {r["team"]: {"abbr": r["abbr"], "conf": r["conf"], "div": r["div"]} for r in csv.DictReader(f)}
