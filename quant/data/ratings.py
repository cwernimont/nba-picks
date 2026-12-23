"""Our own team ratings, computed from the ESPN game log. Owned by the Data division.

The method is the standard tempo-free one (the NCAAB desk uses the same engine):

1. Possessions per team-game = FGA - ORB + TO + 0.44*FTA (the NBA convention), averaged
   over both teams; efficiency = points per 100 possessions; pace = possessions per 48
   minutes (each overtime adds 5).
2. Adjusted offense (AdjO) is the weighted mean, over a team's games, of its raw
   offense scaled by how good each opponent's defense is (league / opp AdjD),
   with home court removed. AdjD and tempo work the same way. Solved by
   iterating until nothing moves.
3. Recent games count more: a game's weight halves every 45 days (every 10 for pace).
4. Each team starts from a prior (last season's final rating, pulled toward average)
   worth 30 games, which halves every 10 games played (pace: 1.25 games, no fade).
5. Luck and blowouts count less: half of opponents' 3-point luck comes out of the points
   a team allowed, and a margin more than 25 per 100 possessions beyond what the ratings
   expected is cut to 25 (a second solve). Opponents are adjusted for at the power 0.7.
6. Barthag (kept as the field name the NCAAB desk uses) = chance of beating an average
   team on a neutral floor = AdjO^14 / (AdjO^14 + AdjD^14), the NBA's Pythagorean exponent.

The numbers are `config.RATING_WEIGHTS` (lab/findings/2026-12-23-rating-weights.md). `compute(..., weights=
C.OLD_RATING_WEIGHTS)` gives the ratings as they were before 2026-12-23: they still build the preseason
prior and feed the paper rules that were tested on them.

Profiles also carry the four factors and shooting splits (raw season totals),
strength of schedule, net rating, and the record within the conference (East/West).
"""
import csv
import math
import operator
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from quant import config as C


@dataclass(frozen=True)
class Rating:
    team: str
    conf: str
    record: str
    rank: int
    adjoe: float  # points scored per 100 possessions vs an average NBA defense
    adjde: float  # points allowed per 100 possessions (lower is better)
    adjt: float   # possessions per 48 minutes vs an average NBA opponent
    barthag: float

    @property
    def adjem(self) -> float:
        return self.adjoe - self.adjde

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class League:
    eff: float    # average efficiency (mean AdjO)
    tempo: float  # average tempo


def league(ratings: dict[str, Rating]) -> League:
    n = len(ratings)
    return League(eff=sum(r.adjoe for r in ratings.values()) / n,
                  tempo=sum(r.adjt for r in ratings.values()) / n)


MIN_TEAMS = 30
PYTHAG = 14.0


def validate(ratings: dict[str, Rating]) -> None:
    """Fail loudly rather than pick off garbage."""
    if len(ratings) < MIN_TEAMS:
        raise ValueError(f"only {len(ratings)} teams rated")
    for r in ratings.values():
        if not (90 < r.adjoe < 135 and 90 < r.adjde < 135 and 85 < r.adjt < 115):
            raise ValueError(f"rating out of range for {r.team}: {r}")


def ratings_from_profiles(profiles: dict[str, dict]) -> dict[str, Rating]:
    keys = Rating.__dataclass_fields__.keys()
    out = {n: Rating(**{k: p[k] for k in keys}) for n, p in profiles.items()}
    validate(out)
    return out


# --- Priors ---------------------------------------------------------------

PRIOR_FIELDS = ["team", "conf", "adjoe", "adjde", "adjt"]


def load_prior(season: int, folder: Path | None = None) -> dict[str, dict]:
    p = (folder or C.PRIORS) / f"{season}.csv"
    if not p.exists():
        return {}
    with p.open() as f:
        return {r["team"]: {"conf": r["conf"], **{k: float(r[k]) for k in ("adjoe", "adjde", "adjt")}}
                for r in csv.DictReader(f)}


def make_prior(final: dict[str, dict]) -> list[dict]:
    """Next season's starting point: this season's final ratings pulled toward average."""
    k = 1 - C.PRIOR_REGRESS
    lo = sum(p["adjoe"] for p in final.values()) / len(final)
    lt = sum(p["adjt"] for p in final.values()) / len(final)
    return [{"team": n, "conf": p["conf"],
             "adjoe": round(lo + k * (p["adjoe"] - lo), 2),
             "adjde": round(lo + k * (p["adjde"] - lo), 2),
             "adjt": round(lt + k * (p["adjt"] - lt), 2)} for n, p in sorted(final.items())]


