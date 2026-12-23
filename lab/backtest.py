"""Walk-forward game table: every logged NBA game with what was knowable that morning.

For each season and game day, rate every team from the games before that day (our live
ratings engine, `quant.data.ratings.compute`, with the season's prior built the way
`python -m quant prior` builds it), then record per game:

  ratings   both teams' AdjO / AdjD / pace and games played that morning
  eff       the efficiency projection (`quant.model.core.project`): margin and total
  rest      days since each team's previous game (0 = back-to-back), games in the last 4 / 6 days
  form      each team's season-to-date ATS record and last-5 net rating vs its season
  lines     the logged open and close (home spread, total, prices) and the line_flag; blank where ESPN
            kept only another site's model (395 games of 2019: numberFire), which nobody could bet
  result    margin and total

    from lab.backtest import table
    rows = table(range(2016, 2028))                 # cached in lab/out/table_<settings>.pkl
    rows = table(range(2017, 2026), hca=0.007)      # any ratings / home-court setting

Settings that the ratings use (RECENCY, PRIOR_GAMES, PRIOR_REGRESS, HCA_EFF) can be overridden
per call, which is how `lab.studies.ratings_backtest` grids them. Seasons run in parallel.
Standard library only.
"""
import hashlib
import json
import pickle
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path

from quant import config as C
from quant.data import gamelog, ratings as rt
from quant.data.ratings import League, Rating
from quant.model.core import project

OUT = Path(__file__).parent / "out"
MODEL_SITES = ("numberfire", "teamrankings")
KNOBS = ("RECENCY", "RECENCY_TEMPO", "PRIOR_GAMES", "PRIOR_REGRESS", "HCA_EFF")


@contextmanager
def settings(**kw):
    """Temporarily override config knobs (lower-case names: recency=, prior_games=, hca=...)."""
    names = {"hca": "HCA_EFF", "recency": "RECENCY", "recency_tempo": "RECENCY_TEMPO",
             "prior_games": "PRIOR_GAMES", "prior_regress": "PRIOR_REGRESS"}
    old = {}
    try:
        for k, v in kw.items():
            key = names[k]
            old[key] = getattr(C, key)
            setattr(C, key, tuple(v) if isinstance(v, list) else v)
        if "recency" in kw and "recency_tempo" not in kw:
            old.setdefault("RECENCY_TEMPO", C.RECENCY_TEMPO)
            C.RECENCY_TEMPO = C.RECENCY
        yield
    finally:
        for k, v in old.items():
            setattr(C, k, v)


def prior_for(season: int, rows_by_season: dict[int, list[dict]]) -> dict:
    """The season's preseason prior, built like `python -m quant prior`: last season's data-only
    final, pulled PRIOR_REGRESS toward average. {} for the first logged season."""
    last = rows_by_season.get(season - 1)
    if not last:
        return {}
    end = gamelog.season_days(season - 1)[1]
    final = rt.compute(last, end + timedelta(days=1), {})
    if len(final) < 30:  # last season has no usable box scores (2018) or misses a team
        return {}
    return {p["team"]: {k: p[k] for k in ("conf", "adjoe", "adjde", "adjt")} for p in rt.make_prior(final)}


def _rest(history: dict[str, list[str]], team: str, day: str) -> dict:
    played = history.get(team, [])
    if not played:
        return {"rest": None, "g4": 0, "g6": 0}
    d = date.fromisoformat(day)
    days = [(d - date.fromisoformat(x)).days for x in played]
    return {"rest": min(days) - 1, "g4": sum(x <= 3 for x in days), "g6": sum(x <= 5 for x in days)}


def market_lines(r: dict) -> dict:
    """The game-log row, its lines blanked when they are numberFire's or TeamRankings' projections (ncaab-picks#88)."""
    return {**r, **dict.fromkeys(k for k in gamelog.LINES if k in r)} if r.get("book") in MODEL_SITES else r


