"""Schedule, late-season and playoff-series spots at the closing line (pre-registered in lab/IDEAS.md).

Every rule's side was fixed before the first run. Context comes only from games before game day.

    python -m lab.studies.spots

Write-up: lab/findings/2026-12-22-spots.md. Standard library only.
"""
import math
import random
from collections import defaultdict
from datetime import date, timedelta

from lab import lines
from quant.data import gamelog

SEASONS = [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2026, 2027]
HOLDOUT = {2023, 2026, 2027}
BREAK_EVEN = 110 / 210
BUBBLE = ("2020-07-22", "2020-10-15")
# team: (lat, lon, hours behind Eastern; Phoenix counted as Mountain)
HOME = {
    "Atlanta Hawks": (33.76, -84.40, 0), "Boston Celtics": (42.37, -71.06, 0), "Brooklyn Nets": (40.68, -73.98, 0),
    "Charlotte Hornets": (35.23, -80.84, 0), "Chicago Bulls": (41.88, -87.67, 1), "Cleveland Cavaliers": (41.50, -81.69, 0),
    "Dallas Mavericks": (32.79, -96.81, 1), "Denver Nuggets": (39.75, -105.01, 2), "Detroit Pistons": (42.34, -83.06, 0),
    "Golden State Warriors": (37.77, -122.39, 3), "Houston Rockets": (29.75, -95.36, 1), "Indiana Pacers": (39.76, -86.16, 0),
    "LA Clippers": (34.04, -118.27, 3), "Los Angeles Lakers": (34.04, -118.27, 3), "Memphis Grizzlies": (35.14, -90.05, 1),
    "Miami Heat": (25.78, -80.19, 0), "Milwaukee Bucks": (43.05, -87.92, 1), "Minnesota Timberwolves": (44.98, -93.28, 1),
    "New Orleans Pelicans": (29.95, -90.08, 1), "New York Knicks": (40.75, -73.99, 0), "Oklahoma City Thunder": (35.46, -97.52, 1),
    "Orlando Magic": (28.54, -81.38, 0), "Philadelphia 76ers": (39.90, -75.17, 0), "Phoenix Suns": (33.45, -112.07, 2),
    "Portland Trail Blazers": (45.53, -122.67, 3), "Sacramento Kings": (38.58, -121.50, 3), "San Antonio Spurs": (29.43, -98.44, 1),
    "Toronto Raptors": (43.64, -79.38, 0), "Utah Jazz": (40.77, -111.90, 2), "Washington Wizards": (38.90, -77.02, 0)}
TAMPA = (27.94, -82.45, 0)


def site(team: str, season: int):
    return TAMPA if team == "Toronto Raptors" and season == 2021 else HOME[team]


def miles(a, b) -> float:
    p, q, d = math.radians(a[0]), math.radians(b[0]), math.radians(b[1] - a[1])
    return 3959 * math.acos(min(1.0, math.sin(p) * math.sin(q) + math.cos(p) * math.cos(q) * math.cos(d)))


