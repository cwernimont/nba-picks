# 2026-12-22 · Does the model's agreement make a rule's bet better?

**Hypothesis:** a rule that ignores the model wins more when the model is on its side. Tests and pass bar were
fixed in `lab/IDEAS.md` (commit ce26b08) before any run.

**Data:** `python -m lab.studies.agreement`, 7 model-free rules. Explore bets each at the consensus close,
2020-2023. Confirm bets them as the paper book does, 2026 and 2027 to 12-21, openers with evening-before
information. The model is fit on earlier seasons only and calibrated as the Today tab shows it.

## Result: no

| Bets | Explore, agrees | Explore, disagrees | Gap | Confirm, agrees | Confirm, disagrees | Gap |
|---|---|---|---|---|---|---|
| All spreads | 49.4% (2,257) | 52.8% (430) | -3.3, p 0.90 | 49.5% (687) | 49.6% (244) | -0.1, p 0.51 |
| All totals | 54.1% (316) | 54.9% (204) | -0.8, p 0.57 | 56.7% (67) | 45.3% (95) | +11.5, p 0.08 |

Neither test passes explore. The totals gap on confirm rests on 162 bets, half of them `playoff-under`, and explore shows
nothing like it. The model also sides with the underdog most of the time here, so agreement says little.

**Verdict:** dead for spreads, no evidence for totals. The college desk found a real gap
(its `lab/findings/2026-12-22-agreement.md`); it does not carry over.

## What changes

- **Today** keeps "Model agrees by N" as information, says what this study found, and no longer ranks picks by it.
- **The paper ledger** records `model_edge`, the model's view when each bet is posted. No rule reads it.
- **Forward test**, fixed now: `python -m lab.studies.agreement forward`, read once each market has 200+ graded
  bets on both sides. It is a proposed filter only if the agree side beats its
  break-even and the gap is above zero at one-sided p < 0.05.
