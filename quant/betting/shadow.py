"""The shadow book: paper trades for every lead R&D has found, run live while real picks are paused.

Each rule is data: an id, a market, an entry point and a predicate over one game (the
line at entry, the book's open, our calibrated model, and both teams' context built
only from games before game day). Every run posts a 1-unit paper pick at the actual
DraftKings price when a rule fires and its entry line exists, locks it, then grades it
like a real pick and records the closing line and CLV. It runs even with PICKS_PAUSED.

Entry points:
  open     the first line we observed (snapshot `lines.first`), bet in the pass that sees it: usually
           the evening before, from `quant lines`, with the ratings we had then. Nothing posts once
           that quote is OPEN_POST_MINUTES old or has moved (`standing`). A rule with `open_only`
           posts only when it still is the book's opener (`lines.open`). Replay: DraftKings' open
           with evening-before information (lab/studies/honest_opener.py).
  first    the line on the board at the day's first full run (10:07 ET), what you get by looking in
           the morning; in the replay, a point half-way from the open to the close
  pregame  the line on the board within PREGAME_MINUTES of tip; in the replay, the close
  close    the last line we can see before tip (in practice the same run as pregame); replay: the close

Every pick also records how far the line had moved against its side since the book's
open (`move`) and whether the #5 guard would have vetoed it (`vetoed`); vetoed picks are
still posted, so the guard can be measured rule by rule instead of assumed.

The ledger (`data/shadow.csv`, store branch) is append-only like picks.csv: once posted,
only result, scores, profit and the close change. `report()` is the dashboard's view
(docs/CONTRACTS.md, `site/data/shadow.json`). Standard library only.
"""
import csv
import json
import math
import statistics as st
from collections import defaultdict
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime, timedelta
from typing import Callable
from zoneinfo import ZoneInfo

from quant import config as C
from quant.betting import ledger, markets
from quant.data import espn, gamelog
from quant.data import snapshots as slate

# --- team context: what each team had done before game day -----------------------

def _poss(r: dict, s: str) -> float:
    from quant.data.ratings import possessions
    return possessions(r, s)


class Teams:
    """Running season-to-date state per team, fed from the game log in date order.

    The numbers match lab/features.py (same definitions), so rules found there mean the
    same thing here. A team needs 3 games before it has any context."""

    BOX = ("pts", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "ast")

    def __init__(self):
        self.games: dict[str, list[dict]] = defaultdict(list)
        self.scheduled: dict[str, str] = {}  # live: each team's last scheduled date, tonight's games included
        self.tot: dict[str, dict] = defaultdict(lambda: defaultdict(float))
        self.conf: dict[str, str] = {}

    def add(self, r: dict) -> None:
        margin, total = r["h_pts"] - r["a_pts"], r["h_pts"] + r["a_pts"]
        cs, ct = r["close_spread"], r["close_total"]
        cover = margin + cs if cs is not None and "close_" not in (r.get("line_flag") or "") else None
        over = total - ct if ct is not None else None
        box = r.get("h_fga") is not None  # False on a score-only row: it still counts for rest and ATS
        poss = (_poss(r, "h") + _poss(r, "a")) / 2 if box else None
        venue = 0 if r["neutral"] else 1
        for s, o, v, m, cv in (("h", "a", venue, margin, cover), ("a", "h", -venue, -margin,
                                                                  -cover if cover is not None else None)):
            team = r["home" if s == "h" else "away"]
            pts, opp = r[f"{s}_pts"], r[f"{o}_pts"]
            self.conf[team] = r[f"{'home' if s == 'h' else 'away'}_conf"] or ""
            chaos = sum(r.get(f"{s}_{k}") or 0 for k in ("stl", "blk", "pf", "tech")) if box else None
            self.games[team].append({"date": r["date"], "venue": v, "cover": cv, "over": over, "poss": poss,
                                     "em": 100 * (pts - opp) / poss if poss else None, "chaos": chaos})
            if not box:
                continue
            t = self.tot[team]
            t["g_box"] += 1
            for k in self.BOX:
                t[k] += r[f"{s}_{k}"]
            t["opp_fta"] += r[f"{o}_fta"]
            t["opp_fga"] += r[f"{o}_fga"]
            ot = r.get(f"{o}_tech")
            if ot is not None:
                t["opp_tech"] += ot
                t["n_opp_tech"] += 1

    def context(self, team: str) -> dict:
        gs = self.games.get(team) or []
        if len(gs) < 3:
            return {}
        t, n = self.tot[team], len(gs)
        pct = lambda a, b: 100 * t[a] / t[b] if t[b] else None
        covers = [g["cover"] for g in gs if g["cover"] is not None]
        overs = [g["over"] for g in gs if g["over"] is not None]
        ats = 0
        for c in reversed(covers):
            w = 1 if c > 0 else -1 if c < 0 else 0
            if w == 0 or (ats and (ats > 0) != (w > 0)):
                break
            ats += w
        ems = [g["em"] for g in gs if g["em"] is not None]
        stand = next((i for i, g in enumerate(reversed(gs)) if g["venue"] != 1), n)
        # last game's possessions vs the mean of the team's earlier games (needs 4+ games)
        earlier = [g["poss"] for g in gs[:-1] if g["poss"] is not None]
        pace_dev = gs[-1]["poss"] - st.mean(earlier) if n >= 4 and earlier and gs[-1]["poss"] is not None else None
        chaos = [g["chaos"] for g in gs if g["chaos"] is not None]
        return {
            "g": n, "ats_streak": ats,
            "ats_rate": sum(c > 0 for c in covers) / len(covers) if covers else None,
            "cover_avg": st.mean(covers) if covers else None,
            "over_avg": st.mean(overs) if overs else None,
            "ou_rate": sum(o > 0 for o in overs) / len(overs) if overs else None,
            "home_stand": stand, "form5_em": st.mean(ems[-5:]) - st.mean(ems) if ems else None,
            "tpr_o": pct("tpa", "fga"), "tp_o": pct("tpm", "tpa"), "ft_o": pct("ftm", "fta"),
            "ast_o": pct("ast", "fgm"), "ftr_d": pct("opp_fta", "opp_fga"), "ppg": t["pts"] / t["g_box"] if t["g_box"] else None,
            "opp_tech": t["opp_tech"] / t["n_opp_tech"] if t["n_opp_tech"] else None,
            "chaos": st.mean(chaos) if chaos else None,
            "last_pace_dev": pace_dev, "last_date": max(gs[-1]["date"], self.scheduled.get(team, "")),
        }


