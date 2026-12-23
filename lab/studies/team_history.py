"""Does a team's history beyond last season's rating make a better preseason rating? Test H, registered in
lab/IDEAS.md (2026-12-23, "Better power-ranking weights, and what a team's past seasons say").
Everything down to "Commands" was written before the first run.

TODAY. A team starts the season at last season's data-only final rating pulled 40% to average (the live
recipe: 0.6 x last season), counted as 10 games. Nothing older, no trend, no finishing position.

NEW PRIOR. For offense, defense and pace apart (each as a gap from that season's league average):
    prior = 0.6 x last season + ridge correction, a linear function of the inputs below.
The ridge pulls every coefficient toward the live recipe, not toward nothing: with no evidence the new prior
IS the live prior. Inputs are averaged to zero within a season and scaled to SD 1; the penalty is
LAMBDA = 60 team-seasons (two seasons' worth), fixed here, not tuned. No intercept.

WALK-FORWARD. Season S's coefficients use target seasons 2018 to S-1 only (30 rows for S=2019, 60 for 2020,
... 270 for 2027). 2017 is not a target because only one season comes before it. The target is that
season's data-only final rating. With 30 rows against a penalty of 60, S=2019 stays close to the live
recipe: that is how thin early history is handled. A missing older season is left out and the weights of
the rest scaled up.

SCORE-ONLY SEASONS. 2016-2018 are rated from scores: weighted least squares of points per 48 minutes on
team offense, opponent defense and home court, with the live recency curve at season's end. They are put on
the AdjO/AdjD/pace scale by regression (offense and defense each on both point ratings; pace on their sum),
fit on seasons before S that have both: 2016 and 2017 on their games with a box (29 teams, New Orleans has none)
and 2019 onward. 2019's baseline prior is the live recipe on 2018's score-only rating, so every season
compares history with last season alone, not with nothing. (Live, 2019 had no prior.)

GROUPS, in this order (offense and defense use all six; pace has no reason to use 2 and 5):
  1 ratings    last season's rating with its share refitted, and the average of two, three and four seasons back
               weighted 3:2:1
  2 finish     regular-season win share, and place in the league by win share (1 to 30, average margin breaks ties)
  3 trend      least-squares slope a season over the last (up to) four final ratings
  4 late form  the last 25 regular-season games, opponent-adjusted, minus the whole regular season
  5 playoffs   rounds played last postseason, 0 to 4, 5 for the champion
  6 franchise  the plain average of every logged final rating since 2016 (the same as 1's seasons until 2021)

SELECTION, on explore only (2019-2023). Start from the live recipe. Add the groups one at a time in that
order, feed each prior to the live engine as 10 games, and keep the group only if the squared error of the
live margin formula over all explore games is lower than without it. The share of last season's rating is refit
only if group 1 is kept. Then the number of games the prior is worth: the best of 5, 7.5, 10, 12.5, 15, 20,
25, 30 on the same measure. The live recipe at those sizes is printed next to it, so a gain from size alone
(test W's question) isn't credited to history. If no group is kept, H is dead and 2024-2027 stay closed.

GRADING. Live margin and total formulas with live coefficients (`quant.model.edge` PARAMS and recent misses),
the same games for both priors, squared error, 95% ranges with whole days resampled (5,000 draws).
PASS (registered), holdout 2024-2027, looked at once:
  a. the margin's squared error is lower over all games,
  b. lower in at least 3 of the 4 seasons,
  c. the range for each season's first 60 days is wholly below zero;
  and the total's squared error doesn't rise by a range wholly above zero.
Also shown, not part of the bar: ranges with whole team-seasons resampled, because one team's wrong prior
repeats over all its early games and days don't capture that; each group alone on explore; how steady the coefficients are.
MARKET CHECK. Gap share (slope of result minus line on ours minus line) for both priors at the consensus close
2019-23 and DraftKings' open (evening-before ratings) and close 2026-27, all games and the first 60 days; and whether the
change (new minus old projection) predicts the result's miss of the line.

Commands:
    python -m lab.studies.team_history check     # the fast engine here against the live ratings code
    python -m lab.studies.team_history           # step one, then selection, explore only
    python -m lab.studies.team_history holdout   # the registered test
    python -m lab.studies.team_history market    # against the lines
    python -m lab.studies.team_history now       # this season's prior and today's ratings under the choice
    python -m lab.studies.team_history after     # added after the first run and after the holdout was seen; decides nothing
"""
import sys
from collections import defaultdict
from datetime import date, timedelta
from functools import lru_cache

import numpy as np

from quant import config as C
from quant.data import gamelog, ratings as rt
from quant.model import edge

EXPLORE, HOLDOUT, DK = range(2019, 2024), range(2024, 2028), (2026, 2027)
SCORE_ONLY = (2016, 2017, 2018)
FIRST, LAST = 2016, 2027
LAMBDA = 60.0
LIVE_SHARE = 1 - C.PRIOR_REGRESS
SIZES = (5, 7.5, 10, 12.5, 15, 20, 25, 30)
GROUPS = ("ratings", "finish", "trend", "late form", "playoffs", "franchise")
NOT_PACE = ("finish", "playoffs")
LATE_GAMES, EARLY_DAYS, SIMS = 25, 60, 5000
DIMS = ("adjoe", "adjde", "adjt")


