"""Parlay test B on the NBA desk: can we pick legs worth more than their price, and what does stacking them do?

Registered in lab/IDEAS.md ("Moneyline parlays"). These exact rules were written 2026-12-23 before any return was computed;
only coverage, the size of the cut and how far the providers' prices sit apart had been looked at.

    python -m lab.studies.parlay_picks explore    # every setting on explore, one kept per rule
    python -m lab.studies.parlay_picks            # the kept settings on the holdout (looked at once)
    python -m lab.studies.parlay_picks after      # checks made after the first run

THE RULES. One side a game at most. Everything is known before tip.

Our win chance. The efficiency margin comes from the ratings of that morning (`lab.backtest.table`), rest from the schedule. For season S
the edge margin's three coefficients (`model_edge.fit`) are refit on every earlier season with ratings (2019 ... S-1), never on S or later, so no
season grades its own fit. 2019 has no earlier season to fit on (2016-2018 have no usable ratings), so rules 1 and 2 start in 2020. Win chance = normal(margin / s), with s the one number that best fits (likelihood) those same
earlier seasons' results. For a bet at the opener the ratings stop two mornings before the game (`honest_opener.evening_proj`),
because the opener posts the evening before. A game where our margin is more than 7 points from the spread is skipped (the desk's
MAX_RAW_EDGE: that is missing news). The 2020 bubble (from 2020-07-30) is left out of rules 1, 2 and 5: nobody was at home.
Known leak, small: how the ratings weigh recency, the prior and home court was tuned on seasons that include some of these.

1 worth      our win chance makes the leg worth 0%, 2% or 5% or more at its price.             Settings: 0%, 2%, 5%
2 liked      favorites -150 to -500 whose spread our margin beats by 2+ points.                One setting, the registered one
3 longer     the consensus price beats another provider's fair chance by 2% or more; the other
             is teamrankings (the only one with prices in both explore and holdout), cut taken
             out by the power method. One game, one side.                                      Settings: 2%, 5%
4 shorten    DraftKings' opener, on the side whose fair chance we expect to rise by the close.
             Ridge regression (penalty 50, as in predicted_move) of the move in normal scores
             on: our efficiency margin against the opening moneyline, what the schedule adds,
             the opening spread against the opening moneyline, and the opening moneyline.
             Refit every day on games up to two days before, after 300 games.                  Settings: +0.5, +1, +2 points of chance
5 situations a  rested home favorite (1+ days off), visitor on a back-to-back: a tired team
                loses the last quarter, which costs it wins more than it costs points
             b  playoff home favorite: short rotations and full-minute stars should make the
                better team win more often than the regular season's prices teach
             c  rested home underdog, visitor on a back-to-back: visitors rest their stars on
                those nights, announced late, so the price may hold only part of it
             d  favorite of -150 or shorter with a total in the lowest third of the season's
                so far (after 100 games): fewer points, less luck, so the same spread should
                win more often than a fixed spread-to-price table says                         Setting: the best one of a-d

ENTRY PRICES. Rules 1, 2, 3, 5: the closing moneyline (consensus 2018-2023, DraftKings 2026-27). Rule 4: DraftKings' opener. The setting
kept for rules 1, 2 and 5 is also read at DraftKings' opener, 2026-27, as a second entry (worth at the close and real return).

EXPLORE. 2018-2021 for rules 3 and 5, 2020-2021 for 1 and 2 (see above), 2026 for rule 4. Kept: the setting with the best average
return of a single leg among those with 100+ legs (rule 4: best worth at the closing price, which is far less noisy). A rule keeps its best
setting even if that loses, so five rules are always carried.
HOLDOUT. 2022, 2023, 2026, 2027 (rule 3: 2022-23, there is no second provider after; rule 4: 2027), looked at once.

READINGS. Five rules plus three opener readings make 8 tests, so the widened range is 99.4% (1 - 0.05/8), from whole days resampled.
PASS. Single-leg return above zero over its whole widened range in the holdout, and above zero on average at DraftKings alone. Rule 3 has no
DraftKings reading, so it can be a lead at most. Also shown: tickets of 2, 3, 4 and 6 legs (`parlay_kit.stack`), wins against the fair
closing chance (power method, and an even split of the cut), worth at the close for opener bets.
PRICE BAND IN DISGUISE. Each rule's return minus the return of every side in the same price band (`parlay_kit.BANDS`), same seasons and
same book, weighted to the rule's own mix of bands, days resampled together.
LUCK. If every game were a coin weighted at its fair closing chance, how often would the best of the 8 readings look as good as it did?
WHY OR WHY NOT. How much weight results put on our win chance beside the closing price (logistic regression), explore and holdout.
"""
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from statistics import NormalDist

