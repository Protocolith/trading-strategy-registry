# How many independent results?

79 records pass the validation gate. That is a count of passes, not of independent results: strategies of one family on
related markets win and lose in the same months. This page measures how much they overlap.

| Window | Strategies | Months | Mean correlation | Effective number | Before noise correction | Groups at correlation 0.5 | Pairs above 0.9 |
|---|---|---|---|---|---|---|---|
| ETF, validation (2015-01 to 2020-12) | 48 | 72 | +0.16 | **10.7** | 9.4 | 20 | 2 |
| Crypto, validation (2021-01 to 2024-12) | 30 | 48 | +0.27 | **6.4** | 5.8 | 10 | 5 |
| ETF and crypto, common months (2018-01 to 2020-12) | 74 | 36 | +0.19 | **11.2** | 8.7 | 21 | 9 |

How to read it:

- The effective number is `N^2 / sum of squared correlations`. Strategies that never move together count one each; copies
  of one strategy count as one.
- 36 to 72 months is a short sample. Read 10.7 as "about ten", not as a decimal.
- The two asset classes were validated on different years. Together the passes answer between the common-months number
  and the sum of the two classes, not 79.
- Correlation is measured in the past. In a crisis strategies move together more than this table shows.
- It says nothing about whether a strategy has an edge. It says how many separate questions the catalog has answered.

Data: [`evidence/monthly_returns_validation.csv`](../evidence/monthly_returns_validation.csv), monthly net returns of 78 of the 79 records up to the end of validation
(MN-ALC-MLT-001 is a book of three sleeves without a stored monthly series). No holdout month is used.
Recompute: `python3 tools/independence.py`.

The question was asked by a reader under the announcement of the catalog.