# --- seasons as arrays ------------------------------------------------------------

@lru_cache(None)
def log(season):
    return sorted(gamelog.load(season), key=lambda r: (r["date"], r["game_id"]))


TEAMS = sorted({t for r in log(2019) for t in (r["home"], r["away"])})
IX = {t: i for i, t in enumerate(TEAMS)}


def ordinal(d):
    return date.fromisoformat(d).toordinal()


@lru_cache(None)
def season(s):
    """Everything about a season's games that no prior changes."""
    rows = log(s)
    g = {k: np.array([f(r) for r in rows]) for k, f in {
        "day": lambda r: ordinal(r["date"]), "h": lambda r: IX[r["home"]], "a": lambda r: IX[r["away"]],
        "neutral": lambda r: r["neutral"], "type": lambda r: r["season_type"], "periods": lambda r: r["periods"],
        "hp": lambda r: float(r["h_pts"]), "ap": lambda r: float(r["a_pts"]), "box": gamelog.has_box,
        "poss": lambda r: (rt.possessions(r, "h") + rt.possessions(r, "a")) / 2 if gamelog.has_box(r) else np.nan}.items()}
    g["pace"] = np.array([rt.pace(p, n) for p, n in zip(g["poss"], g["periods"])])
    g["margin"], g["total"] = g["hp"] - g["ap"], g["hp"] + g["ap"]
    played, rest = defaultdict(list), []
    for h, a, d in zip(g["h"], g["a"], g["day"]):
        rest.append([d - x - 1 if (x := max((x for x in played[t] if x < d), default=None)) is not None else None for t in (h, a)])
        played[h].append(d)
        played[a].append(d)
    f = [edge.features(0.0, 0.0, hr, ar, t == 3) for (hr, ar), t in zip(rest, g["type"])]
    g["b2b"], g["rest"] = np.array([m[1] for m, _ in f]), np.array([m[2] for m, _ in f])
    g["n_b2b"], g["po"] = np.array([t[2] for _, t in f]), np.array([t[3] for _, t in f])
    g["early"] = g["day"] < g["day"].min() + EARLY_DAYS
    return g


def recency(age, curve):
    full, at, floor = curve
    return np.where(age <= full, 1.0, np.maximum(floor, 1 - (1 - floor) * (age - full) / (at - full)))


def sides(g, m):
    """Each game twice, from each team's side: team, opponent, venue, points for and against."""
    v = np.where(g["neutral"][m], 0, 1)
    return (np.r_[g["h"][m], g["a"][m]], np.r_[g["a"][m], g["h"][m]], np.r_[v, -v],
            np.r_[g["hp"][m], g["ap"][m]], np.r_[g["ap"][m], g["hp"][m]])


# --- the live engine, many priors at once ------------------------------------------

def morning(s, asof, priors, w0, warm=None):
    """`ratings.compute`'s fixed point for V priors (V x 3 x 30), each worth w0[v] games."""
    g = season(s)
    m = (g["day"] < asof) & g["box"]
    w0 = np.asarray(w0, float)[:, None]
    lg_e, lg_t = priors[:, 0].mean(1, keepdims=True), priors[:, 2].mean(1, keepdims=True)
    M = np.zeros((3, 30, 30))
    sw = swt = np.zeros(30)
    if m.any():
        t, u, v, pf, pa = sides(g, m)
        age, poss, pace = asof - np.r_[g["day"][m], g["day"][m]], np.r_[g["poss"][m], g["poss"][m]], np.r_[g["pace"][m], g["pace"][m]]
        w, wt = recency(age, C.RECENCY), recency(age, C.RECENCY_TEMPO)
        lg_e, lg_t = np.full_like(lg_e, 100 * pf.sum() / poss.sum()), np.full_like(lg_t, g["pace"][m].mean())
        for k, x in enumerate((w * 100 * pf / poss / (1 + v * C.HCA_EFF) ** 2, w * 100 * pa / poss / (1 - v * C.HCA_EFF) ** 2, wt * pace)):
            np.add.at(M[k], (t, u), x)
        sw, swt = np.bincount(t, w, 30), np.bincount(t, wt, 30)
    o, d, tp = (x.copy() for x in (warm if warm is not None else priors.transpose(1, 0, 2)))
    po, pd, pt = priors[:, 0], priors[:, 1], priors[:, 2]
    for _ in range(rt.SOLVE_MAX):
        no = np.sqrt(o * (w0 * po + lg_e * ((1 / d) @ M[0].T)) / (w0 + sw))
        nd = np.sqrt(d * (w0 * pd + lg_e * ((1 / o) @ M[1].T)) / (w0 + sw))
        nt = np.sqrt(tp * (w0 * pt + lg_t * ((1 / tp) @ M[2].T)) / (w0 + swt))
        moved = max(abs(no - o).max(), abs(nd - d).max(), abs(nt - tp).max())
        o, d, tp = no, nd, nt
        if moved < 1e-5:
            break
    return np.stack([o, d, tp])


