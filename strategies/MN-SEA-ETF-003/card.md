# tom EFA (ETF daily)

**Process, design and verification:** Rostyslav Shcherbyna. **Round 6** of the Strategy Lab, number 47 of the catalog (registration order).

> Not investment advice. A research example for testing a verification pipeline, not a call to trade or a promise of profit. Simulated results do not predict future returns.

## Hypothesis

Long from the last trading day of the month through the third trading day of the next. Applied to the EFA ETF; position style: long or flat.

## Reference

Lakonishok, Smidt 1988. One literature-default parameter set, no tuning.

**Calendar.** Trading days of a month come from the same scheduled NYSE holiday rules as in the pre-holiday idea (not from the bars): bought at the close of the last trading day, sold at the close of the third trading day of the next month.

## Fixed parameters

before 1, after 3. The grid has one point, so the idea adds exactly one trial to the Lab-wide `n_trials`.

Parameters fixed before any data was looked at; no idea is changed after its first run.

## How it is tested

Daily adjusted ETF bars (Yahoo; open, high, low, close scaled by adjusted close). Discovery slice: before 2015-01-01; pre slice: before 2021-01-01.
There is no sealed slice in round 6: 2021 and later was already opened for the ETF book and is never used as a holdout; the holdout is the forward
record after the freeze date. Costs: commission 1 bps, slippage 2 bps per fill, 252 periods per year.
Performance is never used to order, pick or change an idea. Selection into the book is by correlation of discovery-slice net returns only (see `r6_select.py`).
