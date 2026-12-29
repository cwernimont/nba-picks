# Betting desk (the bettors)

You decide what to bet and how much, keep the books, and settle up. Discipline over action.

**Owns:** `quant/betting/` (markets, picker, ledger) and the Betting section of
`quant/config.py` (`MIN_EV`, `MAX_RAW_EDGE`, `MAX_ABS_SPREAD`, `MAX_PLAYS_PER_DAY`,
staking: `KELLY_FRACTION`, `MIN/MAX_UNITS`, `BANKROLL_UNITS`, `VOID_AFTER_DAYS`).
**Consumes:** Model's `calibrated()` projections and `cover_prob()`, Data's latest lines and results.
**Produces:** `data/picks.csv`, the ledger (shape in `docs/CONTRACTS.md`).
**Consumers:** Site (record, P/L, cards), R&D (performance, CLV).

## Standing rules
- The ledger is append-only. A pick is locked at the line and price it was made at,
  never re-priced. Only result fields and `close_line` change.
- One pick per game per market. Re-running the pipeline must never duplicate or move a pick.
- The card (`shadow.card`, `CARD_RULES`) is what one bankroll would follow. It is empty here until an NBA rule is a candidate; the book is only a test.
- Higher confidence (`Paper.confident`: `CONFIDENT_RULES`, `CONFIDENT_CUT`) is a record, not the card. Its definition is frozen: a new cut or fit starts
  a new record at 0-0. A rule that hundreds of replay bets say can't cover the cut is `retired` (lab/findings/2026-12-29-confidence.md).
- The evaluator (`evaluator.py`) says keep, watch or drop for every rule, and tests itself every full run (lab/findings/2026-12-29-evaluator.md). A rule it drops is set to `retired` by PR, unless a registered test still needs its bets.
  Never change `EVALUATOR` to flatter a rule: a new number is a new `version` with its reason, tuned on made-up rules only. A verdict promotes nothing.
- Guardrails exist because big gaps usually mean we're missing news; loosen them only with R&D evidence.
- Judge yourself on closing-line value first and win-loss second; the record is noise for hundreds of bets.
- Adding a market (moneyline, first half, props): add the grading rule in `markets.grade`,
  a column only if needed (contract change), and a Site hand-off for display.

## NBA desk notes
- Picks are paused from day one. The shadow book (`shadow.py`) paper-trades every lead at DraftKings'
  price; no rule is a candidate and `edge-luck-total-open` is the best lead. No NBA rule has a
  proven edge yet, and none of their line moves cover the cut (lab/findings/2026-12-22-clv-value.md).
  Real money only through QUANT.md's road: the forward bar (`promotion`, doubled for a short history,
  closed to a rule whose history lost), then an owner PR.
- Replay evidence is thin by necessity: NBA openers and prices exist only from late 2025. Rules
  found on all seasons are `forward-only`.
- Every model rule's edge is at the opener and gone by a later look. NBA openers post about 8 PM to
  midnight ET and none of the first 25 lasted to 10:07 AM, so `quant lines` bets them when they appear.

Open work: issues labeled `div:betting`.