def season_teams(season: int, before: str) -> Teams:
    """Context for a live day: every logged game of the season before `before` (YYYY-MM-DD)."""
    T = Teams()
    for r in sorted(gamelog.load(season), key=lambda r: (r["date"], r["game_id"])):
        if r["date"] < before:
            T.add(r)
    T.scheduled = slate.scheduled(date.fromisoformat(before))
    return T


# --- the game a rule sees ---------------------------------------------------------

def view(*, day: str, game_id: str, home: str, away: str, neutral: bool, entry: dict, opened: dict,
         m: float | None, t: float | None, h: dict, a: dict, h_conf: str, a_conf: str,
         rubric: dict | None = None, minor_post: bool = False, season_type: int | None = None, t_luck: float | None = None,
         t_now: float | None = None) -> dict:
    """One game as every rule sees it, live or in the replay.

    entry / opened: {home_spread, home_price, away_price, total, over_price, under_price}
    (opened = the book's opening line, for moves). m, t: calibrated model margin and total.
    rubric: {"home"|"away": {"score", "rank", "games"}} from that morning's team profiles.
    minor_post: an NIT/CBI/CIT-type game (the Model's `proj.minor_post`); no rule bets those.
    t_luck: the edge total with 3-point luck taken out of both teams' ratings (`proj.luck_total`).
    t_now: the live edge total, where `t` is still the one the older paper rules were tested on (`proj.old_total`)."""
    return {"date": day, "month": int(day[5:7]), "game_id": game_id, "home": home, "away": away,
            "neutral": bool(neutral), "line": entry, "open": opened, "m": m, "t": t, "h": h, "a": a,
            "h_conf": h_conf, "a_conf": a_conf, "rubric": rubric or {}, "minor_post": bool(minor_post),
            "season_type": season_type, "t_luck": t_luck, "t_now": t_now}


def side_line(line: dict, market: str, side: str) -> float | None:
    if market == "total":
        return line.get("total")
    hs = line.get("home_spread")
    return None if hs is None else hs if side == "home" else -hs


def side_price(line: dict, side: str) -> int | None:
    return line.get(f"{side}_price")


def dog(g: dict) -> str | None:
    hs = g["line"].get("home_spread")
    return None if not hs else "home" if hs > 0 else "away"


def model_side(g: dict, market: str) -> tuple[str | None, float]:
    """The model's side at the entry line and its gap in points."""
    if market == "spread":
        hs = g["line"].get("home_spread")
        if hs is None or g["m"] is None:
            return None, 0.0
        e = g["m"] + hs
        return ("home" if e > 0 else "away"), abs(e)
    tot = g["line"].get("total")
    if tot is None or g["t"] is None:
        return None, 0.0
    e = g["t"] - tot
    return ("over" if e > 0 else "under"), abs(e)


def move_against(g: dict, market: str, side: str) -> float | None:
    """Points the market moved away from `side` between the book's open and our entry
    (positive = against us: more points for us now because the money went the other way)."""
    now, then = side_line(g["line"], market, side), side_line(g["open"], market, side)
    if now is None or then is None:
        return None
    if market == "total" and side == "over":
        return then - now
    return now - then


def vetoed(move: float | None, market: str) -> bool:
    """The #5 guard: did the line move hard against us since the open?"""
    return move is not None and move >= C.SHADOW_VETO_MOVE[market]


# --- the rules --------------------------------------------------------------------

def _ctx(g, side, k):
    return (g["h"] if side == "h" else g["a"]).get(k)


def _z(x, mu_sd):
    return None if x is None else (x - mu_sd[0]) / mu_sd[1]


def _zprod(a, b):
    return None if a is None or b is None else a * b


def _d(g, k):
    h, a = g["h"].get(k), g["a"].get(k)
    return None if h is None or a is None else h - a


def _s(g, k):
    h, a = g["h"].get(k), g["a"].get(k)
    return None if h is None or a is None else h + a


def _days_since(g, side):
    last = (g["h"] if side == "h" else g["a"]).get("last_date")
    return None if not last else (date.fromisoformat(g["date"]) - date.fromisoformat(last)).days


def rest(g, side) -> int | None:
    """Days off before this game (0 = second night of a back-to-back), None before a team's 3rd game."""
    d = _days_since(g, side)
    return None if d is None else d - 1


def _lopsided(g):
    ph, pa = g["line"].get("home_price"), g["line"].get("away_price")
    if ph is None or pa is None or g["line"].get("home_spread") is None:
        return None
    if ph <= -120 and pa >= -105:
        return "home"
    if pa <= -120 and ph >= -105:
        return "away"
    return None


def _ats_skid_dog(g):
    side = dog(g)
    if side is None:
        return None
    s = _ctx(g, side[0], "ats_streak")
    return side if s is not None and s <= -4 else None


def _when(cond, side):
    def pick(g):
        try:
            return side if cond(g) else None
        except TypeError:  # a missing number (None) never fires
            return None
    return pick


def _total_known(g):
    return g["line"].get("total") is not None


def _edge(market, gap):
    """The model's side at the entry line when the gap is `gap`+ and inside the desk's guardrails
    (MAX_RAW_EDGE; spreads also |spread| <= MAX_ABS_SPREAD)."""
    def pick(g):
        s, e = model_side(g, market)
        if s is None or e < gap or e > C.MAX_RAW_EDGE[market]:
            return None
        if market == "spread" and abs(g["line"]["home_spread"]) > C.MAX_ABS_SPREAD:
            return None
        return s
    return pick


def _luck_total(gap):
    """`_edge` on the luck-adjusted total."""
    f = _edge("total", gap)
    return lambda g: f({**g, "t": g["t_luck"]})


# Predicts how far a total will move from the opener, in points: our total's gap to the opener, what 3-point luck takes off
# the old total (each with how much more it counts from January to June), DraftKings' price lean and the opener itself. Frozen
# for its forward test (`python -m lab.studies.total_move_fit`); a refit is a new rule id.
COUNTS_FROM = "2026-12-24"  # the fit saw openers through 2026-12-22
MOVE_TOTAL = {"const": -8.64287, "lean": 25.58262, "line": 0.0355, "gap": (0.31191, -0.00474), "luck": (0.12352, 0.09467)}


def _best_total(g):
    """(better side, what it is worth a unit after the cut) if the total closes where MOVE_TOTAL predicts."""
    n, over, under = (g["line"].get(k) for k in ("total", "over_price", "under_price"))
    if g["date"] < COUNTS_FROM or None in (n, g["t"], g["t_luck"], g["t_now"]) or abs(g["t_now"] - n) > C.MAX_RAW_EDGE["total"]:
        return None
    k, late = MOVE_TOTAL, g["month"] <= 6
    move = k["const"] + n * k["line"] + ((markets.implied(over) - markets.implied(under)) * k["lean"] if over and under else 0.0)
    move += sum(v * (k[f][0] + late * k[f][1]) for f, v in (("gap", g["t_now"] - n), ("luck", g["t_luck"] - g["t"])))
    worth = {s: markets.value_at_close("total", s, n, side_price(g["line"], s) or C.DEFAULT_PRICE, n + move, C.DEFAULT_PRICE) for s in ("over", "under")}
    best = max(worth, key=worth.get)
    return best, worth[best]