def write_prior(rows: list[dict], season: int) -> Path:
    C.PRIORS.mkdir(parents=True, exist_ok=True)
    p = C.PRIORS / f"{season}.csv"
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=PRIOR_FIELDS)
        w.writeheader()
        w.writerows(rows)
    return p


# --- The ratings ------------------------------------------------------------

def possessions(r: dict, s: str) -> float:
    return r[f"{s}_fga"] - r[f"{s}_orb"] + r[f"{s}_to"] + FTA_POSS * r[f"{s}_fta"]


FTA_POSS = 0.44  # share of free-throw attempts that end a possession (NBA convention)


def pace(poss: float, periods: int) -> float:
    """Possessions per regulation game (48 minutes), whatever the overtime."""
    ot = max(0, periods - C.REGULATION_PERIODS)
    return poss * C.GAME_MINUTES / (C.GAME_MINUTES + C.OT_MINUTES * ot)


def recency(age_days: int, curve: tuple | float) -> float:
    """A game's weight at this age: `curve` is a half-life in days, or (full weight to, floor from, floor)."""
    if not isinstance(curve, tuple):
        return 0.5 ** (age_days / curve)
    full, floor_at, floor = curve
    if age_days <= full:
        return 1.0
    return max(floor, 1 - (1 - floor) * (age_days - full) / (floor_at - full))


def barthag(o: float, d: float) -> float:
    return o ** PYTHAG / (o ** PYTHAG + d ** PYTHAG)


def compute(rows: list[dict], asof: date, prior: dict[str, dict] | None = None,
            conf_labels: dict[str, str] | None = None,
            warm: dict[str, dict] | None = None, weights: dict | None = None) -> dict[str, dict]:
    """Team profiles from every game in `rows` played before `asof`. `weights`: default `C.RATING_WEIGHTS`.

    `warm`: optional earlier profiles (e.g. yesterday's) to start the solver from.
    It only changes how fast the answer is found, not the answer (within SOLVE_TOL).
    """
    prior, W = prior or {}, weights or C.RATING_WEIGHTS
    labels = conf_labels or {}
    k = C.HCA_EFF
    games = [r for r in rows if r["date"] < asof.isoformat() and r.get("h_fga") is not None]  # skip score-only rows

    # One observation per team per game, from that team's point of view.
    obs = defaultdict(list)
    tot_pts = tot_poss = 0.0
    paces = []
    conf_of: dict[str, str] = {}
    for r in games:
        poss = (possessions(r, "h") + possessions(r, "a")) / 2
        pace_ = pace(poss, r["periods"])
        age = (asof - date.fromisoformat(r["date"])).days
        w, wt = recency(age, W["recency"]), recency(age, W["recency_tempo"])
        tot_pts += r["h_pts"] + r["a_pts"]
        tot_poss += 2 * poss
        paces.append(pace_)
        for s, o, venue in (("h", "a", 0 if r["neutral"] else 1), ("a", "h", 0 if r["neutral"] else -1)):
            team, opp = (r["home"], r["away"]) if s == "h" else (r["away"], r["home"])
            obs[team].append({"opp": opp, "venue": venue, "w": w, "wt": wt, "poss": poss, "pace": pace_,
                              "oe": 100 * r[f"{s}_pts"] / poss, "de": 100 * r[f"{o}_pts"] / poss,
                              "won": r[f"{s}_pts"] > r[f"{o}_pts"], "conf_game": r["conf_game"],
                              "me": {b: r[f"{s}_{b}"] for b in ("pts", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "orb", "drb", "to", "ast")},
                              "them": {b: r[f"{o}_{b}"] for b in ("pts", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "orb", "drb", "to", "ast")}})
            c = r[f"{'home' if s == 'h' else 'away'}_conf"]
            conf_of[team] = labels.get(c, c) or conf_of.get(team, "")

    if prior:
        lg_e = sum(p["adjoe"] for p in prior.values()) / len(prior)
        lg_t = sum(p["adjt"] for p in prior.values()) / len(prior)
    if tot_poss:
        lg_e, lg_t = 100 * tot_pts / tot_poss, sum(paces) / len(paces)
    elif not prior:
        return {}

    teams = set(obs) | set(prior)
    if W["opp_three_luck"] and games:
        made, att = (sum(r["h_" + x] + r["a_" + x] for r in games) for x in ("tpm", "tpa"))
        for gs in obs.values():
            for g in gs:  # points opponents scored by shooting threes better than the league does
                g["de"] -= W["opp_three_luck"] * 300 * (g["them"]["tpm"] - g["them"]["tpa"] * made / att) / g["poss"]
    o, d, tp = _solve(teams, obs, prior, lg_e, lg_t, k, warm or {}, W)
    if W["margin_cap"]:
        _cap_blowouts(obs, o, d, lg_e, k, W["margin_cap"])
        o, d, tp = _solve(teams, obs, prior, lg_e, lg_t, k, {t: {"adjoe": o[t], "adjde": d[t], "adjt": tp[t]} for t in teams}, W)

    bart = {t: barthag(o[t], d[t]) for t in teams}
    order = sorted(teams, key=lambda t: -bart[t])
    rank = {t: i + 1 for i, t in enumerate(order)}

    out = {}
    for t in teams:
        gs = obs.get(t, [])
        prof = {"team": t, "conf": conf_of.get(t) or prior.get(t, {}).get("conf", ""),
                "rank": rank[t], "adjoe": round(o[t], 2), "adjde": round(d[t], 2),
                "adjt": round(tp[t], 2), "barthag": round(bart[t], 4), "games": len(gs),
                "net": round(o[t] - d[t], 2)}
        w = sum(g["won"] for g in gs)
        prof["record"] = f"{w}-{len(gs) - w}"
        cg = [g for g in gs if g["conf_game"]]
        cw = sum(g["won"] for g in cg)
        prof["conf_record"] = f"{cw}-{len(cg) - cw}"
        if gs:
            prof["sos"] = round(sum(bart[g["opp"]] for g in gs) / len(gs), 4)
            prof.update(four_factors(gs))
        out[t] = prof
    return out