import numpy as np

from lab import backtest as BT, fetched, lines
from lab.studies import honest_opener as HO, parlay_data as D, parlay_kit as K
from lab.studies.model_edge import fit, predict
from lab.studies.predicted_move import ridge
from quant import config as C
from quant.data import gamelog

N, TESTS, MIN_LEGS, BURN, REPS = NormalDist(), 8, 100, 300, 10000
SITES = ("home", "away")
SETTINGS = {"1 worth": (0.0, 0.02, 0.05), "2 liked": (2.0,), "3 longer": (0.02, 0.05), "4 shorten": (0.005, 0.01, 0.02),
            "5 situations": ("a rested home favorite v b2b", "b playoff home favorite", "c rested home dog v b2b", "d favorite, low total")}
EXPLORE = {"1 worth": (2020, 2021), "2 liked": (2020, 2021), "3 longer": K.EXPLORE, "4 shorten": (2026,), "5 situations": K.EXPLORE}
HOLDOUT = {"3 longer": (2022, 2023), "4 shorten": (2027,)}
DK = (2026, 2027)


# --- what was known before tip ---------------------------------------------------------------------------------------------------

def spread_of_results(margins, home_won) -> float:
    """The s that makes normal(margin / s) fit who won best (golden-section search on the likelihood)."""
    m, w = np.array(margins), np.array(home_won, bool)
    loss = lambda s: -np.log(np.clip([N.cdf(x) for x in np.where(w, m, -m) / s], 1e-9, 1)).sum()  # noqa: E731
    lo, hi, g = 6.0, 30.0, (5 ** .5 - 1) / 2
    for _ in range(30):
        a, b = hi - g * (hi - lo), lo + g * (hi - lo)
        lo, hi = (lo, b) if loss(a) < loss(b) else (a, hi)
    return (lo + hi) / 2


def games() -> list[dict]:
    """Every game with a closing moneyline, plus rest, our margin and win chance that morning and (2026-27) the evening before."""
    table = {r["game_id"]: r for r in BT.table(range(2016, 2028), workers=2)}
    past, P, S = lambda s: [r for r in table.values() if r["season"] < s and "eff_margin" in r], {}, {}
    for s in range(2020, 2028):
        P[s] = fit(past(s))
        S[s] = spread_of_results([predict(r, P[s])[0] for r in past(s)], [r["margin"] > 0 for r in past(s)])
    with ProcessPoolExecutor(2) as pool:
        late = {k: v for part in pool.map(HO.evening_proj, DK) for k, v in part.items()}
    ml, out, totals = fetched.load("parlay_lines"), D.games(), defaultdict(list)
    for r in sorted((r for s in K.EXPLORE + K.HOLDOUT for r in map(lines.clean, gamelog.load(s))), key=lambda r: r["date"]):
        for w in ("open", "close"):
            if r[f"{w}_total"]:
                totals[r["season"] if "season" in r else gamelog.season_for(date.fromisoformat(r["date"])), w].append((r["date"], r[f"{w}_total"]))
    low = {}
    for g in out:
        r, s = table[g["game_id"]], g["season"]
        g["bubble"] = "2020-07-30" <= g["date"] <= "2020-10-31"
        g["h_rest"], g["a_rest"] = r["h_rest"], r["a_rest"]
        g["ours"] = {}
        if s in P and "eff_margin" in r:
            m = predict(r, P[s])[0]
            g["ours"]["close"] = (m, r["eff_margin"], S[s])
            if g["game_id"] in late:
                e = {**r, "eff_margin": late[g["game_id"]][0]}
                g["ours"]["open"] = (predict(e, P[s])[0], e["eff_margin"], S[s])
        g["low"] = {}
        for w in ("open", "close"):
            k = (s, w, g["date"])
            if k not in low:
                x = [t for d, t in totals[s, w] if d < g["date"]]
                low[k] = np.percentile(x, 100 / 3) if len(x) >= 100 else None
            g["low"][w] = bool(low[k] is not None and g[f"{w}_total"] and g[f"{w}_total"] <= low[k])
        v = ml[g["game_id"]].get("teamrankings")
        g["other"] = {"home": K.fair(v[2], v[3]), "away": K.fair(v[3], v[2])} if v and v[2] and v[3] else None
        g["p"] = {"home": K.fair(g["close"]["home"], g["close"]["away"])}
        g["p"]["away"] = 1 - g["p"]["home"]
    shorten(out)
    return out