def replay(s, priors, w0, lag=0):
    """(margins, totals) of the live formulas, V x games. lag=1: ratings of the morning before (the opener's view)."""
    g, V = season(s), len(priors)
    margin, base, league = (np.zeros((V, len(g["day"]))) for _ in range(3))
    warm = None
    for day in np.unique(g["day"]):
        warm = morning(s, day - lag, priors, w0, warm)
        o, d, t = np.round(warm, 2)
        i = np.flatnonzero(g["day"] == day)
        h, a, k = g["h"][i], g["a"][i], np.where(g["neutral"][i], 0.0, C.HCA_EFF)
        le, lt = o.mean(1, keepdims=True), t.mean(1, keepdims=True)
        poss = t[:, h] * t[:, a] / lt
        hp = o[:, h] * (1 + k) * d[:, a] * (1 + k) / le * poss / 100
        ap = o[:, a] * (1 - k) * d[:, h] * (1 - k) / le * poss / 100
        margin[:, i], base[:, i], league[:, i] = hp - ap, hp + ap, 2 * le * lt / 100
    b, c = edge.PARAMS["margin"], edge.PARAMS["total"]
    margin = b[0] * margin + b[1] * g["b2b"] + b[2] * g["rest"]
    total = league + c[0] + c[1] * (base - league) + c[2] * g["n_b2b"] + c[3] * g["po"]
    miss = g["total"] - total
    out = total.copy()
    for day in np.unique(g["day"]):  # `edge.recent_miss`
        e = g["day"] < day - lag
        w = 0.5 ** ((day - lag - g["day"][e]) / edge.MISS_HALF_LIFE)
        out[:, g["day"] == day] += ((miss[:, e] @ w) / (w.sum() + edge.MISS_SHRINK))[:, None]
    return margin, out


# --- what a season says about a team --------------------------------------------------

def score_ratings(s, box_only=False):
    """(offense, defense, late offense, late defense) in points per 48 above average, from scores alone."""
    g = season(s)
    m = g["box"] if box_only else np.ones(len(g["day"]), bool)
    t, u, v, pf, _ = sides(g, m)
    day, per = np.r_[g["day"][m], g["day"][m]], np.r_[g["periods"][m], g["periods"][m]]
    y = pf * C.GAME_MINUTES / (C.GAME_MINUTES + C.OT_MINUTES * np.maximum(0, per - C.REGULATION_PERIODS))
    X = np.zeros((len(y), 62))
    n = np.arange(len(y))
    X[n, t], X[n, 30 + u], X[n, 60], X[n, 61] = 1, 1, 1, v
    w = np.sqrt(recency(gamelog.season_days(s)[1].toordinal() + 1 - day, C.RECENCY))
    b = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)[0]
    seen = np.bincount(t, minlength=30) > 0
    o, d = (np.where(seen, x - x[seen].mean(), np.nan) for x in (b[:30], b[30:60]))
    adj_o = y - np.nan_to_num(d)[u] - b[61] * v                     # what the team scored, opponent and venue removed
    adj_d = np.empty_like(y)
    half = len(y) // 2
    other = np.r_[n[half:], n[:half]]                               # the same game from the opponent's side
    adj_d[:] = y[other] - np.nan_to_num(o)[u] + b[61] * v
    reg = np.r_[g["type"][m], g["type"][m]] == 2
    return o, d, late(t, day, reg, adj_o), late(t, day, reg, adj_d)


def late(t, day, reg, x):
    """Last LATE_GAMES regular-season games minus the whole regular season, per team, averaged to zero."""
    out = np.full(30, np.nan)
    for k in range(30):
        i = np.flatnonzero((t == k) & reg)
        if len(i):
            i = i[np.argsort(day[i], kind="stable")]
            out[k] = x[i[-LATE_GAMES:]].mean() - x[i].mean()
    return out - np.nanmean(out)


def box_ratings(s):
    """Data-only finals from box scores: (3 x 30 gaps from average, 3 x 30 late form, league efficiency, league pace)."""
    fin = rt.compute(log(s), gamelog.season_days(s)[1] + timedelta(days=1), {})
    R = np.full((3, 30), np.nan)
    for name, p in fin.items():
        R[:, IX[name]] = [p[k] for k in DIMS]
    le, lt = np.nanmean(R[0]), np.nanmean(R[2])
    F = R - np.array([le, np.nanmean(R[1]), lt])[:, None]
    g = season(s)
    m = g["box"]
    t, u, v, pf, pa = sides(g, m)
    poss, pace = np.r_[g["poss"][m], g["poss"][m]], np.r_[g["pace"][m], g["pace"][m]]
    day, reg = np.r_[g["day"][m], g["day"][m]], np.r_[g["type"][m], g["type"][m]] == 2
    L = np.stack([late(t, day, reg, 100 * pf / poss / (1 + v * C.HCA_EFF) ** 2 * le / R[1][u]),
                  late(t, day, reg, 100 * pa / poss / (1 - v * C.HCA_EFF) ** 2 * le / R[0][u]),
                  late(t, day, reg, pace * lt / R[2][u])])
    return F, L, le, lt