SOLVE_TOL = 1e-4   # stop when no rating moves more than this between sweeps
SOLVE_MAX = 500


def _cap_blowouts(obs, o, d, lg_e, k, cap):
    """Cut the part of each game's margin more than `cap` per 100 possessions from the expected one, half off each side."""
    for t, gs in obs.items():
        for g in gs:
            x, hf, ha = g["opp"], (1 + k * g["venue"]) ** 2, (1 - k * g["venue"]) ** 2
            miss = (g["oe"] - g["de"]) - (o[t] * d[x] * hf - o[x] * d[t] * ha) / lg_e
            extra = (miss - max(-cap, min(cap, miss))) / 2
            g["oe"] -= extra
            g["de"] += extra


def _solve(teams, obs, prior, lg_e, lg_t, k, warm, W):
    """Fixed point of AdjO / AdjD / tempo given every team's games.

    o_t = mean over games of raw offense * league / opponent AdjD (home court removed),
    blended with the prior; AdjD and tempo alike. Plain iteration of that map has an
    eigenvalue of exactly -1 in the overall-scale direction (scale every AdjD up and
    every AdjO comes back down, and vice versa), so it settles into a two-step
    oscillation instead of converging. Each sweep therefore steps to the geometric
    mean of the old and new values: same fixed point, and the oscillation is gone.
    Teams are integers and each team's games are flat lists so a sweep is a few
    C-level sums.

    Only products AdjO x opponent AdjD enter the equations, so without a prior to anchor
    them, AdjO / c and AdjD * c solve them equally well for any c. Then the level is
    pinned at mean AdjO = mean AdjD (the usual convention), which makes the answer
    unique and independent of the starting point. With a prior that fades, the anchor
    fades too, and luck taken out of defense alone would shift one level against the
    other: mean AdjO and mean AdjD are then both held at the league's efficiency.
    """
    power, hold = W["schedule_power"], bool(W["prior_half_life"] or W["opp_three_luck"])
    names = sorted(teams)
    ix = {t: i for i, t in enumerate(names)}
    n = len(names)
    hf = {1: (1 + k) ** 2, 0: 1.0, -1: (1 - k) ** 2}  # matches the model's home-court treatment
    opp, ao, ad, at, base_o, base_d, base_t, sw, swt = [], [], [], [], [], [], [], [], []
    for t in names:
        gs = obs.get(t, ())
        pr = prior.get(t)
        w0 = W["prior_games"] * (0.5 ** (len(gs) / W["prior_half_life"]) if W["prior_half_life"] else 1.0) if pr else 0.0
        wp = W["prior_games_tempo"] if pr else 0.0
        opp.append([ix[g["opp"]] for g in gs])
        ao.append([g["w"] * g["oe"] / hf[g["venue"]] * lg_e ** power for g in gs])
        ad.append([g["w"] * g["de"] / hf[-g["venue"]] * lg_e ** power for g in gs])
        at.append([g["wt"] * g["pace"] * lg_t for g in gs])
        base_o.append(w0 * pr["adjoe"] if pr else 0.0)
        base_d.append(w0 * pr["adjde"] if pr else 0.0)
        base_t.append(wp * pr["adjt"] if pr else 0.0)
        sw.append(w0 + sum(g["w"] for g in gs))
        swt.append(wp + sum(g["wt"] for g in gs))

    def start(t, key, fallback):
        src = warm.get(t) or prior.get(t)
        return src[key] if src else fallback
    o = [start(t, "adjoe", lg_e) for t in names]
    d = [start(t, "adjde", lg_e) for t in names]
    tp = [start(t, "adjt", lg_t) for t in names]
    div, sqrt = operator.truediv, math.sqrt
    rng = range(n)
    for _ in range(SOLVE_MAX):
        og, dg, tg = [x ** power for x in o].__getitem__, [x ** power for x in d].__getitem__, tp.__getitem__
        no = [sqrt(o[i] * (base_o[i] + sum(map(div, ao[i], map(dg, opp[i])))) / sw[i]) for i in rng]
        nd = [sqrt(d[i] * (base_d[i] + sum(map(div, ad[i], map(og, opp[i])))) / sw[i]) for i in rng]
        nt = [sqrt(tp[i] * (base_t[i] + sum(map(div, at[i], map(tg, opp[i])))) / swt[i]) for i in rng]
        if hold:
            co, cd = lg_e * n / sum(no), lg_e * n / sum(nd)
            no, nd = [x * co for x in no], [x * cd for x in nd]
        elif not prior:
            c = sqrt(sum(nd) / sum(no))
            no = [x * c for x in no]
            nd = [x / c for x in nd]
        moved = max(max(map(abs, map(operator.sub, no, o))), max(map(abs, map(operator.sub, nd, d))),
                    max(map(abs, map(operator.sub, nt, tp))))
        o, d, tp = no, nd, nt
        if moved < SOLVE_TOL:
            break
    return ({t: o[i] for t, i in ix.items()}, {t: d[i] for t, i in ix.items()},
            {t: tp[i] for t, i in ix.items()})