def shorten(G: list[dict]) -> None:
    """g["rise"][side]: how many points of chance we expect the opener's fair chance to gain by the close (rule 4)."""
    rows = []
    for g in G:
        if g["open"] and "open" in g["ours"] and g["open_spread"] is not None and lines.open_ok(g):
            m, eff, s = g["ours"]["open"]
            p = K.fair(g["open"]["home"], g["open"]["away"])
            z = N.inv_cdf(p)
            rows.append((g, np.array([eff / s - z, (m - eff) / s, -g["open_spread"] / C.RESULT_SD["spread"] - z, z]), N.inv_cdf(g["p"]["home"]) - z, p, z))
    for d in sorted({r[0]["date"] for r in rows}):
        cut = (date.fromisoformat(d) - timedelta(days=1)).isoformat()
        old = [r for r in rows if r[0]["date"] < cut]
        if len(old) < BURN:
            continue
        f, _ = ridge(np.array([r[1] for r in old]), np.array([r[2] for r in old]))
        for g, x, _, p, z in rows:
            if g["date"] == d:
                up = N.cdf(z + f(x)) - p
                g["rise"] = {"home": up, "away": -up}


# --- the rules -------------------------------------------------------------------------------------------------------------------

def leg(g: dict, s: str, when: str) -> dict:
    o = "away" if s == "home" else "home"
    return {"date": g["date"], "season": g["season"], "game_id": g["game_id"], "side": s, "price": g[when][s], "won": g["won"] == s, "p": g["p"][s],
            "even": K.fair(g["close"][s], g["close"][o], True), "dk": g["season"] in DK}


def ours_ok(g: dict, when: str) -> bool:
    ok = when in g["ours"] and not g["bubble"] and g[f"{when}_spread"] is not None and (lines.open_ok if when == "open" else lines.close_ok)(g)
    return ok and abs(g["ours"][when][0] + g[f"{when}_spread"]) <= C.MAX_RAW_EDGE["spread"]


