"""When was injury news public, and did the opener hold it? Pre-registered in lab/IDEAS.md (#13).

Reads the NBA's archived official injury reports (needs `pdftotext`, and ak-static.cms.nba.com reachable).

    python -m lab.studies.news_timing      # first run fetches about 700 reports (lab/out/reports, about 1 minute)
"""
import json
import re
import statistics as st
import subprocess
import unicodedata
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

from lab.studies import absences as AB, predicted_move as PM
from lab.studies.honest_opener import DK, eve
from quant.data import gamelog

OUT = Path(__file__).resolve().parents[1] / "out" / "reports"
URL = "https://ak-static.cms.nba.com/referee/injury/Injury-Report_{}.pdf"
HOURS = {"13": ("01_00PM", "01PM"), "17": ("05_00PM", "05PM"), "23": ("11_30PM", "11PM")}  # file names since 2026 / before
WHEN = {"5 PM the evening before": (1, "17"), "11:30 PM the evening before": (1, "23"), "1 PM on game day": (0, "13"), "5 PM on game day": (0, "17")}
STATUS = re.compile(r"\s(Out|Doubtful|Questionable|Probable|Available)\b")
DAY, MATCH = re.compile(r"^\s*(\d\d)/(\d\d)/(\d{4})\s"), re.compile(r"^.*\b[A-Z]{3}@[A-Z]{3}\b")