def four_factors(gs: list[dict]) -> dict[str, float]:
    m = defaultdict(float)
    t = defaultdict(float)
    poss = sum(g["poss"] for g in gs)
    for g in gs:
        for kk, v in g["me"].items():
            m[kk] += v
        for kk, v in g["them"].items():
            t[kk] += v

    def pct(a, b):
        return round(100 * a / b, 1) if b else None

    ff = {
        "efg_o": pct(m["fgm"] + 0.5 * m["tpm"], m["fga"]), "efg_d": pct(t["fgm"] + 0.5 * t["tpm"], t["fga"]),
        "to_o": pct(m["to"], poss), "to_d": pct(t["to"], poss),
        "orb_o": pct(m["orb"], m["orb"] + t["drb"]), "orb_d": pct(t["orb"], t["orb"] + m["drb"]),
        "ftr_o": pct(m["fta"], m["fga"]), "ftr_d": pct(t["fta"], t["fga"]),
        "tp_o": pct(m["tpm"], m["tpa"]), "tp_d": pct(t["tpm"], t["tpa"]),
        "twp_o": pct(m["fgm"] - m["tpm"], m["fga"] - m["tpa"]), "twp_d": pct(t["fgm"] - t["tpm"], t["fga"] - t["tpa"]),
        "ft_o": pct(m["ftm"], m["fta"]), "ft_d": pct(t["ftm"], t["fta"]),
        "tpr_o": pct(m["tpa"], m["fga"]), "tpr_d": pct(t["tpa"], t["fga"]),
        "ast_o": pct(m["ast"], m["fgm"]), "ast_d": pct(t["ast"], t["fgm"]),
    }
    return {kk: v for kk, v in ff.items() if v is not None}