def pick(rule: str, x, g: dict, when: str) -> str | None:
    """The side the rule bets in this game, or None."""
    ml = g[when]
    if not ml:
        return None
    fav = None if ml["home"] == ml["away"] else min(SITES, key=lambda s: ml[s])
    if rule == "1 worth" and ours_ok(g, when):
        m, _, s = g["ours"][when]
        w = {"home": N.cdf(m / s) * K.decimal(ml["home"]) - 1, "away": N.cdf(-m / s) * K.decimal(ml["away"]) - 1}
        best = max(SITES, key=w.get)
        return best if w[best] >= x else None
    if rule == "2 liked" and fav and ours_ok(g, when):
        gap = g["ours"][when][0] + g[f"{when}_spread"]
        return fav if -500 <= ml[fav] <= -150 and (gap if fav == "home" else -gap) >= x else None
    if rule == "3 longer" and g["other"] and not g["season"] in DK:
        w = {s: g["other"][s] * K.decimal(ml[s]) - 1 for s in SITES}
        best = max(SITES, key=w.get)
        return best if w[best] >= x else None
    if rule == "4 shorten" and "rise" in g and ours_ok(g, when):
        best = max(SITES, key=g["rise"].get)
        return best if g["rise"][best] >= x else None
    if rule == "5 situations" and not g["bubble"]:
        hosts, tired = not g["neutral"], g["a_rest"] == 0 and g["h_rest"] not in (0, None)
        hit = {"a": fav == "home" and hosts and tired, "b": fav == "home" and hosts and g["season_type"] == 3,
               "c": fav == "away" and ml["home"] > 0 and hosts and tired, "d": bool(fav) and ml[fav or "home"] <= -150 and g["low"][when]}[x[0]]
        return ("home" if x[0] in "abc" else fav) if hit else None
    return None


def bets(G, rule, x, when, seasons) -> list[dict]:
    return [leg(g, s, when) for g in G if g["season"] in seasons and (s := pick(rule, x, g, when))]


# --- reading them ---------------------------------------------------------------------------------------------------------------

real = lambda r: K.decimal(r["price"]) if r["won"] else 0.0  # noqa: E731
worth = lambda r: r["p"] * K.decimal(r["price"])  # noqa: E731


def rng(num, den, level=.95, seed=7) -> tuple[float, float, float]:
    """sum(num) / sum(den) over days, with its range from whole days resampled."""
    num, den = np.array(num, float), np.array(den, float)
    if len(num) < 5:
        return (num.sum() / den.sum() if den.sum() else float("nan"), float("nan"), float("nan"))
    i = np.random.default_rng(seed).integers(0, len(num), (REPS, len(num)))
    with np.errstate(invalid="ignore", divide="ignore"):
        s = num[i].sum(1) / den[i].sum(1)
    lo, hi = np.nanpercentile(s, [50 - 50 * level, 50 + 50 * level])
    return num.sum() / den.sum(), lo, hi


def per_leg(R, f, level=.95):
    d = K.by_day(R)
    return rng([sum(f(r) for r in x) for x in d], [len(x) for x in d], level)


def pct(t) -> str:
    return f"{t[0]:+7.1%} [{t[1]:+6.1%}, {t[2]:+6.1%}]"


def disguise(G, R, when, seasons, level=.95):
    """The rule's return minus every side's in the same price band and book, at the rule's own mix of bands."""
    everyone = [leg(g, s, when) for g in G if g["season"] in seasons and g[when] for s in SITES]
    cells = sorted({(K.band(r["price"]), r["dk"]) for r in R})
    days = sorted({r["date"] for r in everyone} | {r["date"] for r in R})
    c, t = {k: i for i, k in enumerate(cells)}, {d: i for i, d in enumerate(days)}
    A = np.zeros((4, len(days), len(cells)))      # rule legs, rule profit, all legs, all profit
    for k, rows in ((0, R), (2, everyone)):
        for r in rows:
            j = c.get((K.band(r["price"]), r["dk"]))
            if j is not None:
                A[k, t[r["date"]], j] += 1
                A[k + 1, t[r["date"]], j] += real(r) - 1
    diff = lambda a: (a[1].sum(-1) - (a[0] * a[3] / np.maximum(a[2], 1)).sum(-1)) / a[0].sum(-1)  # noqa: E731
    i = np.random.default_rng(7).integers(0, len(days), (2000, len(days)))
    s = [diff(A[:, j].sum(1)) for j in i]
    return float(diff(A.sum(1))), *np.nanpercentile(s, [50 - 50 * level, 50 + 50 * level])


