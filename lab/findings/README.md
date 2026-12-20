# Findings

One file per study, named `<YYYY-MM-DD>-<study>.md`, written whether the idea worked or not.

```markdown
# <Study name>
**Hypothesis:** what and why the market might miss it
**Data:** dates covered, games (explore / holdout)
**Result:** explore and holdout numbers with intervals; closing-line value if relevant
**Verdict:** promote / keep watching / dead
**Hand-off:** issue link, if promoted
```

## Index

NBA desk. The NCAAB desk's findings live in `cwernimont/ncaab-picks` (`lab/findings/`); on this
desk they are hypotheses until NBA games prove them.

- [2026-12-20 NBA history from ESPN](2026-12-20-history.md): promoted as the data rules; complete box scores from 2019, 2018's are corrupt (score-only), no lines for 2024-2025, DraftKings opens with prices from late 2025.
- [2026-12-20 Ratings baseline](2026-12-20-ratings-baseline.md): promoted; recency and the prior barely matter, home court does: HCA_EFF 0.005 (the NCAAB value left margins 3.6 pts home-heavy).
- [2026-12-20 Model edge: rest, back-to-backs, playoffs](2026-12-20-model-edge.md): edge projection promoted (a back-to-back ~2.2 pts, playoffs -7 on totals); no edge at the close; totals at the DraftKings open are the lead (gap 4+ 54.9%, n=486), thin.
- [2026-12-20 Shadow book](2026-12-20-shadow-book.md): keep watching; edge-total-open is a candidate (54.1%, CLV +0.56, walk-forward); every model rule loses its edge after the open; both-b2b-under dead, its mirror on watch.
