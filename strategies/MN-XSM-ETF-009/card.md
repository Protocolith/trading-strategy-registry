# xs_multi COUNTRY20 (ETF daily)

**Process, design and verification:** Rostyslav Shcherbyna. **Round 6** of the Strategy Lab, number 103 of the catalog (registration order).

> Not investment advice. A research example for testing a verification pipeline, not a call to trade or a promise of profit. Simulated results do not predict future returns.

## Hypothesis

Each component z-scored across the universe per date (only names with all five components finite), score = mean of the five z-scores, smoothed = mean of the score over the last 5 trading days. Applied to the COUNTRY20 universe (20 ETFs); position style: equal-weight top versus bottom third, rebalanced every horizon days.

## Reference

equal-weight z-score composite of 12-1 momentum, minus 5-day return, minus 252-day vol, close/252-day high, same-month seasonality. One literature-default parameter set, no tuning.

## Fixed parameters

lookback 252, skip 21, rev 5, vol 252, hi 252, years 10, smooth 5, horizon 21. The grid has one point, so the idea adds exactly one trial to the Lab-wide `n_trials`.

Parameters fixed before any data was looked at; no idea is changed after its first run.

## How it is tested

Daily adjusted ETF bars (Yahoo; open, high, low, close scaled by adjusted close). Discovery slice: before 2015-01-01; pre slice: before 2021-01-01.
There is no sealed slice in round 6: 2021 and later was already opened for the ETF book and is never used as a holdout; the holdout is the forward
record after the freeze date. Costs: commission 1 bps, slippage 2 bps per fill, 252 periods per year, capital 50 000 for the capacity checks.
Performance is never used to order, pick or change an idea. Selection into the book is by correlation of discovery-slice net returns only (see `r6_select.py`).