def show(label, R, opener=False, tickets=False) -> None:
    if not R:
        return print(f"  {label:<40}    0")
    d = K.by_day(R)
    h, p, e = (np.mean([r[k] for r in R]) for k in ("won", "p", "even"))
    miss = per_leg(R, lambda r: r["won"] - r["p"])
    print(f"  {label:<40}{len(R):>5} legs {len(d):>4} days  price {np.median([r['price'] for r in R]):+5.0f}  won {h:.1%}, fair {p:.1%} (even {e:.1%}), "
          f"diff {pct(miss)}  return {pct(per_leg(R, lambda r: real(r) - 1))}  worth {pct(per_leg(R, lambda r: worth(r) - 1))}")
    if tickets:
        for n in (1, 2, 3, 4, 5, 6):
            b, w = K.boot(K.stack(R, n)), K.boot(K.stack(R, n, worth))
            if b["roi"] is not None:
                print(f"      {n} legs: {b['tickets']:>5} tickets {b['days']:>4} days  real {pct((b['roi'], b['lo'], b['hi']))}  expected {pct((w['roi'], w['lo'], w['hi']))}")


def keep(G) -> dict:
    """The setting each rule carries, from explore alone."""
    out = {}
    for rule, xs in SETTINGS.items():
        when, f = ("open", worth) if rule[0] == "4" else ("close", real)
        R = {x: bets(G, rule, x, when, EXPLORE[rule]) for x in xs}
        big = [x for x in xs if len(R[x]) >= MIN_LEGS] or [xs[0]]
        out[rule] = max(big, key=lambda x: np.mean([f(r) for r in R[x]]) if R[x] else -9)
    return out


def weight(G, seasons, when) -> str:
    """Logistic regression of who won on the moneyline's fair chance and on ours minus it: 0 = the price knows all we do."""
    lg, X, y = lambda p: np.log(p / (1 - p)), [], []
    for g in G:
        if g["season"] in seasons and g[when] and ours_ok(g, when):
            m, _, s = g["ours"][when]
            a, b = lg(K.fair(g[when]["home"], g[when]["away"])), lg(N.cdf(m / s))
            X.append([a, b - a])
            y.append(g["won"] == "home")
    X, y, b = np.array(X), np.array(y, float), np.array([1.0, 0.0])
    for _ in range(20):
        q = 1 / (1 + np.exp(-X @ b))
        H = X.T @ (X * (q * (1 - q))[:, None])
        b = b + np.linalg.solve(H, X.T @ (y - q))
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    return f"{len(y)} games: weight on ours {b[1]:+.2f} [{b[1] - 1.96 * se[1]:+.2f}, {b[1] + 1.96 * se[1]:+.2f}], on the price {b[0]:.2f}"


def explore(G) -> None:
    kept = keep(G)
    print("EXPLORE, every setting")
    for rule, xs in SETTINGS.items():
        for x in xs:
            show(f"{rule} {x}{'  KEPT' if kept[rule] == x else ''}", bets(G, rule, x, "open" if rule[0] == "4" else "close", EXPLORE[rule]))
    print("Kept, stacked, on explore")
    for rule, x in kept.items():
        when = "open" if rule[0] == "4" else "close"
        R = bets(G, rule, x, when, EXPLORE[rule])
        show(f"{rule} {x}", R, tickets=True)
        print(f"      minus every side at the same prices {pct(disguise(G, R, when, EXPLORE[rule]))}")
    print("Weight on our win chance beside the closing price, 2020-21:", weight(G, (2020, 2021), "close"))