def finishes(s):
    """Regular-season win share, place in the league (1 best), playoff rounds played (5 = champion)."""
    g = season(s)
    reg = g["type"] == 2
    win, mar, n = np.zeros(30), np.zeros(30), np.zeros(30)
    for h, a, m in zip(g["h"][reg], g["a"][reg], g["margin"][reg]):
        win[h if m > 0 else a] += 1
        mar[h] += m
        mar[a] -= m
        n[h] += 1
        n[a] += 1
    share = win / n
    place = np.empty(30)
    place[np.lexsort((-mar / n, -share))] = np.arange(1, 31)
    met = defaultdict(set)
    po = np.flatnonzero(g["type"] == 3)
    for i in po:
        met[g["h"][i]].add(g["a"][i])
        met[g["a"][i]].add(g["h"][i])
    rounds = np.array([len(met[k]) for k in range(30)], float)
    if len(po):
        f = po[-1]
        rounds[g["h"][f] if g["margin"][f] > 0 else g["a"][f]] = 5
    return share, place, rounds


@lru_cache(None)
def past(s):
    """One season's record: box ratings where they exist, score-only ratings, finishes."""
    out = {"score": score_ratings(s), "fin": finishes(s)}
    if s not in SCORE_ONLY:
        out["box"] = box_ratings(s)
        out["pair"] = (np.stack(out["score"][:2]), out["box"][0])
    elif s != 2018:
        out["pair"] = (np.stack(score_ratings(s, True)[:2]), box_ratings(s)[0])
        out["level"] = box_ratings(s)[2:]
    return out


@lru_cache(None)
def link(S):
    """Points ratings -> AdjO, AdjD, pace, from seasons before S that have both."""
    pairs = [past(s)["pair"] for s in range(FIRST, S) if "pair" in past(s)]
    X, Y = np.concatenate([p[0] for p in pairs], 1), np.concatenate([p[1] for p in pairs], 1)
    ok = ~np.isnan(X).any(0) & ~np.isnan(Y).any(0)
    X, Y = X[:, ok], Y[:, ok]
    L = np.zeros((3, 2))
    L[0] = np.linalg.lstsq(X.T, Y[0], rcond=None)[0]
    L[1] = np.linalg.lstsq(X.T, Y[1], rcond=None)[0]
    L[2] = (X.sum(0) @ Y[2]) / (X.sum(0) @ X.sum(0))
    fit = L @ X
    return L, [float(np.corrcoef(a, b)[0, 1]) for a, b in zip([*fit, fit[0] - fit[1]], [*Y, Y[0] - Y[1]])], int(ok.sum())


def final(s, S):
    """Season s's final ratings and late form as known before season S (gaps from average, 3 x 30)."""
    p = past(s)
    if "box" in p:
        return p["box"][0], p["box"][1]
    L = link(S)[0]
    return L @ np.stack(p["score"][:2]), L @ np.stack(p["score"][2:])


def level(s):
    """League efficiency and pace at the end of season s; 2018 takes 2017's pace, its boxes are corrupt."""
    if "box" in past(s):
        return past(s)["box"][2:]
    pace = past(2017)["level"][1]
    g = season(s)
    ot = C.GAME_MINUTES + C.OT_MINUTES * np.maximum(0, g["periods"] - C.REGULATION_PERIODS)
    return 100 * g["total"].sum() / (2 * pace * (ot / C.GAME_MINUTES).sum()), pace


# --- history -> prior ---------------------------------------------------------------------

def center(x):
    return x - x.mean()


def inputs(T, S, groups, dim):
    """The chosen groups' inputs for season T, one row a team, knowing only seasons before T (scales linked as of S)."""
    F = [final(T - k, S)[0][dim] for k in range(1, min(4, T - FIRST) + 1)]
    share, place, rounds = past(T - 1)["fin"]
    out = {}
    if "ratings" in groups:
        w = np.array([3.0, 2.0, 1.0])[:len(F) - 1]
        out["last season"], out["2-4 back"] = F[0], np.tensordot(w / w.sum(), np.stack(F[1:]), 1)
    if "share" in groups:                                             # diagnostic: group 1 without the older seasons
        out["last season"] = F[0]
    if "finish" in groups and dim < 2:
        out["win share"], out["place"] = share, -place
    if "trend" in groups:
        x = -np.arange(len(F), dtype=float)                           # last season is the latest point
        x -= x.mean()
        out["trend"] = np.tensordot(x / (x @ x), np.stack(F), 1)
    if "late form" in groups:
        out["late form"] = final(T - 1, S)[1][dim]
    if "playoffs" in groups and dim < 2:
        out["playoffs"] = rounds
    if "franchise" in groups:
        out["franchise"] = np.mean([final(s, S)[0][dim] for s in range(FIRST, T)], 0)
    return list(out), (np.stack([center(v) for v in out.values()], 1) if out else np.zeros((30, 0)))


