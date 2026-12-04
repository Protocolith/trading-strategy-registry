# Contributing a strategy

Thank you for helping. Every honest record, including a failed one, makes the catalog more useful.

**The easy way (single-instrument daily strategies):** open an issue with the
[Submit a strategy](https://github.com/Protocolith/trading-strategy-registry/issues/new?template=submit-strategy.yml) form.
A bot evaluates the code with Monte-Neo, comments the result and opens the pull request for you (`tools/submission.py`,
`.github/workflows/submission.yml`). The submitted code runs in a job with read-only permissions and no secrets; the job
that comments and opens the pull request never runs it.

**By hand (baskets, cross-sectional ideas, other markets):** follow the steps below and open a pull request.

## Rules

- **Pre-register first.** Write the hypothesis down with Monte-Neo before you look at the validation data. A record whose
  pre-registration is not older than its validation run is rejected.
- **Count every trial.** `n_trials` is every variant you tried, discarded ones included. Under-counting is the most common
  way a backtest lies.
- **Failures are welcome.** A rejected strategy is a useful record and is published like any other.
- **Code under MIT.** Your `strategy.py` is published under the MIT licence of this repository.
- **No market data in the repository.** Name the public source; the reproduce tool downloads it.
- **No investment advice.** Do not describe an entry as a recommendation or a promise of returns.
- English only in files and pull requests.

## Steps

1. **Write the strategy** in `strategies/<your-id>/strategy.py`, following the interfaces of the existing files:
   - `signal(df) -> position per bar` (one instrument; `df` holds OHLCV up to the bar, no look-ahead) for `monte-neo verify`;
   - `scores(panel) -> score per symbol and date` for a cross-sectional idea (`monte-neo alpha`);
   - `returns(panel) -> daily net return` for a multi-leg book.
   Put a `META` dict at the top: title, family, market, instruments, fixed `params` and the `grid` you checked.
   Add a short `card.md`: hypothesis, reference, fixed parameters, how you tested it.
   Use a provisional id `MN-<category>-<asset>-NEW`; the maintainer assigns the number.
2. **Pre-register** before reading the validation window: `monte-neo register --help` (writes the hypothesis, the source
   hash and the planned `n_trials`).
3. **Verify** on the discovery window first, then once on the validation window, with the full trial count:
   `monte-neo verify --ohlcv data.parquet --strategy strategies/<id>/strategy.py --n-trials N --registration <reg-id> --out cert.json`.
   Keep the certificate (`cert.json`).
4. **Open a pull request** with `strategy.py`, `card.md`, the certificate, the data source and the windows you used.
   Use the windows of the catalog when you can (ETFs: discovery before 2015, validation 2015-2020; crypto: discovery
   2017-08..2020-12, validation 2021-2024), so results are comparable.
5. **CI re-runs it** from public data. When the numbers match, the maintainer writes `records/`, `specs/` and
   `reproduce/manifest.json`, freezes and records it on the ledger, and the leaderboard updates (`tools/build_catalog.py`).

## Special thanks

A contributed strategy whose record reaches **ARL above 5** under its pre-registered protocol puts its author in the
*Special thanks* section of the README (`contributors.json`). ARL 6 and above needs real evidence: significance after
the trial penalty and, from level 7, a sealed holdout or a forward record. It is rare, and it is meant to be.

## Forward records

The strongest help is a forward record: run a catalog strategy unchanged on a paper or demo account for months and share
every day of it (issue template *Forward record*). Forward evidence is what can lift an entry above ARL 5.

## Checks before you open the pull request

```bash
python3 tools/check_records.py        # records, specs, code hashes, ledger
python3 tools/build_index.py --check
python3 tools/build_catalog.py --check
```

The record schema is a draft (`schema/strategy-evaluation-1.draft.json`); it may change before the first release.