def games() -> list[dict]:
    """Every lined game with both teams' schedule, record and series context."""
    out = []
    for season in SEASONS:
        rows = sorted(map(lines.clean, gamelog.load(season)), key=lambda r: (r["date"], r["game_id"]))
        reg = [r["date"] for r in rows if r["season_type"] == 2]
        # 2027 is still being played: its last week hasn't happened
        end = date.fromisoformat(max(reg)) if season != 2027 else date(2027, 12, 31)
        past, series = defaultdict(list), defaultdict(list)  # team -> [(day, at home, site, won, type, overtime)], pair -> games
        for r in rows:
            day, h, a = date.fromisoformat(r["date"]), r["home"], r["away"]
            here = None if r["neutral"] or BUBBLE[0] <= r["date"] <= BUBBLE[1] else site(h, season)
            g = {"season": season, "date": r["date"], "neutral": r["neutral"], "type": r["season_type"], "home": h, "away": a,
                 "margin": r["h_pts"] - r["a_pts"], "total": r["h_pts"] + r["a_pts"],
                 "spread": r["close_spread"], "ou": r["close_total"],
                 "final_week": r["season_type"] == 2 and (end - day).days < 7}
            for s, team, at_home in (("h", h, True), ("a", a, False)):
                P = past[team]
                n, w = len([p for p in P if p[4] == 2]), sum(p[3] for p in P if p[4] == 2)
                road = 0
                for p in reversed(P):
                    if p[1]:
                        break
                    road += 1
                since = (day - P[-1][0]).days if P else 99
                g[s] = {"n4": 1 + sum((day - p[0]).days <= 3 for p in P), "n6": 1 + sum((day - p[0]).days <= 5 for p in P),
                        "road": road, "since": since, "ot": bool(P and P[-1][5]), "n": n, "win": w / n if n else 0.5,
                        "fly": miles(P[-1][2], here) if P and P[-1][2] and here else 0}
            if r["season_type"] == 3:
                S = series[frozenset((h, a))]
                last = S[-1] if S else None
                g["series"] = {"game": len(S) + 1, "h_wins": sum(x["won"] == h for x in S), "a_wins": sum(x["won"] == a for x in S),
                               "last_won": last and last["won"], "last_margin": last and last["margin"], "last_ou": last and last["ou"]}
                S.append({"won": h if g["margin"] > 0 else a, "margin": abs(g["margin"]),
                          "ou": None if r["close_total"] is None else g["total"] - r["close_total"]})
            for team, at_home, won in ((h, True, g["margin"] > 0), (a, False, g["margin"] < 0)):
                past[team].append((day, at_home, here, won, r["season_type"], (r["periods"] or 0) > 4))
            if not BUBBLE[0] <= r["date"] <= BUBBLE[1]:
                out.append(g)
    return out


def against(test):
    """Bet the opponent of the one team that meets `test`; nothing when both or neither do."""
    def pick(g):
        h, a = test(g["h"], g["a"]), test(g["a"], g["h"])
        return None if h == a else "away" if h else "home"
    return pick


def travel(pick):
    return lambda g: None if g["neutral"] else pick(g)


def loser(cond=lambda g, side: True):
    """The team that lost the previous game of the series, when `cond` holds."""
    def pick(g):
        s = g.get("series")
        if not s or not s["last_won"]:
            return None
        side = "home" if s["last_won"] == g["away"] else "away"
        return side if cond(g, side) else None
    return pick


def when(cond, side):
    return lambda g: side if cond(g) else None


RULES = [
    ("t-3in4", "spread", travel(against(lambda t, o: t["n4"] >= 3))),
    ("t-4in6", "spread", travel(against(lambda t, o: t["n6"] >= 4))),
    ("t-both-3in4", "total", travel(when(lambda g: g["h"]["n4"] >= 3 and g["a"]["n4"] >= 3, "under"))),
    ("t-east-late", "spread", travel(when(lambda g: site(g["home"], g["season"])[2] == 3 and site(g["away"], g["season"])[2] == 0, "home"))),
    ("t-trip4", "spread", travel(when(lambda g: g["a"]["road"] >= 3, "home"))),
    ("t-fly", "spread", travel(against(lambda t, o: t["fly"] >= 1500 and t["since"] <= 2))),
    ("t-home-return", "spread", travel(when(lambda g: g["h"]["road"] >= 4, "away"))),
    ("t-altitude", "spread", travel(when(lambda g: g["home"] in ("Denver Nuggets", "Utah Jazz") and g["a"]["since"] == 1, "home"))),
    ("l-tank", "spread", lambda g: against(lambda t, o: t["n"] >= 65 and t["win"] <= .35 and o["win"] >= .45)(g) if g["type"] == 2 else None),
    ("l-rest", "spread", lambda g: against(lambda t, o: t["win"] >= .65)(g) if g["final_week"] else None),
    ("l-tank-over", "total", when(lambda g: g["type"] == 2 and all(g[s]["n"] >= 65 and g[s]["win"] <= .4 for s in "ha"), "over")),
    ("l-final-over", "total", when(lambda g: g["final_week"], "over")),
    ("s-zigzag", "spread", loser()),
    ("s-blowout", "spread", loser(lambda g, side: g["series"]["last_margin"] >= 15)),
    ("s-lost-home", "spread", loser(lambda g, side: side == "home")),
    ("s-elim-home", "spread", when(lambda g: "series" in g and g["series"]["a_wins"] == 3, "home")),
    ("s-game1", "spread", when(lambda g: "series" in g and g["series"]["game"] == 1, "home")),
    ("s-total-fade", "total", lambda g: None if "series" not in g or g["series"]["last_ou"] is None or abs(g["series"]["last_ou"]) < 10
     else "under" if g["series"]["last_ou"] > 0 else "over"),
    ("s-game7", "total", when(lambda g: "series" in g and g["series"]["game"] == 7, "under")),
]


