# rsi2 IWM (ETF daily)

**Process, design and verification:** Rostyslav Shcherbyna. **Round 6** of the Strategy Lab, number 29 of the catalog (registration order).

> Not investment advice. A research example for testing a verification pipeline, not a call to trade or a promise of profit. Simulated results do not predict future returns.

## Hypothesis

Long when RSI(2) < 10 and the close is above the 200-day average; exit when RSI(2) > 70. Applied to the IWM ETF; position style: long or flat.

## Reference

Connors, Alvarez 2009. One literature-default parameter set, no tuning.

## Fixed parameters

rsi 2, entry 10, exit 70, trend 200. The grid has one point, so the idea adds exactly one trial to the Lab-wide `n_trials`.

Parameters fixed before any data was looked at; no idea is changed after its first run.

## How it is tested

Daily adjusted ETF bars (Yahoo; open, high, low, close scaled by adjusted close). Discovery slice: before 2015-01-01; pre slice: before 2021-01-01.
There is no sealed slice in round 6: 2021 and later was already opened for the ETF book and is never used as a holdout; the holdout is the forward
record after the freeze date. Costs: commission 1 bps, slippage 2 bps per fill, 252 periods per year.
Performance is never used to order, pick or change an idea. Selection into the book is by correlation of discovery-slice net returns only (see `r6_select.py`).