def _predicted_total(g):
    """The side worth anything at all after the cut if the total closes where MOVE_TOTAL predicts."""
    found = _best_total(g)
    return found[0] if found and found[1] > 0 else None


_predicted_total.best = _best_total  # what the bet is worth goes in the ledger (`predicted`)


def _b2b_fade(g):
    """One team on the second night of a back-to-back, the other with 2+ days off: back the rested side."""
    if g["line"].get("home_spread") is None:
        return None
    hr, ar = rest(g, "h"), rest(g, "a")
    if hr is None or ar is None:
        return None
    if hr == 0 and ar >= 2:
        return "away"
    if ar == 0 and hr >= 2:
        return "home"
    return None


def _both_b2b_over(g):
    return "over" if _total_known(g) and rest(g, "h") == 0 and rest(g, "a") == 0 else None


def _home_dog(g):
    hs = g["line"].get("home_spread")
    return "home" if hs is not None and hs >= 1 else None


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    market: str        # spread | total
    entry: str         # open | pregame | close
    pick: Callable     # view -> side | None
    source: str        # findings file
    explore: str       # seasons it was found on: replay seasons after these are its holdout
    # watch | candidate | live. Declared candidate = met the replay bar on a clean holdout
    # (the NCAAB desk's lab/findings/2026-12-19-shadow-book.md; QUANT.md, "The road to real money"); live only by a PR. Forward results can raise
    # watch to candidate in report(), never to live.
    # retired = hundreds of replay bets say it doesn't pay: posts nothing new, its record stays on the board (lab/findings/2026-12-29-confidence.md).
    status: str = "watch"
    # What backs it: "replay" (a replay holdout), "walk-forward" (R&D's walk-forward grade), or
    # "forward-only" (every replay number is its own fit season or the season that picked it, so
    # only forward shadow bets count; QUANT.md).
    evidence: str = "replay"
    open_only: bool = False  # entry "open" only when our first line is still the book's opener
    # How far an opener bet may slip and still be worth taking in every replay season: (points, cents on
    # the price), one or the other. (0, 0): only the number and price posted. Told in phone alerts.
    slip: tuple[float, int] = (0.0, 0)


RESEARCH = "lab/findings/2026-12-20-shadow-book.md"
LUCK = "lab/findings/2026-12-22-luck-totals.md"
REPEAT = "lab/findings/2026-12-23-repeat-moves.md"
RAW = {"spread_scale": 1.0, "total_scale": 1.0}
EDGE_GAP = {"spread": 3.0, "total": 5.0}  # the model rules' minimum gap (set a priori from the NCAAB desk)  # the raw projection, as `calibrated` reads it

# Hypotheses, not findings. Each starts on watch; lab.studies.shadow_replay grades it on every logged
# season (consensus closes 2019-2023, DraftKings opens and closes 2026-2027) and a rule becomes a
# candidate only by clearing the replay bar on seasons it was not chosen on (RESEARCH), then the
# forward bar (SHADOW_PROMOTE). Live only by the owner's PR (LIVE_RULES).
RULES = [
    # the edge projection at our first line ("open" posts only while it is still DraftKings' opener)
    Rule("edge-spread-open", "Edge model's spread side at the opener, gap 3+", "spread", "open", _edge("spread", EDGE_GAP["spread"]),
         RESEARCH, "2019-2023", evidence="walk-forward", open_only=True, status="retired"),
    # walk-forward on 2026-27 DraftKings openers with evening information, 53.8% (n=279), +2.6%, CLV +0.47 [+0.13, +0.80]. A
    # candidate until 2026-12-22: that move is worth -2.8% [-4.1%, -1.3%] after the cut (lab/findings/2026-12-22-clv-value.md).
    # On the ratings of 2026-12-23 it is +1.1% [-0.5%, +2.6%] on 261 (lab/findings/2026-12-23-site-lines.md): still short of zero.
    Rule("edge-total-open", "Edge model's total side at the opener, gap 5+", "total", "open", _edge("total", EDGE_GAP["total"]),
         RESEARCH, "2019-2023", evidence="walk-forward", open_only=True),
    # walk-forward, evening information, 2026-27 openers: 55.4% (n=316), +5.7% +-10.6%, CLV +0.62 [+0.31, +0.94]
    Rule("edge-luck-total-open", "Total side at the opener with 3-point luck taken out of both teams' ratings, gap 5+",
         "total", "open", _luck_total(EDGE_GAP["total"]), LUCK, "2019-2023", evidence="walk-forward", open_only=True),
    Rule("predicted-move-total-open", "Total we expect to move by more than the cut", "total", "open", _predicted_total, REPEAT, "2026-2027",
         evidence="forward-only", open_only=True),
    Rule("edge-spread-first", "Edge model's spread side at the morning line, gap 3+", "spread", "first",
         _edge("spread", EDGE_GAP["spread"]), RESEARCH, "2019-2023", evidence="walk-forward", status="retired"),
    Rule("edge-total-first", "Edge model's total side at the morning line, gap 5+", "total", "first",
         _edge("total", EDGE_GAP["total"]), RESEARCH, "2019-2023", evidence="walk-forward", status="retired"),
    # schedule
    Rule("b2b-fade-open", "Back-to-back vs a team with 2+ days off: back the rested side at the opener",
         "spread", "open", _b2b_fade, RESEARCH, "2019-2023"),
    # The under was the hypothesis and lost in 5 of 7 seasons (45.0%, n=317): the market seems to
    # mark these totals down too far. The over is that same finding, so only forward bets count.
    Rule("both-b2b-over", "Both teams on the second night of a back-to-back: over", "total", "pregame",
         _both_b2b_over, RESEARCH, "2019-2027", evidence="forward-only"),
    # line shapes (the NCAAB desk's leads, re-tested on NBA lines)
    Rule("dog-10-open", "Underdog of 10+ at the opener", "spread", "open",
         lambda g: dog(g) if abs(g["line"].get("home_spread") or 0) >= 10 else None, RESEARCH, "2019-2023", status="retired"),
    Rule("home-dog-open", "Home underdog at the opener", "spread", "open", _home_dog, RESEARCH, "2019-2023", status="retired"),
    Rule("lopsided-open-juice", "Opening juice -120 or worse vs -105 or better: back the dear side",
         "spread", "open", _lopsided, RESEARCH, "2026"),
    Rule("ats-skid-dog", "Underdog on 4+ straight non-covers", "spread", "pregame", _ats_skid_dog, RESEARCH, "2019-2023", status="retired"),
    Rule("playoff-under", "Playoff game: under", "total", "pregame",
         _when(lambda g: _total_known(g) and g.get("season_type") == 3, "under"), RESEARCH, "2019-2023", status="retired"),
]
BY_ID = {r.id: r for r in RULES}


