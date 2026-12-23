# Are NBA totals set too high in the first two weeks?

**Hypothesis:** teams are rusty and the market has only last season to go on, so early totals are too high. Published:
[Baryla, Borghesi, Dare and Dennis 2007](https://ideas.repec.org/a/eee/finlet/v4y2007i3p155-164.html), a simple rule won 56.7% at the close, and
[a study of 2009-2012](https://ubplj.org/index.php/jpm/article/view/601), 58.2% of first-week games went under. Read as abstracts and search summaries only.

**Data:** `python -m lab.studies.early_unders`. Under at the close in every regular-season game of a season's first 14 days. Pre-registered in `lab/IDEAS.md`; explore 2018-2021.

**Result**

| | Under record | p | ROI at -110 |
|---|---|---|---|
| Explore 2018-2021 | 53.0% of 387 | 0.12 | +1.1% [-8.2%, +10.3%] |

- By season: 56-43, 38-55, 55-40, 56-44. Three of four won, but the bar was the four together, and it isn't met. **The holdout was not opened.**
- By week, results land -2.4 to +1.4 points from the total, with no pattern: week 1 was 1.4 *over*, week 2 was 2.3 under.
- Checked after the result: some 2019 "closes" are another site's projections (`cwernimont/ncaab-picks` #88), but none fall in these 14 days, so nothing changes.

**Verdict:** dead as registered. #46 asks the same of the first 7 days with explore 2018-2023, registered separately by another session; its explore shares this study's week 1 and 2018-2021, so the two are one piece of evidence, not two.