@lru_cache(None)
def coefs(S, groups, dim):
    """(input names, SDs, ridge coefficients on scaled inputs) from target seasons 2018 to S-1."""
    X, y = [], []
    for T in range(2018, S):
        names, x = inputs(T, S, groups, dim)
        X.append(x)
        y.append(final(T, S)[0][dim] - LIVE_SHARE * final(T - 1, S)[0][dim])
    X, y = np.concatenate(X), np.concatenate(y)
    sd = X.std(0)
    Z = X / sd
    return names, sd, np.linalg.solve(Z.T @ Z + LAMBDA * np.eye(Z.shape[1]), Z.T @ y)


def predict(S, groups=()):
    """Season S's starting ratings as gaps from average, 3 x 30. No groups = the live recipe."""
    P = LIVE_SHARE * final(S - 1, S)[0]
    for dim in range(3) if groups else ():
        x = inputs(S, S, groups, dim)[1]
        if x.shape[1]:
            _, sd, b = coefs(S, groups, dim)
            P[dim] = P[dim] + (x / sd) @ b
    return P


def prior(S, groups=()):
    le, lt = level(S - 1)
    return np.round(predict(S, tuple(groups)) + np.array([le, le, lt])[:, None], 2)


# --- grading ---------------------------------------------------------------------------------

def grade(seasons, variants, lag=0):
    """{season: (margins, totals)} for (groups, games) variants."""
    return {s: replay(s, np.stack([prior(s, g) for g, _ in variants]), [w for _, w in variants], lag) for s in seasons}


def sqdiff(res, what, seasons, v, base=0, early=False):
    """Per game: squared error of variant v minus the base's; the day; the two team-seasons."""
    d, day, h, a = [], [], [], []
    for s in seasons:
        g, p = season(s), res[s][what == "total"]
        m = g["early"] if early else np.ones(len(g["day"]), bool)
        e = (g[what] - p) ** 2
        d.append((e[v] - e[base])[m])
        day.append(g["day"][m])
        h.append(g["h"][m] + 100 * s)
        a.append(g["a"][m] + 100 * s)
    return map(np.concatenate, (d, day, h, a))


def boot(d, *clusters, seed=1223):
    """Mean of d with its 95% range, whole clusters resampled. Two clusters: a game is split between its teams."""
    d = np.concatenate([d / len(clusters)] * len(clusters))
    n = np.full(len(d), 1 / len(clusters))
    ix = np.unique(np.concatenate(clusters), return_inverse=True)[1]
    s, c = np.bincount(ix, d), np.bincount(ix, n)
    pick = np.random.default_rng(seed).integers(0, len(s), (SIMS, len(s)))
    lo, hi = np.percentile(s[pick].sum(1) / c[pick].sum(1), [2.5, 97.5])
    return d.sum() / n.sum(), lo, hi


def rng(t, p=2):
    return f"{t[0]:+.{p}f} [{t[1]:+.{p}f}, {t[2]:+.{p}f}]"


def mse(res, what, seasons, v, early=False):
    e = np.concatenate([((season(s)[what] - res[s][what == "total"][v]) ** 2)[season(s)["early"] if early else slice(None)] for s in seasons])
    return e.mean()


# --- step one: predicting the final rating ------------------------------------------------------

def step_one(seasons, sets):
    """RMSE of the predicted final rating (net = offense minus defense, and pace) for each set of groups."""
    n = 30 * len(seasons)
    print(f"\nSTEP ONE. How far the preseason number misses a team's final rating (RMSE), {seasons[0]}-{seasons[-1]}, {n} team-seasons")
    print(f"{'':<34}{'net':>7}{'offense':>9}{'defense':>9}{'pace':>7}   net by season")
    for name, g in sets:
        E = {s: predict(s, g) - final(s, s + 1)[0] for s in seasons}
        A = np.concatenate(list(E.values()), 1)
        q = lambda x: np.sqrt((x ** 2).mean())  # noqa: E731
        print(f"{name:<34}{q(A[0] - A[1]):7.3f}{q(A[0]):9.3f}{q(A[1]):9.3f}{q(A[2]):7.3f}   " + " ".join(f"{s} {q(e[0] - e[1]):.2f}" for s, e in E.items()))


def carry(last_target):
    """How a final net rating goes with those one to four seasons before it."""
    print(f"\nHow final net ratings carry over (targets to {last_target}):")
    net = lambda s: (lambda f: f[0] - f[1])(final(s, last_target + 1)[0])  # noqa: E731
    for k in range(1, 5):
        x, y = (np.concatenate([net(T - j) for T in range(FIRST + k, last_target + 1)]) for j in (k, 0))
        print(f"  {k} back: correlation {np.corrcoef(x, y)[0, 1]:+.2f}, share kept {x @ y / (x @ x):.2f} ({len(x)} team-seasons)")


# --- selection ----------------------------------------------------------------------------------------