def grade(g: dict, market: str, side: str) -> int | None:
    """1 win, 0 loss, None push or no line."""
    line = g["spread"] if market == "spread" else g["ou"]
    if line is None:
        return None
    v = g["margin"] + line if market == "spread" else g["total"] - line
    return None if v == 0 else int((v > 0) == (side in ("home", "over")))


def record(xs: list[int]) -> str:
    n, w = len(xs), sum(xs)
    return f"{w}-{n - w} {w / n:.1%} {(w * 100 / 110 - (n - w)) / n:+.1%}" if n else "-"


def p_value(xs: list[int]) -> float:
    """One-sided, against a coin flip."""
    n, w = len(xs), sum(xs)
    return 0.5 * math.erfc((w - 0.5 - n / 2) / math.sqrt(n / 4) / math.sqrt(2)) if n else 1.0


def main() -> None:
    G = games()
    print(f"{len(G)} games; spreads {sum(g['spread'] is not None for g in G)}, totals {sum(g['ou'] is not None for g in G)}")
    res = []
    for name, market, pick in RULES:
        bets = [(g["season"], grade(g, market, s)) for g in G if (s := pick(g))]
        bets = [(s, x) for s, x in bets if x is not None and (market == "spread" or s >= 2018)]
        res.append((name, [x for s, x in bets if s not in HOLDOUT], [x for s, x in bets if s in HOLDOUT], bets))
    ps = sorted(p_value(e) for _, e, _, _ in res)
    q = {p: min(ps[j] * len(ps) / (j + 1) for j in range(i, len(ps))) for i, p in enumerate(ps)}
    print(f"\n{'rule':<15}{'explore':<26}{'p':>6}{'q':>6}  {'holdout':<26}by season")
    for name, e, h, bets in res:
        ok = e and sum(e) / len(e) > BREAK_EVEN and p_value(e) < 0.05
        years = " ".join(f"{s % 100}:{sum(v)}-{len(v) - sum(v)}" for s in SEASONS if (v := [x for t, x in bets if t == s]))
        print(f"{name:<15}{record(e):<26}{p_value(e):>6.3f}{q[p_value(e)]:>6.2f}  {record(h):<26}{years}{'   <- PASSES EXPLORE' if ok else ''}")
    rng, hits = random.Random(1222), 0
    for _ in range(200):  # rules that pick a random 8% of games and a random side
        xs = [x for g in G if g["season"] not in HOLDOUT and rng.random() < .08 and (x := grade(g, "spread", rng.choice(("home", "away")))) is not None]
        hits += sum(xs) / len(xs) > BREAK_EVEN and p_value(xs) < 0.05
    print(f"\nplacebo rules passing explore: {hits} of 200")


if __name__ == "__main__":
    main()
