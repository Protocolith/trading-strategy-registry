# Trading Strategy Registry

**An open catalog of trading strategies with honest, reproducible evaluations, failures included.**
Every strategy comes with its full source code (MIT), its pre-registered protocol, a verdict and an
**ARL (Alpha Readiness Level)** from the open-source verifier [Monte-Neo](https://github.com/NeoZorK/Monte-Neo), and a
hash-chained [Protocolith](https://github.com/Protocolith/protocolith) ledger entry. Anyone can re-run any of them with one command.

> ### ⭐ If you find something useful or interesting here, please star this repository.
> It costs you one click, and it is the only signal that tells us people want this kept open and growing.
> Stars on [Monte-Neo](https://github.com/NeoZorK/Monte-Neo) (the verifier) help just as much.

> **Not investment advice. Educational and research material.** These are backtests under a stated protocol, published as
> they are, good and bad. Nothing here says a strategy will make money. Re-check everything yourself and make your own
> decisions; trading can lose all of your capital.

## Related research

- **The Alpha Readiness Level: A Calibrated Evidence Scale for Trading-Strategy Backtests** — [Zenodo](https://doi.org/10.5281/zenodo.24630078) · [SSRN](https://ssrn.com/abstract=7764318) · [SSRN DOI](https://doi.org/10.2139/ssrn.7764318).
- **Phantom Mean Reversion: How Rolling Hedge Ratios Manufacture Profits in Pairs-Trading Backtests** — [Zenodo](https://doi.org/10.5281/zenodo.24561375) · [SSRN](https://ssrn.com/abstract=7757379) · [SSRN DOI](https://doi.org/10.2139/ssrn.7757379).

> The current strategy catalog is an evolving research release. A more comprehensive version will be published after the complete verification and validation of Monte-Neo v0.58.0.

## The catalog in numbers

<!-- BEGIN SUMMARY -->
- **169 strategies**, 168 reproducible with one command: 105 etf, 63 crypto, 1 multi-asset.
- Verdicts: NEEDS_MORE_EVIDENCE 102, REJECT 61, PASS_WITH_WARNINGS 6.
- ARL (Alpha Readiness Level, 0-9) under the current rules `arl-rules/2`: level 1: 9, level 2: 49, level 3: 107, level 5: 1. Highest: **5**. (3 earlier records keep their level under `arl-rules/1`: MN-ALC-MLT-001 1, MN-TSM-CRY-001 5, MN-TSM-CRY-002 4.)
- Lab validation gate passed: 79 of 169. A passed gate is a backtest result, not a holdout or live result.
- **No strategy here is proven robust yet.** None has a holdout or forward record above ARL 5. Finding one, together, is the point.
<!-- END SUMMARY -->

The goal of this project: **find a robust strategy together, in the open.** A backtest is the first gate, not the last. What is
missing is forward evidence: paper and demo-account records over months. We do not have those records yet, so the
strongest entries below are candidates, not winners. You can help (see [How to help](#how-to-help)).

## Reproduce any strategy with one command

```bash
git clone https://github.com/Protocolith/trading-strategy-registry && cd trading-strategy-registry
uv run tools/reproduce.py MN-MR-ETF-004      # any id from the tables below; uv: https://docs.astral.sh/uv/
```

It downloads the public data (Yahoo for ETFs, data.binance.vision for crypto), runs the published code through the same
pipeline and Monte-Neo version as the original run, and prints the verdict, ARL and Sharpe next to the record's numbers.
A single-asset strategy takes about a minute. A cross-sectional crypto strategy over the wide universe downloads the history
of several hundred coins the first time (cached after that). `uv run tools/reproduce.py --list` prints every id.
Data providers sometimes revise history (Yahoo revised the DBC volumes, for example). The record keeps the original
result; when a revision moves a number, the tool says so and the verdict and ARL are still compared.

**No install at all:** fork the repository, open *Actions → Reproduce a strategy → Run workflow*, type an id. GitHub runs it
and shows the comparison in the job summary.

## Leaderboard

The 25 strongest entries that passed their gate, ranked by ARL, then by validation net Sharpe with **doubled** trading costs.
Validation window: 2015-2020 for ETFs, 2021-2024 for crypto. The full list of every record is in **[docs/catalog.md](docs/catalog.md)**.

<!-- BEGIN LEADERBOARD -->
| # | Id | Strategy | Asset | Verdict | ARL | Sharpe | Sharpe, 2x costs | Max DD | Reproduce |
|---:|---|---|---|---|---:|---:|---:|---:|---|
| 1 | [MN-XSM-CRY-009](records/MN-XSM-CRY-009.json) | Composite of cross-sectional scores (LHZ), long-short, BTC-hedged, top 60 liquid coins | crypto | NEEDS_MORE_EVIDENCE | 5 | 1.22 | 1.11 | 30 % | `uv run tools/reproduce.py MN-XSM-CRY-009` |
| 2 | [MN-TSM-CRY-003](records/MN-TSM-CRY-003.json) | Trend basket: volatility-scaled time-series momentum, 18 coins | crypto | NEEDS_MORE_EVIDENCE | 3 | 1.39 | 1.38 | 57 % | `uv run tools/reproduce.py MN-TSM-CRY-003` |
| 3 | [MN-XSM-CRY-025](records/MN-XSM-CRY-025.json) | Composite of cross-sectional scores (LHI), long-short, BTC-hedged, top 60 liquid coins | crypto | NEEDS_MORE_EVIDENCE | 3 | 1.40 | 1.19 | 23 % | `uv run tools/reproduce.py MN-XSM-CRY-025` |
| 4 | [MN-FAC-CRY-001](records/MN-FAC-CRY-001.json) | Betting against beta: long low-beta, short high-beta coins (BTC-hedged) | crypto | NEEDS_MORE_EVIDENCE | 3 | 1.20 | 1.17 | 41 % | `uv run tools/reproduce.py MN-FAC-CRY-001` |
| 5 | [MN-XSM-CRY-018](records/MN-XSM-CRY-018.json) | Composite of cross-sectional scores (LHI), long-short, BTC-hedged, top 30 liquid coins | crypto | NEEDS_MORE_EVIDENCE | 3 | 1.30 | 1.09 | 20 % | `uv run tools/reproduce.py MN-XSM-CRY-018` |
| 6 | [MN-FAC-CRY-004](records/MN-FAC-CRY-004.json) | Betting against beta (long window), long-short, BTC-hedged, reversed sign, top 30 liquid coins | crypto | NEEDS_MORE_EVIDENCE | 3 | 1.12 | 1.06 | 30 % | `uv run tools/reproduce.py MN-FAC-CRY-004` |
| 7 | [MN-XSM-CRY-001](records/MN-XSM-CRY-001.json) | Trend versus market: long-short on distance above SMA relative to BTC | crypto | NEEDS_MORE_EVIDENCE | 3 | 1.01 | 0.93 | 30 % | `uv run tools/reproduce.py MN-XSM-CRY-001` |
| 8 | [MN-MR-ETF-009](records/MN-MR-ETF-009.json) | Internal bar strength reversion (Pagonidis 2013 (internal bar strength)), QQQ | etf | NEEDS_MORE_EVIDENCE | 3 | 1.09 | 0.90 | 14 % | `uv run tools/reproduce.py MN-MR-ETF-009` |
| 9 | [MN-XSM-CRY-024](records/MN-XSM-CRY-024.json) | Composite of cross-sectional scores (LHZ), long-short, BTC-hedged, top 30 liquid coins | crypto | NEEDS_MORE_EVIDENCE | 3 | 1.00 | 0.90 | 28 % | `uv run tools/reproduce.py MN-XSM-CRY-024` |
| 10 | [MN-TSM-CRY-006](records/MN-TSM-CRY-006.json) | Volatility-targeted trend, BTC | crypto | NEEDS_MORE_EVIDENCE | 3 | 0.92 | 0.86 | 32 % | `uv run tools/reproduce.py MN-TSM-CRY-006` |
| 11 | [MN-MAC-ETF-004](records/MN-MAC-ETF-004.json) | Credit spread timing (high yield vs Treasuries), SPY | etf | NEEDS_MORE_EVIDENCE | 3 | 0.87 | 0.82 | 13 % | `uv run tools/reproduce.py MN-MAC-ETF-004` |
| 12 | [MN-TSM-ETF-012](records/MN-TSM-ETF-012.json) | 200-day moving average filter, QQQ | etf | NEEDS_MORE_EVIDENCE | 3 | 0.82 | 0.81 | 23 % | `uv run tools/reproduce.py MN-TSM-ETF-012` |
| 13 | [MN-MAC-ETF-005](records/MN-MAC-ETF-005.json) | Intermarket timing from another market's trend, EEM | etf | NEEDS_MORE_EVIDENCE | 3 | 0.80 | 0.79 | 24 % | `uv run tools/reproduce.py MN-MAC-ETF-005` |
| 14 | [MN-TSM-CRY-005](records/MN-TSM-CRY-005.json) | Time-series momentum, BTC | crypto | NEEDS_MORE_EVIDENCE | 3 | 0.83 | 0.78 | 58 % | `uv run tools/reproduce.py MN-TSM-CRY-005` |
| 15 | [MN-XSM-CRY-002](records/MN-XSM-CRY-002.json) | BTC-neutral residual momentum, long-short, 18 coins | crypto | NEEDS_MORE_EVIDENCE | 3 | 0.88 | 0.77 | 20 % | `uv run tools/reproduce.py MN-XSM-CRY-002` |
| 16 | [MN-MR-ETF-003](records/MN-MR-ETF-003.json) | Composite of four short-term reversion and calendar rules, QQQ | etf | NEEDS_MORE_EVIDENCE | 3 | 0.92 | 0.77 | 6 % | `uv run tools/reproduce.py MN-MR-ETF-003` |
| 17 | [MN-TSM-ETF-013](records/MN-TSM-ETF-013.json) | 200-day moving average filter, SPY | etf | NEEDS_MORE_EVIDENCE | 3 | 0.74 | 0.72 | 18 % | `uv run tools/reproduce.py MN-TSM-ETF-013` |
| 18 | [MN-XSM-CRY-021](records/MN-XSM-CRY-021.json) | Composite of cross-sectional scores (MLB), long-short, BTC-hedged, top 30 liquid coins | crypto | NEEDS_MORE_EVIDENCE | 3 | 0.85 | 0.71 | 23 % | `uv run tools/reproduce.py MN-XSM-CRY-021` |
| 19 | [MN-CAR-CRY-003](records/MN-CAR-CRY-003.json) | Funding crowding: short coins with the highest trailing perpetual funding, long the lowest (BTC-hedged) | crypto | NEEDS_MORE_EVIDENCE | 3 | 0.78 | 0.70 | 45 % | `uv run tools/reproduce.py MN-CAR-CRY-003` |
| 20 | [MN-XSM-CRY-007](records/MN-XSM-CRY-007.json) | Distance to the recent high, long-short, BTC-hedged, top 30 liquid coins | crypto | NEEDS_MORE_EVIDENCE | 3 | 1.09 | 0.69 | 28 % | `uv run tools/reproduce.py MN-XSM-CRY-007` |
| 21 | [MN-MAC-ETF-003](records/MN-MAC-ETF-003.json) | Credit spread timing (high yield vs Treasuries), IWM | etf | NEEDS_MORE_EVIDENCE | 3 | 0.71 | 0.67 | 17 % | `uv run tools/reproduce.py MN-MAC-ETF-003` |
| 22 | [MN-TSM-CRY-004](records/MN-TSM-CRY-004.json) | SMA trend filter, ETH | crypto | NEEDS_MORE_EVIDENCE | 3 | 0.67 | 0.63 | 75 % | `uv run tools/reproduce.py MN-TSM-CRY-004` |
| 23 | [MN-TSM-ETF-021](records/MN-TSM-ETF-021.json) | 12-month time-series momentum, IEF | etf | NEEDS_MORE_EVIDENCE | 3 | 0.60 | 0.59 | 10 % | `uv run tools/reproduce.py MN-TSM-ETF-021` |
| 24 | [MN-XSM-CRY-011](records/MN-XSM-CRY-011.json) | Composite of cross-sectional scores (BH), long-short, BTC-hedged, top 30 liquid coins | crypto | NEEDS_MORE_EVIDENCE | 3 | 0.67 | 0.58 | 36 % | `uv run tools/reproduce.py MN-XSM-CRY-011` |
| 25 | [MN-XSM-CRY-013](records/MN-XSM-CRY-013.json) | Composite of cross-sectional scores (VLH), long-short, BTC-hedged, top 60 liquid coins | crypto | NEEDS_MORE_EVIDENCE | 3 | 0.67 | 0.54 | 40 % | `uv run tools/reproduce.py MN-XSM-CRY-013` |
<!-- END LEADERBOARD -->

How to read a row: **ARL** (0-9) measures how much evidence a backtest carries after paying for every variant tried (here
`n_trials` = 6881, every variant the lab ever tried). Levels 1-3 mean "clean and honest, but not yet statistically proven";
level 5 needs significance after that penalty; levels 7+ need an untouched holdout or a forward record. **Verdict** is the
Monte-Neo verifier's (look-ahead, repaint, data, overfitting and cost checks). Read the record for the full metrics and
the reasons.

## How to help

1. **Star the repository.** Visibility is what keeps an open project alive.
2. **Reproduce a strategy** and tell us when your numbers differ: [open an issue](../../issues/new/choose).
3. **Forward-test a candidate** on a paper or demo account and share the record (an issue with your daily returns).
   Forward records are the evidence that can move a strategy above ARL 5, and the thing this catalog lacks most.
4. **Submit your own strategy**, good or bad. A well-documented failure saves everyone else the time:
   see [CONTRIBUTING.md](CONTRIBUTING.md).

## Submit your strategy

**No git needed:** open an issue with the form **[Submit a strategy](../../issues/new?template=submit-strategy.yml)**.

1. Fill in the form: name, market (an ETF or a Binance spot pair), instrument, position style, the number of variants you
   tried, the hypothesis, and paste your `strategy.py` with `signal(df)`. The form shows an example.
2. The bot freezes your code (its SHA-256 and the time of the issue go on the ledger), runs it through Monte-Neo on the
   catalog windows and comments the verdict, the ARL and every warning. Edit the issue to fix a problem; it runs again.
3. The bot opens a pull request that adds your strategy to the catalog; a maintainer merges it with one click. Failures
   are published like successes.

Baskets, cross-sectional ideas and other markets: open a pull request by hand (see [CONTRIBUTING.md](CONTRIBUTING.md)).

## Special thanks

People who support this project with a strategy of their own that reaches **ARL above 5** under its pre-registered protocol:

<!-- BEGIN THANKS -->
*No one yet. Be the first: contribute a strategy that reaches **ARL above 5** under its pre-registered protocol and your name goes here, with a link to your record.*
<!-- END THANKS -->

## What an entry holds

| Part | Where | Content |
|---|---|---|
| Code | `strategies/<id>/strategy.py` | the exact strategy (MIT), its SHA-256 on the ledger |
| Card | `strategies/<id>/card.md` | hypothesis, reference, fixed parameters, how it was tested |
| Specification | `specs/<id>.spec.json` | rules, universe, parameters, costs, data source, reproduce command |
| Evaluation | `records/<id>.json` | verdict, ARL, metrics by window and year, gate, protocol hashes |
| Ledger | `ledger/ledger.jsonl` | Protocolith freeze and record entries, hash-chained |
| Pipeline | `reproduce/lab/` | the lab code that produced every number (data slices, costs, economics) |

Market data is never stored here; the reproduce tool downloads it from the public source.

Catalog ids: `MN-<category>-<asset class>-<number>`, for example `MN-TSM-ETF-003` (time-series momentum on an ETF). Ids are
never reused; a re-evaluated strategy gets a new protocol version on the ledger under the same id.

## Layout

```
records/     evaluation records (schema: schema/strategy-evaluation-1.draft.json)
specs/       specifications
strategies/  code and cards (MIT); strategies/_common holds shared helpers
reproduce/   lab pipeline and manifest.json (id -> lab idea, n_trials, expected numbers)
ledger/      Protocolith ledger
tools/       reproduce.py, reproduce_all.py, submission.py, build_catalog.py, build_index.py, check_records.py
docs/        catalog.md (every record), try.md, index.md
index.json   machine-readable list read by `monte-neo registry`
```

## License

Code and tools: [MIT](LICENSE). Evaluation records: CC BY 4.0 (named in each record). Market data belongs to its providers
and is not redistributed.