@lru_cache(None)
def choose(verbose=False):
    say = print if verbose else (lambda *a, **k: None)
    E = list(EXPLORE)
    n = sum(len(season(s)["day"]) for s in E)
    alone = [("last season's share refit", ("share",))] + [(g + " alone", (g,)) for g in GROUPS]
    res = grade(E, [((), 10)] + [(g, 10) for _, g in alone])
    base, base60 = mse(res, "margin", E, 0), mse(res, "margin", E, 0, True)
    say(f"\nSTEP TWO, explore {E[0]}-{E[-1]}: squared error of the live margin over {n} games. Live prior: {base:.3f} (first 60 days {base60:.3f})")
    say(f"{'change against the live prior':<34}{'all games':<28}{'first 60 days':<28}{'total, all games':<28}by season")

    def line(name, r, v, against=0):
        a, b, c = (boot(*list(sqdiff(r, w, E, v, against, e))[:2]) for w, e in (("margin", False), ("margin", True), ("total", False)))
        by = " ".join(f"{s} {next(iter(sqdiff(r, 'margin', [s], v, against))).mean():+.2f}" for s in E)
        say(f"{name:<34}{rng(a, 3):<28}{rng(b, 3):<28}{rng(c, 3):<28}{by}")
    for i, (name, _) in enumerate(alone, 1):
        line(name, res, i)
    say("\nOne at a time, in order (each line against the live prior):")
    kept, best = (), base
    for g in GROUPS:
        r = grade(E, [((), 10), (kept + (g,), 10)])
        got = mse(r, "margin", E, 1)
        line("+ " + g, r, 1)
        ok = got < best
        say(f"    {best:.4f} -> {got:.4f}: {'kept' if ok else 'dropped'}")
        if ok:
            kept, best = kept + (g,), got
    if not kept:
        return kept, 10
    r = grade(E, [((), 10)] + [(kept, w) for w in SIZES] + [((), w) for w in SIZES])
    say(f"\nKept: {', '.join(kept)}. Games the prior is worth (margin squared error, all explore games; first 60 days):")
    for i, w in enumerate(SIZES, 1):
        j = i + len(SIZES)
        say(f"  {w:>4}: new {mse(r, 'margin', E, i):.3f} ({mse(r, 'margin', E, i, True):.3f})   live recipe {mse(r, 'margin', E, j):.3f} ({mse(r, 'margin', E, j, True):.3f})"
            f"   total: new {mse(r, 'total', E, i):.2f}, live {mse(r, 'total', E, j):.2f}")
    size = SIZES[int(np.argmin([mse(r, "margin", E, i) for i in range(1, len(SIZES) + 1)]))]
    say(f"Chosen: {', '.join(kept)}, worth {size} games")
    line("the choice", r, 1 + SIZES.index(size))
    return kept, size


def show_coefs(groups, seasons):
    print("\nCoefficients by season they are used in (points per point for ratings; the live recipe is 0.60 of last season and nothing else):")
    for dim, label in enumerate(("offense", "defense", "pace")):
        names = inputs(2020, 2020, groups, dim)[0]
        for j, nm in enumerate(names):
            print(f"  {label:<8}{nm:<12}" + " ".join(f"{s}: {coefs(s, groups, dim)[2][j] / coefs(s, groups, dim)[1][j] + (LIVE_SHARE if nm == 'last season' else 0):+.3f}" for s in seasons))


def explore():
    for S in (2019, 2024):
        _, r, k = link(S)
        print(f"Score-only scale as of {S}: correlation with the box ratings: offense {r[0]:.2f}, defense {r[1]:.2f}, pace {r[2]:.2f}, net {r[3]:.3f} ({k} team-seasons)")
    carry(2023)
    cum = [("+ " + g, GROUPS[:i + 1]) for i, g in enumerate(GROUPS)]
    step_one(list(EXPLORE), [("live: 0.6 x last season", ()), ("last season's share refit", ("share",))] + [(g + " alone", (g,)) for g in GROUPS] + cum)
    kept, _ = choose(True)
    show_coefs(kept or GROUPS, EXPLORE)


def holdout():
    kept, size = choose()
    if not kept:
        return print("No group kept on explore. Dead; 2024-2027 not opened.")
    print(f"Chosen on explore: {', '.join(kept)}, worth {size} games")
    H = list(HOLDOUT)
    res = grade(H, [((), 10), (kept, size), (kept, 10), ((), size)])
    for what, early, title in (("margin", False, "MARGIN, all games"), ("margin", True, f"MARGIN, first {EARLY_DAYS} days"),
                               ("total", False, "TOTAL, all games"), ("total", True, f"TOTAL, first {EARLY_DAYS} days")):
        print(f"\n{title}\n{'':<14}{'games':>6}{'live':>9}{'new':>9}   change [95%, days]         [95%, team-seasons]        history at 10 games   live recipe at {size} games")
        for name, S in [(str(s), [s]) for s in H] + [("all", H), ("without 2027", H[:-1])]:
            d, day, h, a = sqdiff(res, what, S, 1, 0, early)
            c, k = (next(iter(sqdiff(res, what, S, v, 0, early))).mean() for v in (2, 3))
            print(f"{name:<14}{len(d):>6}{mse(res, what, S, 0, early):>9.2f}{mse(res, what, S, 1, early):>9.2f}   {rng(boot(d, day)):<27}{rng(boot(d, h, a)):<27}{c:+.2f}   {k:+22.2f}")
    show_coefs(kept, range(2019, 2028))
    step_one([2024, 2025, 2026], [("live: 0.6 x last season", ()), ("the choice", kept)] + [(g + " alone", (g,)) for g in GROUPS])