def season_rows(season: int, rows_by_season: dict[int, list[dict]], knobs: dict) -> list[dict]:
    with settings(**knobs):
        rows = sorted(map(market_lines, rows_by_season[season]), key=lambda r: (r["date"], r["game_id"]))
        prior = prior_for(season, rows_by_season)
        out, warm = [], None
        history = defaultdict(list)       # team -> dates played
        ats = defaultdict(list)           # team -> covers vs the close (+1/-1)
        nets = defaultdict(list)          # team -> per-game net rating
        days = sorted({r["date"] for r in rows})
        lg = None
        by_day = defaultdict(list)
        for r in rows:
            by_day[r["date"]].append(r)
        for day in days:
            prof = rt.compute(rows, date.fromisoformat(day), prior, warm=warm)
            warm = prof or warm
            if prof and len(prof) >= 30:
                lg = League(eff=sum(p["adjoe"] for p in prof.values()) / len(prof),
                            tempo=sum(p["adjt"] for p in prof.values()) / len(prof))
            for r in by_day[day]:
                h, a = (prof or {}).get(r["home"]), (prof or {}).get(r["away"])
                g = {k: r[k] for k in ("date", "game_id", "home", "away", "neutral", "season_type", "periods",
                                       "book", "open_spread", "close_spread", "open_total", "close_total",
                                       "open_home_price", "open_away_price", "close_home_price",
                                       "close_away_price", "open_over_price", "open_under_price",
                                       "close_over_price", "close_under_price", "line_flag",
                                       "home_conf", "away_conf")}
                g["season"] = season
                g["margin"], g["total"] = r["h_pts"] - r["a_pts"], r["h_pts"] + r["a_pts"]
                for side, team in (("h", r["home"]), ("a", r["away"])):
                    g.update({f"{side}_{k}": v for k, v in _rest(history, team, day).items()})
                    cv = ats[team]
                    g[f"{side}_ats"] = sum(x > 0 for x in cv) / len(cv) if len(cv) >= 5 else None
                    n = nets[team]
                    g[f"{side}_form5"] = (sum(n[-5:]) / 5 - sum(n) / len(n)) if len(n) >= 10 else None
                if h and a and lg:
                    p = project(Rating(**{k: h[k] for k in Rating.__dataclass_fields__}),
                                Rating(**{k: a[k] for k in Rating.__dataclass_fields__}), lg, r["neutral"])
                    g.update(eff_margin=p.margin, eff_total=p.total, eff_poss=p.poss,
                             h_adjoe=h["adjoe"], h_adjde=h["adjde"], h_adjt=h["adjt"], h_g=h["games"],
                             a_adjoe=a["adjoe"], a_adjde=a["adjde"], a_adjt=a["adjt"], a_g=a["games"],
                             lg_eff=lg.eff, lg_tempo=lg.tempo)
                out.append(g)
            for r in by_day[day]:  # after the day: what tomorrow's morning knows
                poss = (rt.possessions(r, "h") + rt.possessions(r, "a")) / 2 if gamelog.has_box(r) else None
                for team, sign in ((r["home"], 1), (r["away"], -1)):
                    history[team].append(day)
                    if poss:
                        nets[team].append(sign * 100 * (r["h_pts"] - r["a_pts"]) / poss)
                    if r["close_spread"] is not None and not (r["line_flag"] or "").count("close_"):
                        c = sign * (r["h_pts"] - r["a_pts"] + r["close_spread"])
                        if c:
                            ats[team].append(c)
        return out


def _key(seasons, knobs) -> str:
    base = {k: getattr(C, k) for k in KNOBS}
    blob = json.dumps({"seasons": list(seasons), "knobs": knobs, "base": base, "lines": "markets only"}, sort_keys=True, default=list)
    return hashlib.sha1(blob.encode()).hexdigest()[:10]


def table(seasons, cache: bool = True, workers: int = 4, **knobs) -> list[dict]:
    """Every game of `seasons` with its morning view (see the module docstring)."""
    seasons = list(seasons)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"table_{_key(seasons, knobs)}.pkl"
    if cache and path.exists():
        return pickle.loads(path.read_bytes())
    need = sorted(set(seasons) | {s - 1 for s in seasons})
    by_season = {s: gamelog.load(s) for s in need}
    by_season = {s: v for s, v in by_season.items() if v}
    todo = [s for s in seasons if s in by_season]
    with ProcessPoolExecutor(min(workers, len(todo) or 1)) as pool:
        parts = list(pool.map(season_rows, todo, [by_season] * len(todo), [knobs] * len(todo)))
    rows = [r for p in parts for r in p]
    if cache:
        path.write_bytes(pickle.dumps(rows))
    return rows


def close_ok(r: dict) -> bool:
    return r["close_spread"] is not None and r.get("book") not in MODEL_SITES and "close_" not in (r["line_flag"] or "")


def open_ok(r: dict) -> bool:
    f = r["line_flag"] or ""
    return r["open_spread"] is not None and "open_side" not in f and "open_flip" not in f