def norm(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return " ".join(w for w in re.sub(r"[^a-z ]", "", s.replace("-", " ")).split() if w not in ("jr", "sr", "ii", "iii", "iv", "v"))


def fetch(key: tuple[str, str]) -> bool:
    """One report as text; False when the archive has none for that hour."""
    f = OUT / f"{key[0]}_{key[1]}.txt"
    if f.exists():
        return True
    for name in HOURS[key[1]]:
        try:
            with urllib.request.urlopen(URL.format(f"{key[0]}_{name}"), timeout=30) as r:
                pdf = r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                continue
            raise
        f.write_bytes(subprocess.run(["pdftotext", "-layout", "-", "-"], input=pdf, capture_output=True, check=True).stdout)
        return True
    return False


def parse(text: str, teams: set[str]) -> dict[tuple[str, str], dict[str, str]]:
    """{(game date, team): {player: status}}; a team that hasn't reported has no entry."""
    out, day, team = {}, None, None
    for ln in text.splitlines():
        if m := DAY.match(ln):
            day, ln = f"{m[3]}-{m[1]}-{m[2]}", ln[m.end():]
        ln = MATCH.sub(" ", ln)
        for t in teams:
            if t in ln:
                team, ln = t, ln.split(t, 1)[1]
                if "NOT YET SUBMITTED" not in ln:
                    out.setdefault((day, team), {})
                break
        m = STATUS.search(ln)
        if m and team and "," in ln[:m.start()]:
            last, first = ln[:m.start()].strip().split(",", 1)
            out.setdefault((day, team), {})[norm(f"{first} {last}")] = m[1]
    return out


def reports(days: list[str], teams: set[str]) -> dict[tuple[str, str], dict]:
    OUT.mkdir(parents=True, exist_ok=True)
    keys = [(d, h) for d in sorted({*days, *(eve(d) for d in days)}) for h in HOURS]
    with ThreadPoolExecutor(6) as ex:
        ok = list(ex.map(fetch, keys))
    print(f"{sum(ok)} of {len(keys)} reports in the archive; missing by hour: {dict(Counter(h for (d, h), k in zip(keys, ok) if not k))}")
    return {k: parse((OUT / f"{k[0]}_{k[1]}.txt").read_text(errors="replace"), teams) for k, good in zip(keys, ok) if good}


def news(season: int, R: dict, tally: Counter) -> dict[str, dict]:
    """{game_id: {"h"|"a": {report: (out news, questionable value), "oracle": x}}}, values as of the evening before."""
    rows = sorted(gamelog.load(season), key=lambda r: (r["date"], r["game_id"]))
    B, names = AB.boxes(rows), {}
    for r in rows:
        f = AB.OUT / f"{r['game_id']}.json"
        for players in json.loads(f.read_text())["teams"].values() if f.exists() else ():
            names.update({p[0]: norm(p[1]) for p in players})
    log, home, games, out, i = defaultdict(list), {}, defaultdict(list), {}, 0

    def value(pid):
        g = log[pid]
        m = sum(x for x, _ in g) / len(g)
        return max(0.0, sum(s for _, s in g) / len(g) - AB.REPLACEMENT * m) if len(g) >= AB.MIN_GAMES and m >= AB.MIN_MINUTES else 0.0
    for r in rows:
        while rows[i]["date"] < eve(r["date"]):
            for team, played in B.get(rows[i]["game_id"], {}).items():
                games[team].append(played)
                for p, v in played.items():
                    log[p].append(v)
                    home[p] = team
            i += 1
        x = {}
        for s, team in (("h", r["home"]), ("a", r["away"])):
            now = B.get(r["game_id"], {}).get(team)
            if len(games[team]) < 5 or not now:
                continue
            roster = {p: v for p, t in home.items() if t == team and (v := value(p)) > 0}
            usual = st.mean(sum(v for p, v in roster.items() if p not in g) for g in games[team])
            x[s] = {"oracle": sum(v for p, v in roster.items() if p not in now) - usual}
            for label, (back, hour) in WHEN.items():
                rep = R.get((eve(r["date"]) if back else r["date"], hour))
                listed = None if rep is None else rep.get((r["date"], team))
                tally[label, "reported" if listed is not None else "no report"] += 1
                if listed is None:
                    x[s][label] = (0.0, 0.0)
                    continue
                stat = {p: listed.get(names[p]) for p in roster}
                x[s][label] = (sum(roster[p] for p, k in stat.items() if k in ("Out", "Doubtful")) - usual,
                               sum(roster[p] for p, k in stat.items() if k == "Questionable"))
                for p, k in stat.items():
                    tally[label, "sat" if p not in now else "played", k or "not listed"] += 1
        if len(x) == 2:
            out[r["game_id"]] = x
    return out


def signed(n: dict, market: str, label: str, j: int | None) -> float:
    h, a = (n[s][label] if j is None else n[s][label][j] for s in "ha")
    return a - h if market == "spread" else -(h + a)


def main() -> None:
    games, _ = PM.games()
    logs = {s: gamelog.load(s) for s in DK}
    teams, tally = {r["home"] for rows in logs.values() for r in rows}, Counter()
    R = reports(sorted({r["date"] for rows in logs.values() for r in rows}), teams)
    N = {k: v for s in DK for k, v in news(s, R, tally).items()}
    have = sorted((g for g in games if g["game_id"] in N), key=lambda g: (g["date"], g["game_id"]))
    print(f"{len(have)} of {len(games)} games with openers have values for both teams\n\nWHAT THE REPORT SAID, rotation players")
    for label in WHEN:
        sat = {k: tally[label, "sat", k] for k in ("Out", "Doubtful", "Questionable", "Probable", "Available", "not listed")}
        wrong = sum(tally[label, "played", k] for k in ("Out", "Doubtful"))
        n = sum(sat.values())
        print(f"  {label:<28} team had reported {tally[label, 'reported'] / (tally[label, 'reported'] + tally[label, 'no report']):.0%}; of {n} who sat: "
              + ", ".join(f"{k} {v / n:.0%}" for k, v in sat.items() if v) + f"; {wrong} listed out who played")
    fmt = lambda t: f"{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]"  # noqa: E731
    for market in PM.SIDES:
        rows = [(g, PM.inputs(g, market), PM.moved(g, market)) for g in have]
        rows = [r for r in rows if r[1] is not None and r[2] is not None]
        base, y, days = np.array([x for _, x, _ in rows]), np.array([m for *_, m in rows]), [g["date"] for g, *_ in rows]
        over = lambda g, w: (g["h_pts"] - g["a_pts"] + g[w]["home_spread"] if market == "spread" else g["h_pts"] + g["a_pts"] - g[w]["total"])  # noqa: E731
        res = np.array([over(g, "open") for g, *_ in rows])
        print(f"\n{market.upper()}S, {len(rows)} games. 1. SHARE OF THE MOVE EXPLAINED (inputs alone {AB.r2(base, y)[0]:.3f}), and result minus the open per point of out-news")
        for label in (*WHEN, "oracle"):
            js = (None,) if label == "oracle" else (0, 1)
            Z = np.array([[signed(N[g["game_id"]], market, label, j) for j in js] for g, *_ in rows])
            add = lambda ix: AB.r2(np.column_stack([base, Z])[list(ix)], y[list(ix)])[0] - AB.r2(base[list(ix)], y[list(ix)])[0]  # noqa: E731
            slope = lambda ix: AB.r2(Z[list(ix)][:, :1], res[list(ix)])[1][-1]  # noqa: E731
            print(f"  {label:<28} adds {fmt(AB.resampled(days, add))}   {fmt(AB.resampled(days, slope))}")
    keep = PM.allowed
    for g in have:
        g["plain"] = g["gaps"]
    PM.allowed = lambda g, m: keep({**g, "gaps": g["plain"]}, m)  # the guardrail is about the model's gap, not the news
    print("\n2-3. THE BET: PREDICTED MOVE WITH THE REPORT (walk-forward, same games)")
    for label in (None, *list(WHEN)[:2]):
        for g in have:
            g["gaps"] = {m: p if label is None else (*p, *(signed(N[g["game_id"]], m, label, j) for j in (0, 1))) for m, p in g["plain"].items()}
        for market in PM.SIDES:
            P, _ = PM.predict(have, market)
            r = np.corrcoef([p["toward"] for p in P], [p["move"] or 0 for p in P])[0, 1]
            print(f"  {market}, {label or 'no report'}: correlation with the real move {r:+.3f}" + ("   <- THE TEST" if label == list(WHEN)[0] else ""))
            for cut in PM.CUTS:
                PM.line(f"  worth > {cut:.0%}" + ("  MAIN" if not cut else ""), [p for p in P if p["pred"] > cut])


if __name__ == "__main__":
    main()