def slope(x, y):
    """Slope of y on x with a 95% interval (as `model_edge.gap_share`)."""
    x, y = np.asarray(x), np.asarray(y)
    dx, dy = x - x.mean(), y - y.mean()
    b = dx @ dy / (dx @ dx)
    se = np.sqrt(((dy - b * dx) ** 2).sum() / (len(x) - 2) / (dx @ dx))
    return b, b - 1.96 * se, b + 1.96 * se


def market():
    kept, size = choose()
    if not kept:
        return print("No group kept on explore.")
    V = [((), 10), (kept, size)]
    now, eve = grade([*EXPLORE, *DK], V), grade(DK, V, lag=1)
    print("Gap share: 0 = the line knows everything we do, 1 = trust us fully. 'the change' = slope of the line's miss on new minus old.")
    print(f"{'':<46}{'n':>6}  {'live prior':<23}{'new prior':<23}{'the change':<23}{'line moved with the change':<26}")
    for label, S, which, res in (("consensus close 2019-23", EXPLORE, "close", now), ("DraftKings close 2026-27", DK, "close", now),
                                 ("DraftKings open 2026-27, evening before", DK, "open", eve)):
        for what, mk in (("margin", "spread"), ("total", "total")):
            for early in (False, True):
                X = []
                for s in S:
                    g, p = season(s), res[s][what == "total"]
                    for i, r in enumerate(log(s)):
                        f, L = r["line_flag"] or "", r[f"{which}_{mk}"]
                        bad = {"close": "close_" in f if mk == "spread" else False,
                               "open": ("open_side" in f or "open_flip" in f) if mk == "spread" else "open_total" in f}[which]
                        if L is None or bad or (early and not g["early"][i]):
                            continue
                        L = -L if mk == "spread" else L
                        X.append((p[0, i] - L, p[1, i] - L, p[1, i] - p[0, i], g[what][i] - L, L - p[0, i]))
                X = np.array(X).T
                print(f"{label + ', ' + mk + (', 60 days' if early else ''):<46}"[:46] + f"{X.shape[1]:>6}  " + "".join(f"{rng(slope(X[k], X[3])):<23}" for k in range(3)) + rng(slope(X[2], X[4])))


def now():
    kept, size = choose()
    if not kept:
        kept, size = GROUPS, 10
        print("No group kept; shown with all groups, for interest only.")
    P = np.stack([prior(2027), prior(2027, kept)])
    today = season(2027)["day"].max() + 1
    R = np.round(morning(2027, today, P, [10, size]), 2)
    share, place, rounds = past(2026)["fin"]
    print(f"2027 prior and the ratings of {date.fromordinal(int(today))}: live, then {', '.join(kept)} at {size} games")
    pn, rn = P[:, 0] - P[:, 1], R[0] - R[1]
    rank = lambda x: (-x).argsort().argsort() + 1  # noqa: E731
    print(f"{'':<26}{'2026':>10}{'prior net':>18}{'change':>8}{'net today':>18}{'change':>8}{'rank':>9}")
    for i in np.argsort(-(pn[1] - pn[0])):
        print(f"{TEAMS[i]:<26}{share[i]:>6.3f} {place[i]:>3.0f}{pn[0, i]:>9.2f} ->{pn[1, i]:>6.2f}{pn[1, i] - pn[0, i]:>+8.2f}{rn[0, i]:>9.2f} ->{rn[1, i]:>6.2f}{rn[1, i] - rn[0, i]:>+8.2f}{rank(rn[0])[i]:>5} ->{rank(rn[1])[i]:>2}")
    show_coefs(kept, [2027])