def holdout(G) -> None:
    kept, wide = keep(G), 1 - .05 / TESTS
    tests = [(r, x, "open" if r[0] == "4" else "close", HOLDOUT.get(r, K.HOLDOUT)) for r, x in kept.items()]
    tests += [(r, kept[r], "open", DK) for r in ("1 worth", "2 liked", "5 situations")]
    for rule, x, when, seasons in tests:
        R = bets(G, rule, x, when, seasons)
        print(f"\n{rule} {x} at the {when}, {'-'.join(map(str, (seasons[0], seasons[-1])))}")
        show("holdout", R, tickets=True)
        if not R:
            continue
        for s in seasons:
            show(str(s), [r for r in R if r["season"] == s])
        dk = [r for r in R if r["dk"]]
        if dk and len(dk) < len(R):
            show("DraftKings alone", dk, tickets=True)
        w = per_leg(R, lambda r: real(r) - 1, wide)
        print(f"  widened to {wide:.1%}: return {pct(w)}, worth {pct(per_leg(R, lambda r: worth(r) - 1, wide))}")
        print(f"  minus every side at the same prices {pct(disguise(G, R, when, seasons))}, widened {pct(disguise(G, R, when, seasons, wide))}")
        ok = w[1] > 0 and bool(dk) and np.mean([real(r) - 1 for r in dk]) > 0
        print(f"  VERDICT: {'PASS' if ok else 'fails'}")
    luck(G, tests)
    print("\nWeight on our win chance beside the price")
    for label, s, when in (("holdout close", K.HOLDOUT, "close"), ("DraftKings close", DK, "close"), ("DraftKings open", DK, "open")):
        print(f"  {label:<18}", weight(G, s, when))


def luck(G, tests, sims: int = 4000) -> None:
    """Every game a coin at its fair closing chance: how often is a reading, or the best of the eight, as good as the real one?"""
    ids = {g["game_id"]: i for i, g in enumerate(G)}
    p, u = np.array([g["p"]["home"] for g in G]), np.random.default_rng(7)
    sets = [bets(G, r, x, w, s) for r, x, w, s in tests]
    M = [(np.array([ids[r["game_id"]] for r in R]), np.array([r["side"] == "home" for r in R]), np.array([K.decimal(r["price"]) for r in R])) for R in sets]
    sim = np.empty((sims, len(sets)))
    for k in range(sims):
        home = u.random(len(p)) < p
        sim[k] = [np.where(home[i] == h, d, 0).mean() - 1 for i, h, d in M]
    seen = np.array([np.mean([real(r) for r in R]) - 1 for R in sets])
    z, zs = (seen - sim.mean(0)) / sim.std(0), (sim - sim.mean(0)) / sim.std(0)
    print("\nLuck, if every game were a coin at its fair closing chance")
    for t, s, a, b, c in zip(tests, seen, sim.mean(0), z, (sim >= seen).mean(0)):
        print(f"  {t[0]:<14} {t[2]:<6} real {s:+.1%}, coins {a:+.1%}, {b:+.1f} standard errors, as good by luck {c:.1%}")
    print(f"  the best of the eight this far above its coins: {(zs.max(1) >= z.max()).mean():.1%} of the time")


def after(G) -> None:
    """Made after the first run: is the opener rule's price better than other openers', and does splitting the cut evenly change any answer?"""
    even = lambda r: r["even"] * K.decimal(r["price"])  # noqa: E731
    for rule, x in keep(G).items():
        for when in ("close", "open"):
            if (rule[0], when) in (("4", "close"), ("3", "open")):
                continue
            seasons = DK if when == "open" else HOLDOUT.get(rule, K.HOLDOUT)
            for s in ([(2026,), (2027,)] if rule[0] == "4" else [seasons]):
                R = bets(G, rule, x, when, s)
                bench = defaultdict(list)
                for g in G:
                    if g["season"] in s and g[when]:
                        for side in SITES:
                            y = leg(g, side, when)
                            bench[K.band(y["price"]), y["dk"]].append(worth(y) - 1)
                bench = {k: np.mean(v) for k, v in bench.items()}
                print(f"  {rule} {x} at the {when} {s}: {len(R)} legs, worth {pct(per_leg(R, lambda r: worth(r) - 1))}, cut split evenly "
                      f"{pct(per_leg(R, lambda r: even(r) - 1))}, above same-price sides "
                      f"{pct(per_leg(R, lambda r: worth(r) - 1 - bench[K.band(r['price']), r['dk']]))}")


def main() -> None:
    G = games()
    print("setting kept on explore:", keep(G))
    {"explore": explore, "after": after}.get((sys.argv[1:] or [""])[0], holdout)(G)


if __name__ == "__main__":
    main()