def fire(rule: Rule, g: dict) -> str | None:
    """The side `rule` bets in game `g`, or None. Needs the entry line for its market.
    (`minor_post` is the NCAAB desk's NIT/CBI/CIT skip; NBA snapshots never set it.)"""
    if g.get("minor_post"):
        return None
    if side_line(g["line"], rule.market, "home" if rule.market == "spread" else "over") is None:
        return None
    try:
        return rule.pick(g)
    except (TypeError, KeyError):  # a missing number or context never fires
        return None


# --- the ledger -------------------------------------------------------------------

@dataclass
class Paper:
    shadow_id: str      # "<game id>-<rule id>", plus "-<date>" when a postponed game is bet again on its new day
    rule: str
    date: str
    posted_at: str
    entry_at: str       # when the entry quote was seen (open: lines.first; else the posting run)
    tipoff: str
    game_id: str
    away: str
    home: str
    neutral: bool
    market: str
    side: str
    entry: str          # open | pregame | close
    line: float         # bettor's side, as markets/picks
    price: int
    book: str
    open_line: float | None  # the book's opening number, bettor's side
    move: float | None       # points moved against us from the open to entry
    vetoed: bool             # the #5 guard would have skipped it
    units: float = 1.0
    result: str = "pending"  # pending / W / L / P / void
    away_score: int | None = None
    home_score: int | None = None
    profit: float | None = None
    close_line: float | None = None
    close_price: int | None = None
    model_edge: float | None = None  # points the calibrated model sat toward `side` when posted; blank before 2026-12-23
    predicted: float | None = None  # return after the cut we expected when posted, for rules that predict the move; blank before 2026-12-29

    @property
    def clv(self) -> float | None:
        if self.close_line is None:
            return None
        if self.market == "spread" or self.side == "under":
            return self.line - self.close_line
        return self.close_line - self.line

    @property
    def worth(self) -> float | None:
        """Expected profit per unit if the close was fair (markets.value_at_close)."""
        if self.close_line is None:
            return None
        return markets.value_at_close(self.market, self.side, self.line, self.price, self.close_line, self.close_price)

    @property
    def matchup(self) -> str:
        return f"{self.away} {'vs' if self.neutral else '@'} {self.home}"

    @property
    def late(self) -> bool:
        """Written long after its quote was seen, so nobody could have counted on that price (every
        opener bet the 10:07 run wrote before 2026-12-23). Kept in the ledger, left out of the
        record that promotes a rule."""
        return bool(self.entry_at) and _ts(self.posted_at) - _ts(self.entry_at) > C.OPEN_POST_MINUTES * 60

    @property
    def confident(self) -> bool:
        """Higher confidence: an opener bet we expected to return more than CONFIDENT_CUT, written while its quote stood."""
        return self.rule in C.CONFIDENT_RULES and self.predicted is not None and self.predicted > C.CONFIDENT_CUT and not self.late

    def settle(self, result: str, home_score=None, away_score=None) -> None:
        self.result = result
        self.home_score, self.away_score = home_score, away_score
        self.profit = {"W": round(self.units * markets.payout(self.price), 4), "L": -self.units}.get(result, 0.0)


FIELDS = [f.name for f in fields(Paper)]
_CAST = {"neutral": lambda s: s == "True", "vetoed": lambda s: s == "True", "line": float, "price": int,
         "open_line": float, "move": float, "units": float, "away_score": int, "home_score": int,
         "profit": float, "close_line": float, "close_price": int, "model_edge": float, "predicted": float}


def load(path=None) -> list[Paper]:
    path = path or C.SHADOW_LEDGER
    if not path.exists():
        return []
    out = []
    with path.open() as f:
        for row in csv.DictReader(f):
            kw = {}
            for k in FIELDS:
                v = row.get(k, "")
                kw[k] = None if v == "" and k in _CAST and k not in ("neutral", "vetoed") else _CAST.get(k, str)(v)
            kw["book"] = espn.book_name(kw["book"])
            out.append(Paper(**kw))
    return out


def save(book: list[Paper], path=None) -> None:
    path = path or C.SHADOW_LEDGER
    path.parent.mkdir(parents=True, exist_ok=True)
    book = sorted(book, key=lambda p: (p.date, p.tipoff, p.shadow_id))
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for p in book:
            w.writerow({k: ("" if v is None else v) for k, v in asdict(p).items()})


# --- live: post, lock, grade --------------------------------------------------------

