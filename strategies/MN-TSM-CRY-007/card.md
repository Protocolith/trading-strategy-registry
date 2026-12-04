# Time-series trend long/short on perpetuals

Round 5, pre-registered 2026-11-21 before any run of this idea. Not investment advice.

- Hypothesis: time-series momentum persists in crypto and shorting through perpetuals captures the down-trends that long-only spot misses.
- Data: Binance USD-M perpetual daily closes and actual funding (perpetual data starts 2020-01, so discovery covers about one year; validation 2021-2024 is the real test). Today's surviving coins: survivorship bias.
- Costs: per-coin perpetual taker fee plus spread (binance_costs.py), turnover charged on every weight change; funding paid by longs and received by shorts. Every result is also computed with doubled costs.
- Parameters fixed a priori in META["params"]; the declared 3-point grid only checks the plateau and every point counts as a trial in n_trials.
- Holdout 2025-01 on is sealed; it opens once, only for a frozen candidate.
