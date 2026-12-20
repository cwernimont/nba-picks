# R&D lab, published side

Studies here run every day and power the dashboard's Research tab. Experiments live
in `/lab` until they've earned a spot here. Read `/lab/CLAUDE.md` for the full protocol.

**Owns:** `quant/research/`.
**Consumes:** every snapshot with lines and a result (`load_rows()`), and the ledger.
**Produces:** `report()`, exported as `site/data/research.json` (shape in `docs/CONTRACTS.md`), and
`outliers.json`, the Research tab's positive-outlier board (empty on the NBA desk until a
scan of NBA games is built; the NCAAB desk's `lab/scan.py` is the template).

## Rules
- Every number carries its sample size. Under ~300 games, say so on the page.
- NBA lines before 2026 are consensus closes without prices, and 2024-2025 have none at all
  (`lab/findings/2026-12-20-history.md`). Studies that need a price or an opener start in 2026.
- A study joins `report()` only after it ran in `lab/` with a holdout split, and its
  write-up is in `lab/findings/`.
- When you add a key to `report()`, update `web/js/views/research.js` to show it,
  in the same PR or via a `div:site` hand-off.
- When a study says a Model or Betting setting is wrong, open a `handoff` issue for that
  division with the numbers. Don't change their config yourself.
