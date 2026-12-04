# feedtimer SLV (ETF daily)

**Process, design and verification:** Rostyslav Shcherbyna. **Round 6** of the Strategy Lab, number 61 of the catalog (registration order).

> Not investment advice. A research example for testing a verification pipeline, not a call to trade or a promise of profit. Simulated results do not predict future returns.

## Hypothesis

Long the asset when the feed series is below its 200-day average (feed given per idea). Applied to the SLV ETF; position style: long or flat.

## Reference

intermarket timing. One literature-default parameter set, no tuning.

**Feeds.** The other series are passed as extra lower-case columns `<symbol>_close` of the verified table (the `verify --feeds` layout `<alias>_open ... <alias>_volume`, aligned to the traded asset's bars; `verify --feeds` itself needs a quotes table).

## Fixed parameters

window 200, feed UUP, above False. The grid has one point, so the idea adds exactly one trial to the Lab-wide `n_trials`.

Parameters fixed before any data was looked at; no idea is changed after its first run.

## How it is tested

Daily adjusted ETF bars (Yahoo; open, high, low, close scaled by adjusted close). Discovery slice: before 2015-01-01; pre slice: before 2021-01-01.
There is no sealed slice in round 6: 2021 and later was already opened for the ETF book and is never used as a holdout; the holdout is the forward
record after the freeze date. Costs: commission 1 bps, slippage 2 bps per fill, 252 periods per year.
Performance is never used to order, pick or change an idea. Selection into the book is by correlation of discovery-slice net returns only (see `r6_select.py`).