def after():
    """Made after the first run. What history adds at an equal prior size, when in the season it shows, what a perfect
    prior would be worth, the penalty's effect on explore, and what teams did next by finish and by trend."""
    global LAMBDA
    kept, size = choose()
    print(f"History ({', '.join(kept)}) against the live recipe, both worth the same games [95%, days]")
    V = [((), 10), (kept, 10), ((), size), (kept, size)]
    E, H = list(EXPLORE), list(HOLDOUT)
    res = grade([*E, *H], V)
    for name, S in (("explore", E), ("holdout", H)):
        for v, b, w in ((1, 0, 10), (3, 2, size)):
            print(f"  {name}, {w} games: margin all {rng(boot(*list(sqdiff(res, 'margin', S, v, b))[:2]))}, first 60 days {rng(boot(*list(sqdiff(res, 'margin', S, v, b, True))[:2]))},"
                  f" total all {rng(boot(*list(sqdiff(res, 'total', S, v, b))[:2]))}")
        print(f"  {name}, live recipe at {size} games against 10: margin all {rng(boot(*list(sqdiff(res, 'margin', S, 2, 0))[:2]))}, first 60 days {rng(boot(*list(sqdiff(res, 'margin', S, 2, 0, True))[:2]))}")
    print("\nA perfect prior (this season's own final rating, which nobody can know), 10 games, against the live prior:")
    for name, S in (("2019-2023", E), ("2024-2026", H[:-1])):
        r = {}
        for s in S:
            le, lt = level(s - 1)
            r[s] = replay(s, np.stack([prior(s), final(s, s + 1)[0] + np.array([le, le, lt])[:, None]]), [10, 10])
        print(f"  {name}: margin all {rng(boot(*list(sqdiff(r, 'margin', S, 1))[:2]))}, first 60 days {rng(boot(*list(sqdiff(r, 'margin', S, 1, 0, True))[:2]))}")
    print("\nAll six groups at 10 games on explore under other penalties (60 was registered):")
    for lam in (10.0, 30.0, 60.0, 120.0, 300.0):
        LAMBDA = lam
        coefs.cache_clear()
        r = grade(E, [((), 10), (GROUPS, 10), (("ratings",), 10)])
        print(f"  {lam:>5.0f}: all six {next(iter(sqdiff(r, 'margin', E, 1))).mean():+.3f} (first 60 days {next(iter(sqdiff(r, 'margin', E, 1, 0, True))).mean():+.3f}), ratings one to four back only {next(iter(sqdiff(r, 'margin', E, 2))).mean():+.3f}")
    LAMBDA = 60.0
    coefs.cache_clear()
    net = {s: (lambda f: f[0] - f[1])(final(s, LAST)[0]) for s in range(FIRST, LAST)}
    T = range(2018, LAST)
    now_, nxt, bef = (np.concatenate([net[t - k] for t in T]) for k in (1, 0, 2))
    place, rounds = (np.concatenate([past(t - 1)["fin"][k] for t in T]) for k in (1, 2))
    print(f"\nWhat teams did next, {T[0]}-{T[-1]} ({len(nxt)} team-seasons): net rating against average, points per 100 possessions")
    print(f"{'':<30}{'teams':>6}{'that season':>13}{'season before':>15}{'next season':>13}{'live prior':>12}   next minus live prior [95%]")
    move = now_ - bef
    for name, m in (("finished 1-5", place <= 5), ("finished 6-10", (place > 5) & (place <= 10)), ("finished 11-20", (place > 10) & (place <= 20)),
                    ("finished 21-25", (place > 20) & (place <= 25)), ("finished 26-30", place > 25), ("improved by 4 or more", move >= 4),
                    ("fell by 4 or more", move <= -4), ("between", abs(move) < 4), ("champion", rounds == 5), ("missed the playoffs", rounds == 0)):
        r = nxt[m] - LIVE_SHARE * now_[m]
        se = r.std(ddof=1) / np.sqrt(m.sum())
        print(f"{name:<30}{m.sum():>6}{now_[m].mean():>+13.1f}{bef[m].mean():>+15.1f}{nxt[m].mean():>+13.1f}{LIVE_SHARE * now_[m].mean():>+12.1f}   {rng((r.mean(), r.mean() - 1.96 * se, r.mean() + 1.96 * se), 1)}")
    carry(2026)


def check():
    """The fast engine against `ratings.compute` + `edge.project` through lab.backtest, and the live 2027 prior file."""
    from lab.backtest import table
    from lab.studies.league_level import corrections
    for s in (2020, 2027):
        rows = {r["game_id"]: r for r in table([s], workers=1)}
        m, t = (x[0] for x in replay(s, prior(s)[None], [10]))
        ours, b = [], edge.PARAMS
        for r in rows.values():
            fm, ft = edge.features(r["eff_margin"], r["eff_total"], r["h_rest"], r["a_rest"], r["season_type"] == 3)
            lv = 2 * r["lg_eff"] * r["lg_tempo"] / 100
            ft[1] -= lv
            ours.append((sum(x * y for x, y in zip(b["margin"], fm)), lv + sum(x * y for x, y in zip(b["total"], ft))))
        base = {g: o[1] for g, o in zip(rows, ours)}
        c = corrections(list(rows.values()), base, edge.MISS_HALF_LIFE, edge.MISS_SHRINK)
        ix = {r["game_id"]: i for i, r in enumerate(log(s))}
        dm = max(abs(o[0] - m[ix[g]]) for g, o in zip(rows, ours))
        dt = max(abs(o[1] + c[rows[g]["date"]] - t[ix[g]]) for g, o in zip(rows, ours))
        print(f"{s}: {len(rows)} games, largest difference: margin {dm:.3f}, total {dt:.3f}")
        csv = rt.load_prior(s)
        print(f"   prior against quant/data/priors/{s}.csv: largest difference {max(abs(csv[t][k] - prior(s)[j, IX[t]]) for t in TEAMS for j, k in enumerate(DIMS)):.3f}")
    for s in range(FIRST, 2027):
        share, place, rounds = past(s)["fin"]
        order = np.argsort(place)
        print(s, "best three by record:", ", ".join(f"{TEAMS[i]} {share[i]:.3f}" for i in order[:3]), "| champion:", TEAMS[int(np.argmax(rounds))],
              "| teams by rounds played 0-5:", np.bincount(rounds.astype(int), minlength=6).tolist())


if __name__ == "__main__":
    {"check": check, "holdout": holdout, "market": market, "now": now, "after": after}.get((sys.argv[1:] or [""])[0], explore)()