def _ts(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def _state(ls: dict | None) -> dict:
    ls = ls or {}
    return {k: ls.get(k) for k in ("home_spread", "home_price", "away_price", "total", "over_price", "under_price")}


def _profiles() -> dict[str, dict]:
    """Today's team profiles (Data's ratings.json: four factors, power rank, games)."""
    try:
        doc = json.loads(C.RATINGS.read_text())
    except (OSError, ValueError):
        return {}
    return doc.get("teams") or {}


def _at_open(first: dict, bo: dict, market: str) -> bool:
    k = "home_spread" if market == "spread" else "total"
    return bo.get(k) is not None and first.get(k) == bo[k]


def standing(lines: dict, market: str, now: float) -> bool:
    """Can the first quote still be taken: seen in the last OPEN_POST_MINUTES, number and prices unmoved?"""
    first, last = lines["first"], lines.get("latest") or lines["first"]
    keys = ("home_spread", "home_price", "away_price") if market == "spread" else ("total", "over_price", "under_price")
    return (now - _ts(first["at"]) <= C.OPEN_POST_MINUTES * 60) and all(first.get(k) == last.get(k) for k in keys)


def fires(snap: dict, rules: list[Rule], skip=lambda rec, rule: False, teams: Teams | None = None,
          at: str | None = None, profiles: dict | None = None, early: bool = False):
    """Yield (game record, rule, view, side, opened) for each rule that fires on today's slate
    right now. Open rules fire while the first quote we saw is `standing` (an open_only rule only
    when that quote is the book's opener); first rules at the latest line in the run that creates the
    day's snapshot; pregame and close rules within PREGAME_MINUTES of tip at the latest line. Nothing fires after tip. `early` lets
    pregame and close rules fire before that window, for `expected`. `skip(rec, rule)` drops a pair before
    any work (already posted). Shared by the shadow book and the desk's rule picks."""
    from quant.model import calibrated  # upstream (Model); imported here to keep module import light
    now = _ts(at or slate.now())
    teams = teams or season_teams(snap["season"], snap["date"])
    profiles = _profiles() if profiles is None else profiles
    cal = snap.get("calibration") or {}
    for rec in snap["games"].values():
        lines = rec.get("lines") or {}
        if rec.get("status") != "STATUS_SCHEDULED" or not lines.get("first") or not rec.get("tipoff"):
            continue
        tip = _ts(rec["tipoff"])
        if now >= tip:
            continue
        # Rules see the projection they were replayed on: raw unless SHADOW_CALIBRATED.
        proj = (calibrated(rec, cal if C.SHADOW_CALIBRATED else RAW) if rec.get("proj") and cal else None)
        # Total rules read the total they were tested on (edge.OLD_TOTAL), not the one it was replaced by.
        old = (rec.get("proj") or {}).get("old_total")
        opened = _state(lines["first"])
        bo = lines.get("open") or {}
        for k in ("home_spread", "total"):  # the book's own opener, when it has one
            if bo.get(k) is not None:
                opened[k] = bo[k]
        hr, ar = (rec.get("ratings") or {}).get("home") or {}, (rec.get("ratings") or {}).get("away") or {}
        for rule in rules:
            if skip(rec, rule):
                continue
            if rule.entry == "open":
                if not standing(lines, rule.market, now) or (rule.open_only and not _at_open(lines["first"], bo, rule.market)):
                    continue
                state = lines["first"]
            elif rule.entry == "first":
                if not snap.get("created") or now - _ts(snap["created"]) > C.OPEN_POST_MINUTES * 60:
                    continue
                state = lines.get("latest") or lines["first"]
            elif early or now >= tip - C.PREGAME_MINUTES * 60:
                state = lines.get("latest")
            else:
                continue
            g = view(day=snap["date"], game_id=rec["id"], home=rec["home"], away=rec["away"],
                     neutral=rec["neutral"], entry=_state(state), opened=opened,
                     m=proj.margin if proj else None, t=None if not proj else proj.total if old is None or C.SHADOW_CALIBRATED else old,
                     h=teams.context(rec["home"]), a=teams.context(rec["away"]),
                     h_conf=hr.get("conf") or teams.conf.get(rec["home"], ""),
                     a_conf=ar.get("conf") or teams.conf.get(rec["away"], ""),
                     minor_post=(rec.get("proj") or {}).get("minor_post", False),
                     season_type=rec.get("season_type"), t_luck=(rec.get("proj") or {}).get("luck_total"),
                     t_now=(rec.get("proj") or {}).get("total"))
            side = fire(rule, g)
            if side is not None:
                yield rec, rule, g, side, opened


def model_edge(snap: dict, rec: dict, market: str, side: str, line: float) -> float | None:
    """Points the calibrated projection sits toward `side` from the number bet. No rule reads it: it is
    recorded so forward bets can say whether agreement matters (lab/findings/2026-12-22-agreement.md)."""
    from quant.model import calibrated
    if not rec.get("proj") or not snap.get("calibration"):
        return None
    p = calibrated(rec, snap["calibration"])
    return round({"home": line + p.margin, "away": line - p.margin, "over": p.total - line, "under": line - p.total}[side], 2)


def predicted(rule: Rule, g: dict, side: str) -> float | None:
    """The return after the cut `rule` expects from this bet, if it is one that predicts the line move."""
    best = getattr(rule.pick, "best", lambda _: None)(g)
    return round(best[1], 4) if best and best[0] == side else None


def post(snap: dict, book: list[Paper], teams: Teams | None = None, at: str | None = None,
         profiles: dict | None = None, control: bool = False) -> list[Paper]:
    """New paper picks for today's slate: every rule in RULES that fires (`fires`), once per game. `control`: what the
    dropped rules would have bet instead, kept apart in EVALUATOR_CONTROL to check that dropping them was right."""
    at = at or slate.now()
    taken, ids = already(snap, book), {p.shadow_id for p in book}
    new = []
    for rec, rule, g, side, opened in fires(snap, [r for r in RULES if (r.status == "retired") == control], lambda rec, rule: f"{rec['id']}-{rule.id}" in taken,
                                            teams, at, profiles):
        sid = f"{rec['id']}-{rule.id}"
        mv = move_against(g, rule.market, side)
        taken.add(sid)
        new.append(Paper(
            shadow_id=f"{sid}-{snap['date']}" if sid in ids else sid, rule=rule.id, date=snap["date"], posted_at=at,
            entry_at=rec["lines"]["first"]["at"] if rule.entry == "open" else at, tipoff=rec["tipoff"],
            game_id=rec["id"], away=rec["away"], home=rec["home"], neutral=bool(rec["neutral"]),
            market=rule.market, side=side, entry=rule.entry, line=side_line(g["line"], rule.market, side),
            price=side_price(g["line"], side) or C.DEFAULT_PRICE, book=(rec.get("lines") or {}).get("book", ""),
            open_line=side_line(opened, rule.market, side), move=mv, vetoed=vetoed(mv, rule.market),
            model_edge=model_edge(snap, rec, rule.market, side, side_line(g["line"], rule.market, side)),
            predicted=predicted(rule, g, side)))
    return new


def already(snap: dict, book: list[Paper]) -> set[str]:
    """What the rules have bet on this day's games. A postponed game keeps its ESPN id when it moves to a new day; the
    bet on the old day ends void and must not keep the rules off the game that is played."""
    return {f"{p.game_id}-{p.rule}" for p in book if p.date == snap["date"]}


def expected(snap: dict | None, book: list[Paper]) -> list[dict]:
    """The bets still to come today: what the pregame and close rules would bet if their game kept its
    current line. Display only, never written to the ledger; the line can move and the bet with it."""
    if not snap or not snap.get("games"):
        return []
    taken = already(snap, book)
    waiting = [r for r in RULES if r.entry in ("pregame", "close") and r.status != "retired"]
    return [{"date": snap["date"], "game_id": rec["id"], "rule": rule.id, "market": rule.market, "side": side, "entry": rule.entry,
             "line": side_line(g["line"], rule.market, side), "price": side_price(g["line"], side) or C.DEFAULT_PRICE}
            for rec, rule, g, side, _ in fires(snap, waiting, lambda rec, rule: f"{rec['id']}-{rule.id}" in taken, early=True)]


def settle(book: list[Paper], snapshots: dict[str, dict], today: date) -> int:
    """Record the close and grade finished games, as picker.settle does for real picks."""
    n = 0
    for p in book:
        if p.result != "pending":
            continue
        rec = (snapshots.get(p.date) or {}).get("games", {}).get(p.game_id)
        if rec is None:
            if date.fromisoformat(p.date) < today - timedelta(days=C.VOID_AFTER_DAYS):
                p.settle("void")  # bet at the opener, then the game left the schedule
                n += 1
            continue
        lt = (rec.get("lines") or {}).get("latest") or {}
        p.close_line = side_line(_state(lt), p.market, p.side)
        p.close_price = lt.get(f"{p.side}_price")
        res = rec.get("result")
        if res:
            p.settle(markets.grade(p.market, p.side, p.line, res["home_score"], res["away_score"]),
                     res["home_score"], res["away_score"])
            n += 1
        elif date.fromisoformat(p.date) < today - timedelta(days=C.VOID_AFTER_DAYS):
            p.settle("void")
            n += 1
    return n


def update(snap: dict | None, today: date, log: dict[str, dict] | None = None) -> tuple[int, int, list[str]]:
    """The pipeline's one call: post today's paper picks, grade pending ones, check every grade against the game log
    (`ledger.recheck`), save. Runs even while PICKS_PAUSED is set. Returns (posted, settled, grades corrected)."""
    book, control = load(), load(C.EVALUATOR_CONTROL)
    live = bool(snap and snap.get("games"))
    new = post(snap, book) if live else []
    unseen = post(snap, book + control, control=True) if live else []
    out = len(new), *_close(book + new, snap, today, log, C.SHADOW_LEDGER)
    if control or unseen:
        _close(control + unseen, snap, today, log, C.EVALUATOR_CONTROL)
    return out


def _close(book: list[Paper], snap: dict | None, today: date, log: dict | None, path) -> tuple[int, list[str]]:
    """Grade, check and save one ledger."""
    pending = {p.date for p in book if p.result == "pending"}
    snaps = {d: (snap if snap and snap["date"] == d else slate.load(date.fromisoformat(d))) for d in pending}
    n = settle(book, snaps, today)
    fill_entry_at(book)
    fixed = ledger.recheck(book, log or {})
    save(book, path)
    return n, fixed


def fill_entry_at(book: list[Paper]) -> None:
    """Rows written before the `entry_at` column (2026-12-22): when their quote was first seen, from
    the snapshot. Open and first entries used `lines.first`; the rest used the posting run's line."""
    snaps = {}
    for p in book:
        if p.entry_at:
            continue
        if p.date not in snaps:
            snaps[p.date] = (slate.load(date.fromisoformat(p.date)) or {}).get("games", {})
        first = ((snaps[p.date].get(p.game_id) or {}).get("lines") or {}).get("first") or {}
        p.entry_at = first.get("at") or p.posted_at if p.entry in ("open", "first") else p.posted_at


def post_openers(snap: dict) -> int:
    """`quant lines`' one call: paper bets on openers that just posted (snapshots.evening_snapshot).
    Touches the ledger only when a rule fires."""
    book = load()
    new = post(snap, book)
    if new:
        save(book + new)
    control = load(C.EVALUATOR_CONTROL)
    unseen = post(snap, book + control, control=True)
    if unseen:
        save(control + unseen, C.EVALUATOR_CONTROL)
    return len(new)


# --- the card -------------------------------------------------------------------------

def card(book: list[Paper]) -> list[Paper]:
    """The few paper bets one bankroll would make: CARD_RULES only, bets written while their quote stood,
    one a game and market, the first MAX_PLAYS_PER_DAY a day to appear (picker.rule_picks takes real
    ones the same way). The rest of the book is a test of every rule, not a set of bets to follow."""
    rank = {r: i for i, r in enumerate(C.CARD_RULES)}
    out, seen, day = [], set(), defaultdict(int)
    for p in sorted((p for p in book if p.rule in rank and not p.late),
                    key=lambda p: (p.date, p.posted_at, rank[p.rule], p.tipoff, p.shadow_id)):
        if (p.game_id, p.market) in seen or day[p.date] >= C.MAX_PLAYS_PER_DAY:
            continue
        seen.add((p.game_id, p.market))
        day[p.date] += 1
        out.append(p)
    return out


# --- the report ------------------------------------------------------------------------

def stats(bets: list[dict]) -> dict:
    """n/w/l/p, units and ROI at the real prices, then CLV and what it was worth (`Paper.worth`), each
    a mean and 95% interval, and how many bets beat, tied or lost to the close. Each bet: {result: W|L|P, profit, clv, worth}."""
    g = [b for b in bets if b["result"] in ("W", "L", "P")]
    w = sum(b["result"] == "W" for b in g)
    l = sum(b["result"] == "L" for b in g)
    units = sum(b["profit"] or 0 for b in g)
    risked = sum(1 for b in g if b["result"] != "P")
    c = [b["clv"] for b in g if b.get("clv") is not None]
    m = st.mean(c) if c else None
    half = 1.96 * st.stdev(c) / math.sqrt(len(c)) if len(c) > 1 else None
    v = [b["worth"] for b in g if b.get("worth") is not None]
    vm = st.mean(v) if v else None
    vh = 1.96 * st.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else None
    r = lambda x, k=3: None if x is None else round(x, k)
    return {"n": len(g), "w": w, "l": l, "p": len(g) - w - l, "units": r(units, 2),
            "roi": r(units / risked) if risked else None, "win": r(w / (w + l)) if w + l else None,
            "clv_n": len(c), "clv_mean": r(m, 2), "clv_lo": r(m - half, 2) if half is not None else None,
            "clv_hi": r(m + half, 2) if half is not None else None,
            "beat": sum(x > 0 for x in c), "tied": sum(x == 0 for x in c), "behind": sum(x < 0 for x in c),
            "worth": r(vm, 4), "worth_lo": r(vm - vh, 4) if vh is not None else None,
            "worth_hi": r(vm + vh, 4) if vh is not None else None}


def history(replay: dict | None) -> str:
    """What past seasons say about a rule. They can block one, never promote it.
      failed: SHADOW_HISTORY_SEASONS+ replay seasons, and no profit over all of them together
              or over the ones after the rule was found (`holdout`, when there are any)
      held:   that many seasons, and a profit on both
      short:  fewer seasons (every opener rule: ESPN has no openers before 2026), so the
              forward bar is SHADOW_PROMOTE_SHORT"""
    n = sum(1 for x in ((replay or {}).get("by_season") or {}).values() if x["n"])
    if n < C.SHADOW_HISTORY_SEASONS:
        return "short"
    since = replay.get("holdout") or {}
    ok = (replay["roi"] or 0) > 0 and (not since.get("n") or (since["roi"] or 0) > 0)
    return "held" if ok else "failed"


def _surely_up(mean: float | None, lo: float | None) -> bool:
    """Is a mean above 0 by SHADOW_PROMOTE_Z standard errors? `lo` is `stats`' 95% bound, 1.96 of them down."""
    return lo is not None and mean - (mean - lo) * C.SHADOW_PROMOTE_Z / 1.96 > 0


def sharpness(s: dict, entry: str, clv_ok: bool) -> str:
    """How a rule stands against the closing line, the test a sharp bettor is held to. Forward bets only.
      sharp:    passed the closing-line half of the bar (`promotion`): the moves surely pay the cut
      leaning:  worth more than the cut on average, not yet surely
      short:    the line moves its way, by less than the cut
      against:  the line doesn't move its way
      few:      under SHARP_MIN bets with a close, whatever they show
      na:       bets the close itself, so there is no later number to beat"""
    if entry == "close":
        return "na"
    if s["clv_n"] < C.SHARP_MIN:
        return "few"
    return "sharp" if clv_ok else "leaning" if (s["worth"] or 0) > 0 else "short" if s["clv_mean"] > 0 else "against"


def promotion(s: dict, entry: str, past: str) -> dict:
    """The objective bar (the NCAAB desk's lab/findings/2026-12-19-shadow-book.md; QUANT.md, "The road to real money"), judged on forward shadow bets only
    (the replay's holdout has been looked at, so it can't promote anything).
      clv:   CLV 99% interval (SHADOW_PROMOTE_Z) above 0 on clv_n+ bets, and so is the interval of what those moves are
             worth after the book's cut (`worth`): a line can move our way and still not pay
      roi:   ROI > 0 at the real prices on roi_n+ bets. A rule that bets the close has no CLV check,
             so its profit must also pass `units_min`: SHADOW_CLOSE_SE standard errors of the
             units a break-even bettor would show after that many bets at -110
      ready: roi, and clv too unless the rule bets the close (where CLV is 0 by construction),
             and `past` (see history) isn't "failed"
    clv_n and roi_n are SHADOW_PROMOTE's, or SHADOW_PROMOTE_SHORT's for a rule with a short history.
      sharp: `sharpness`
    watch -> candidate on clv, or on roi unless the closing line says those wins were luck (`sharp` short or against),
    and never when history failed; candidate -> live only by a PR that cites `ready`."""
    need = C.SHADOW_PROMOTE_SHORT if past == "short" else C.SHADOW_PROMOTE
    clv_ok = s["clv_n"] >= need["clv_n"] and _surely_up(s["clv_mean"], s["clv_lo"]) and _surely_up(s["worth"], s["worth_lo"])
    units_min = None
    if entry == "close":
        units_min = round(C.SHADOW_CLOSE_SE * math.sqrt(100 / 110 * max(s["n"], need["roi_n"])), 1)
    roi_ok = s["n"] >= need["roi_n"] and (s["roi"] or 0) > 0 and (units_min is None or s["units"] > units_min)
    return {"clv": clv_ok, "roi": roi_ok, "sharp": sharpness(s, entry, clv_ok), "history": past, **need, "units_min": units_min,
            "ready": roi_ok and (clv_ok or entry == "close") and past != "failed"}


def earned(bar: dict) -> bool:
    """May this forward record move a rule from watch to candidate? A profit the closing line disagrees with doesn't."""
    return (bar["clv"] or (bar["roi"] and bar["sharp"] not in ("short", "against"))) and bar["history"] != "failed"


def desk_sharp(book: list[Paper]) -> dict:
    """The whole desk against the closing line: every bet once however many rules made it (the first posted speaks
    for them all, as `distinct` in web/js/rules.js), leaving out late bets and rules that bet the close itself."""
    seen, bets = set(), []
    for p in sorted(book, key=lambda p: p.posted_at):
        k = (p.date, p.game_id, p.market, p.side)
        if p.late or p.result not in ("W", "L", "P") or p.entry == "close" or k in seen:
            continue
        seen.add(k)
        bets.append((p.market, {"result": p.result, "profit": p.profit, "clv": p.clv, "worth": p.worth}))
    return {"min": C.SHARP_MIN, "all": stats([b for _, b in bets]), **{m: stats([b for x, b in bets if x == m]) for m in ("spread", "total")}}


def confidence(book: list[Paper]) -> dict:
    """The record of the bets we trust most (`Paper.confident`), and what the same definition did in past seasons
    (`python -m lab.studies.confidence --publish`; null where nothing has been shown to work yet)."""
    bets = [(p.market, {"result": p.result, "profit": p.profit, "clv": p.clv, "worth": p.worth}) for p in book if p.confident]
    past = json.loads(C.CONFIDENT_PAST.read_text()) if C.CONFIDENT_PAST.exists() else None
    return {"cut": C.CONFIDENT_CUT, "rules": list(C.CONFIDENT_RULES), "since": C.CONFIDENT_SINCE, "min": C.SHARP_MIN, "past": past,
            "all": stats([b for _, b in bets]), **{m: stats([b for x, b in bets if x == m]) for m in ("spread", "total")}}


def opener_share(today: date, days: int = 7) -> dict:
    """How often our first look was still DraftKings' opener over the last `days` slates: the
    open_only rules can only fire on those games, so this is what opener capture (#28) moves."""
    n = {"spread": [0, 0], "total": [0, 0]}
    for k in range(days):
        snap = slate.load(today - timedelta(days=k)) or {}
        for rec in (snap.get("games") or {}).values():
            ls = rec.get("lines") or {}
            first, bo = ls.get("first") or {}, ls.get("open") or {}
            for m, key in (("spread", "home_spread"), ("total", "total")):
                if first.get(key) is not None and bo.get(key) is not None:
                    n[m][0] += first[key] == bo[key]
                    n[m][1] += 1
    return {"days": days, **{m: {"n": t, "at_open": round(a / t, 3) if t else None} for m, (a, t) in n.items()}}


def readiness(rules: list[dict], book: list[Paper], today: date) -> dict:
    """The go-live view for each candidate (or live) rule: forward bets so far, forward CLV and
    ROI, how far it is from its promotion bar (`bar.clv_n`, `bar.roi_n`), and when it gets there at its current bet rate.
    The ETA counts bets only (pending ones count as nearly there); whether CLV and ROI hold is the
    forward record's job. Rate: the replay's bets per week in each calendar month
    (`replay.per_week_by_month`, so a Nov-Dec rule stops in January), scaled once the rule has a
    week of forward bets to match its forward pace (`rate_from` "forward"), before that by the share
    of first looks still at the opener (`opener_share`) for an open_only rule (`rate_from` "replay"). Real money also needs the owner's PR adding the id to LIVE_RULES and
    PICKS_PAUSED False (QUANT.md, "The road to real money")."""
    end = date(gamelog.season_for(today), *C.SEASON_LAST_DAY)
    posted = defaultdict(list)
    for p in book:
        if p.result != "void" and not p.late:
            posted[p.rule].append(p)
    opener = opener_share(today)
    out = []
    for r in rules:
        if r["status"] not in ("candidate", "live"):
            continue
        ps, s = posted[r["id"]], r["live"]
        first = min((p.date for p in ps), default=None)
        days = (today - date.fromisoformat(first)).days + 1 if first else 0
        by_month = {int(m): w / 7 for m, w in ((r["replay"] or {}).get("per_week_by_month") or {}).items()}
        span = [today - timedelta(days=k) for k in range(days)]
        expect = sum(by_month.get(d.month, 0.0) for d in span)  # replay bets over the forward window
        if days >= 7 and expect:
            scale, source = len(ps) / expect, "forward"
        else:
            scale, source = (opener[r["market"]]["at_open"] or 0.0) if r["open_only"] else 1.0, "replay"
        per_day = lambda d: by_month.get(d.month, 0.0) * scale  # noqa: E731
        rate = 7 * per_day(today)
        pending = sum(p.result == "pending" for p in ps)
        need = {"clv": max(0, r["bar"]["clv_n"] - s["clv_n"]), "roi": max(0, r["bar"]["roi_n"] - s["n"])}

        def eta(k):
            left, d = max(0, need[k] - pending), today
            while left > 0 and d < today + timedelta(days=400):  # rolls into next season if need be
                d += timedelta(days=1)
                left -= per_day(d)
            return None if left > 0 else d.isoformat()
        etas = {"clv": eta("clv"), "roi": eta("roi")}
        keys = ("roi",) if r["entry"] == "close" else ("clv", "roi")
        ready = None if r["bar"]["history"] == "failed" or any(etas[k] is None for k in keys) else max(etas[k] for k in keys)
        out.append({"id": r["id"], "market": r["market"], "entry": r["entry"], "status": r["status"],
                    "listed": r["id"] in C.LIVE_RULES, "posted": len(ps), "pending": pending, "first_posted": first,
                    "per_week": round(rate, 1), "rate_from": source, "n": s["n"], "units": s["units"], "roi": s["roi"], "win": s["win"],
                    "clv_n": s["clv_n"], "clv_mean": s["clv_mean"], "clv_lo": s["clv_lo"], "clv_hi": s["clv_hi"], "worth": s["worth"], "worth_lo": s["worth_lo"], "worth_hi": s["worth_hi"],
                    "bar": r["bar"], "need": need, "eta": {**etas, "ready": ready},
                    "after_season": ready is None or ready > end.isoformat()})
    return {"asof": today.isoformat(), "picks_paused": C.PICKS_PAUSED, "live_rules": list(C.LIVE_RULES),
            "season_end": end.isoformat(), "opener": opener, "rules": out}


def report() -> dict:
    """The shadow book for the dashboard: per-rule live and replay stats, every paper pick, and
    the go-live readiness of each candidate rule."""
    book = load()
    replay = json.loads(C.SHADOW_REPLAY.read_text()) if C.SHADOW_REPLAY.exists() else {}
    by_rule, late = defaultdict(list), defaultdict(list)
    for p in book:
        (late if p.late else by_rule)[p.rule].append({"result": p.result, "profit": p.profit, "clv": p.clv, "worth": p.worth, "vetoed": p.vetoed})
    rules = []
    for r in RULES:
        live = stats(by_rule[r.id])
        past = (replay.get("rules") or {}).get(r.id)
        bar = promotion(live, r.entry, history(past))
        status = (r.status if r.status in ("live", "retired") else
                  "candidate" if r.status == "candidate" or earned(bar) else "watch")
        rules.append({"id": r.id, "name": r.name, "market": r.market, "entry": r.entry, "source": r.source,
                      "explore": r.explore, "evidence": r.evidence, "open_only": r.open_only, "status": status, "bar": bar, "live": live,
                      "live_late": stats(late[r.id]),
                      "live_kept": stats([b for b in by_rule[r.id] if not b["vetoed"]]),
                      "replay": past})
    on_card = {p.shadow_id for p in card(book)}
    picks = [{"date": p.date, "game_id": p.game_id, "matchup": p.matchup, "rule": p.rule, "market": p.market, "card": p.shadow_id in on_card,
              "side": p.side, "entry": p.entry, "line": p.line, "price": p.price, "posted_at": p.posted_at,
              "entry_at": p.entry_at, "late": p.late,
              "tipoff": p.tipoff, "open_line": p.open_line, "move": p.move, "vetoed": p.vetoed,
              "close_line": p.close_line, "close_price": p.close_price, "model_edge": p.model_edge, "predicted": p.predicted, "confident": p.confident,
              "clv": None if p.clv is None else round(p.clv, 2), "worth": None if p.worth is None else round(p.worth, 4),
              "result": p.result, "profit": p.profit}
             for p in sorted(book, key=lambda p: (p.date, p.tipoff, p.shadow_id), reverse=True)]
    updated = slate.now()
    today = datetime.fromisoformat(updated.replace("Z", "+00:00")).astimezone(ZoneInfo(C.TIMEZONE)).date()
    try:
        ahead = expected(slate.load(today), book)
    except Exception as e:  # noqa: BLE001 - a preview must not take the record down with it
        print(f"::warning::expected paper bets failed: {e}", flush=True)
        ahead = []
    try:
        from quant.betting import evaluator
        verdicts = evaluator.current(today)
    except Exception as e:  # noqa: BLE001 - the same
        print(f"::warning::evaluator report failed: {e}", flush=True)
        verdicts = None
    return {"updated": updated, "veto_move": C.SHADOW_VETO_MOVE, "worth_fair": list(C.WORTH_FAIR), "promote": C.SHADOW_PROMOTE,
            "promote_short": C.SHADOW_PROMOTE_SHORT, "history_seasons": C.SHADOW_HISTORY_SEASONS,
            "replay_made": replay.get("made"), "sharp": desk_sharp(book), "confidence": confidence(book), "rules": rules, "readiness": readiness(rules, book, today),
            "card": {"rules": list(C.CARD_RULES), "per_day": C.MAX_PLAYS_PER_DAY},
            "expected": ahead, "picks": picks, "evaluator": verdicts}
