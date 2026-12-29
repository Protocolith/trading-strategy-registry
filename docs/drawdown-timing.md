# Is the shallow drawdown a merit of the signal?

One number per strategy, on the same scale for the whole catalog: the share of time-shifted copies of the strategy whose
maximum drawdown was as shallow as the real one, or shallower. The copies keep the exposure, turnover, holding periods and
costs; only the timing is gone.

- **Near 0**: the timing made the drawdown shallow. Almost no copy did as well.
- **Near 0.5**: the drawdown is what this exposure gives with random timing.
- **Near 1**: the timing made the drawdown worse.

| Records | Strategies | Median share | Share at most 0.05 | Expected by chance |
|---|---|---|---|---|
| ETF, all with positions | 105 | 0.44 | 9 | about 5 |
| ETF, passed the validation gate | 48 | 0.35 | 8 | about 2 |
| Crypto, all with positions | 52 | 0.18 | 17 | about 3 |
| Crypto, passed the validation gate | 26 | 0.05 | 13 | about 1 |

How to read it:

- It is a description of a past window, not a gate. No verdict, ARL or medal in this registry depends on it.
- A maximum drawdown is one event. The number is much noisier than a Sharpe ratio, and copies shifted by similar amounts
  resemble each other, so 200 copies are far fewer than 200 independent tests.
- The records that passed the gate were chosen by their return in the same window, so a low share is partly selection.
- With this many strategies some land below 0.05 by luck: compare with the last column.
- Strategies of one family overlap (see [How many independent results?](independence.md)).
- Crypto is mostly one idea in one window: 12 of its 17 shares at or below 0.05 belong to cross-sectional momentum
  (XSM), all measured on 2021 to 2024. Do not count them as separate findings.

## One row per family

Thirty versions of one idea are not thirty findings. Here every family counts once, by the median of its strategies.

| Family | Crypto strategies | Crypto median | ETF strategies | ETF median |
|---|---|---|---|---|
| calendar (SEA) | 1 | 0.19 | 9 | 0.45 |
| carry signal (CAR) | 1 | 0.11 | 0 | - |
| cross-sectional momentum (XSM) | 32 | 0.11 | 16 | 0.91 |
| cross-sectional reversal (XSR) | 0 | - | 6 | 0.40 |
| factors (FAC) | 5 | 0.05 | 9 | 0.52 |
| intermarket timing (MAC) | 0 | - | 8 | 0.39 |
| mean reversion (MR) | 9 | 0.53 | 27 | 0.53 |
| trend (TSM) | 4 | 0.23 | 26 | 0.28 |
| volatility (VOL) | 0 | - | 4 | 0.17 |
| **Median of the families** | 6 families | **0.15** | 8 families | **0.42** |

With only cross-sectional momentum counted once, the crypto median is 0.22. The crypto number stays below the ETF number,
but this is a hint and not proof: there are few families, some have a single strategy, and all crypto records share one
market and the same four years.

## Every strategy

| Strategy | Time in market | Max drawdown | Median of the copies | Share as shallow | Gate |
|---|---|---|---|---|---|
| [MN-MR-CRY-004](../records/MN-MR-CRY-004.json) | 100% | 14.6% | 41.0% | **0.00** | failed |
| [MN-XSM-CRY-003](../records/MN-XSM-CRY-003.json) | 100% | 21.7% | 56.8% | **0.00** | failed |
| [MN-XSM-CRY-018](../records/MN-XSM-CRY-018.json) | 100% | 20.3% | 67.2% | **0.00** | passed |
| [MN-FAC-CRY-004](../records/MN-FAC-CRY-004.json) | 100% | 29.5% | 56.9% | **0.01** | passed |
| [MN-XSM-CRY-002](../records/MN-XSM-CRY-002.json) | 100% | 20.1% | 53.2% | **0.01** | passed |
| [MN-XSM-CRY-025](../records/MN-XSM-CRY-025.json) | 100% | 23.3% | 62.6% | **0.01** | passed |
| [MN-XSM-CRY-029](../records/MN-XSM-CRY-029.json) | 100% | 26.6% | 54.1% | **0.01** | passed |
| [MN-TSM-ETF-012](../records/MN-TSM-ETF-012.json) | 87% | 22.7% | 28.6% | **0.01** | passed |
| [MN-XSM-CRY-030](../records/MN-XSM-CRY-030.json) | 100% | 32.4% | 71.0% | **0.01** | failed |
| [MN-FAC-ETF-001](../records/MN-FAC-ETF-001.json) | 100% | 17.7% | 21.9% | **0.01** | failed |
| [MN-MAC-ETF-003](../records/MN-MAC-ETF-003.json) | 62% | 17.3% | 37.1% | **0.01** | passed |
| [MN-TSM-ETF-016](../records/MN-TSM-ETF-016.json) | 57% | 24.6% | 34.0% | **0.01** | passed |
| [MN-XSM-CRY-021](../records/MN-XSM-CRY-021.json) | 100% | 22.7% | 59.5% | **0.01** | passed |
| [MN-FAC-CRY-001](../records/MN-FAC-CRY-001.json) | 100% | 40.8% | 58.4% | **0.03** | passed |
| [MN-XSM-CRY-007](../records/MN-XSM-CRY-007.json) | 100% | 28.0% | 54.3% | **0.03** | passed |
| [MN-MAC-ETF-004](../records/MN-MAC-ETF-004.json) | 62% | 13.1% | 28.3% | **0.03** | passed |
| [MN-TSM-ETF-013](../records/MN-TSM-ETF-013.json) | 85% | 17.5% | 33.7% | **0.03** | passed |
| [MN-TSM-ETF-015](../records/MN-TSM-ETF-015.json) | 34% | 13.5% | 29.9% | **0.03** | passed |
| [MN-XSM-CRY-027](../records/MN-XSM-CRY-027.json) | 100% | 36.7% | 67.7% | **0.04** | passed |
| [MN-TSM-CRY-006](../records/MN-TSM-CRY-006.json) | 57% | 32.2% | 54.8% | **0.04** | passed |
| [MN-XSM-CRY-001](../records/MN-XSM-CRY-001.json) | 100% | 29.5% | 52.6% | **0.04** | passed |
| [MN-XSM-CRY-011](../records/MN-XSM-CRY-011.json) | 100% | 36.5% | 64.0% | **0.04** | passed |
| [MN-XSM-CRY-024](../records/MN-XSM-CRY-024.json) | 100% | 28.4% | 60.0% | **0.04** | passed |
| [MN-FAC-CRY-003](../records/MN-FAC-CRY-003.json) | 100% | 29.6% | 52.6% | **0.04** | failed |
| [MN-MR-ETF-006](../records/MN-MR-ETF-006.json) | 20% | 14.0% | 25.6% | **0.04** | passed |
| [MN-MR-ETF-019](../records/MN-MR-ETF-019.json) | 10% | 7.1% | 15.2% | **0.05** | passed |
| [MN-MAC-ETF-002](../records/MN-MAC-ETF-002.json) | 62% | 8.2% | 19.4% | **0.06** | passed |
| [MN-XSM-CRY-009](../records/MN-XSM-CRY-009.json) | 100% | 30.0% | 57.0% | **0.06** | passed |
| [MN-SEA-ETF-001](../records/MN-SEA-ETF-001.json) | 4% | 4.2% | 9.7% | **0.06** | passed |
| [MN-FAC-ETF-003](../records/MN-FAC-ETF-003.json) | 100% | 11.8% | 14.6% | **0.07** | failed |
| [MN-XSM-CRY-005](../records/MN-XSM-CRY-005.json) | 100% | 28.3% | 47.2% | **0.07** | failed |
| [MN-VOL-ETF-002](../records/MN-VOL-ETF-002.json) | 47% | 16.8% | 26.8% | **0.10** | failed |
| [MN-XSM-CRY-006](../records/MN-XSM-CRY-006.json) | 100% | 34.9% | 53.9% | **0.10** | failed |
| [MN-XSM-CRY-014](../records/MN-XSM-CRY-014.json) | 100% | 31.9% | 55.4% | **0.10** | failed |
| [MN-CAR-CRY-003](../records/MN-CAR-CRY-003.json) | 100% | 44.6% | 71.5% | **0.11** | passed |
| [MN-XSM-CRY-008](../records/MN-XSM-CRY-008.json) | 100% | 33.4% | 68.6% | **0.12** | failed |
| [MN-TSM-ETF-018](../records/MN-TSM-ETF-018.json) | 32% | 8.2% | 11.8% | **0.13** | failed |
| [MN-VOL-ETF-004](../records/MN-VOL-ETF-004.json) | 49% | 13.5% | 22.7% | **0.13** | passed |
| [MN-TSM-ETF-025](../records/MN-TSM-ETF-025.json) | 65% | 10.0% | 14.0% | **0.14** | failed |
| [MN-MR-CRY-008](../records/MN-MR-CRY-008.json) | 100% | 28.6% | 44.5% | **0.15** | failed |
| [MN-XSR-ETF-002](../records/MN-XSR-ETF-002.json) | 100% | 7.4% | 11.9% | **0.15** | failed |
| [MN-FAC-ETF-008](../records/MN-FAC-ETF-008.json) | 100% | 6.9% | 9.8% | **0.16** | failed |
| [MN-TSM-ETF-011](../records/MN-TSM-ETF-011.json) | 76% | 25.9% | 42.2% | **0.17** | passed |
| [MN-TSM-ETF-026](../records/MN-TSM-ETF-026.json) | 69% | 22.0% | 42.4% | **0.17** | failed |
| [MN-TSM-ETF-023](../records/MN-TSM-ETF-023.json) | 90% | 31.3% | 33.7% | **0.17** | passed |
| [MN-XSM-CRY-032](../records/MN-XSM-CRY-032.json) | 100% | 48.6% | 71.0% | **0.17** | failed |
| [MN-TSM-CRY-005](../records/MN-TSM-CRY-005.json) | 59% | 58.0% | 68.5% | **0.17** | passed |
| [MN-SEA-CRY-001](../records/MN-SEA-CRY-001.json) | 21% | 31.6% | 50.5% | **0.19** | passed |
| [MN-TSM-ETF-010](../records/MN-TSM-ETF-010.json) | 70% | 27.7% | 41.1% | **0.20** | passed |
| [MN-VOL-ETF-003](../records/MN-VOL-ETF-003.json) | 42% | 16.3% | 21.3% | **0.20** | failed |
| [MN-XSM-CRY-019](../records/MN-XSM-CRY-019.json) | 100% | 44.2% | 57.1% | **0.20** | passed |
| [MN-XSM-CRY-013](../records/MN-XSM-CRY-013.json) | 100% | 40.4% | 51.3% | **0.20** | passed |
| [MN-XSM-CRY-020](../records/MN-XSM-CRY-020.json) | 100% | 47.2% | 63.1% | **0.20** | passed |
| [MN-XSM-CRY-031](../records/MN-XSM-CRY-031.json) | 100% | 35.7% | 49.5% | **0.21** | passed |
| [MN-XSM-ETF-008](../records/MN-XSM-ETF-008.json) | 100% | 14.2% | 16.4% | **0.21** | failed |
| [MN-MR-CRY-007](../records/MN-MR-CRY-007.json) | 100% | 42.2% | 53.5% | **0.22** | failed |
| [MN-MR-ETF-023](../records/MN-MR-ETF-023.json) | 16% | 11.6% | 15.5% | **0.23** | passed |
| [MN-MR-ETF-027](../records/MN-MR-ETF-027.json) | 14% | 10.3% | 14.2% | **0.23** | passed |
| [MN-MR-ETF-009](../records/MN-MR-ETF-009.json) | 16% | 13.5% | 18.3% | **0.24** | passed |
| [MN-TSM-ETF-001](../records/MN-TSM-ETF-001.json) | 63% | 27.0% | 35.8% | **0.25** | passed |
| [MN-TSM-ETF-009](../records/MN-TSM-ETF-009.json) | 59% | 32.8% | 34.4% | **0.25** | passed |
| [MN-MR-ETF-008](../records/MN-MR-ETF-008.json) | 19% | 17.3% | 23.6% | **0.27** | passed |
| [MN-SEA-ETF-005](../records/MN-SEA-ETF-005.json) | 14% | 9.9% | 13.3% | **0.27** | passed |
| [MN-TSM-ETF-007](../records/MN-TSM-ETF-007.json) | 55% | 56.1% | 69.4% | **0.28** | passed |
| [MN-XSM-CRY-026](../records/MN-XSM-CRY-026.json) | 100% | 42.9% | 49.8% | **0.28** | passed |
| [MN-SEA-ETF-002](../records/MN-SEA-ETF-002.json) | 4% | 5.5% | 7.6% | **0.28** | failed |
| [MN-TSM-CRY-003](../records/MN-TSM-CRY-003.json) | 96% | 57.4% | 63.4% | **0.28** | passed |
| [MN-TSM-ETF-014](../records/MN-TSM-ETF-014.json) | 67% | 27.6% | 42.4% | **0.29** | failed |
| [MN-MR-CRY-005](../records/MN-MR-CRY-005.json) | 100% | 50.3% | 57.5% | **0.30** | failed |
| [MN-XSM-CRY-004](../records/MN-XSM-CRY-004.json) | 100% | 37.8% | 45.9% | **0.30** | passed |
| [MN-MR-ETF-003](../records/MN-MR-ETF-003.json) | 39% | 6.5% | 7.9% | **0.30** | passed |
| [MN-XSR-ETF-005](../records/MN-XSR-ETF-005.json) | 100% | 15.1% | 17.6% | **0.30** | failed |
| [MN-XSM-ETF-007](../records/MN-XSM-ETF-007.json) | 100% | 11.1% | 12.0% | **0.33** | failed |
| [MN-MR-ETF-001](../records/MN-MR-ETF-001.json) | 40% | 6.7% | 8.3% | **0.34** | passed |
| [MN-MAC-ETF-005](../records/MN-MAC-ETF-005.json) | 39% | 24.3% | 28.4% | **0.36** | passed |
| [MN-TSM-ETF-005](../records/MN-TSM-ETF-005.json) | 62% | 22.7% | 26.8% | **0.36** | failed |
| [MN-MR-ETF-024](../records/MN-MR-ETF-024.json) | 14% | 11.1% | 12.4% | **0.38** | passed |
| [MN-SEA-ETF-004](../records/MN-SEA-ETF-004.json) | 14% | 15.4% | 17.0% | **0.38** | failed |
| [MN-XSR-ETF-003](../records/MN-XSR-ETF-003.json) | 100% | 15.9% | 18.0% | **0.38** | failed |
| [MN-XSM-CRY-023](../records/MN-XSM-CRY-023.json) | 100% | 54.1% | 59.0% | **0.38** | failed |
| [MN-TSM-ETF-017](../records/MN-TSM-ETF-017.json) | 52% | 24.0% | 28.9% | **0.39** | passed |
| [MN-TSM-ETF-006](../records/MN-TSM-ETF-006.json) | 53% | 20.2% | 22.6% | **0.40** | passed |
| [MN-MR-ETF-004](../records/MN-MR-ETF-004.json) | 39% | 7.0% | 7.6% | **0.41** | passed |
| [MN-MAC-ETF-006](../records/MN-MAC-ETF-006.json) | 39% | 14.7% | 16.5% | **0.41** | passed |
| [MN-XSR-ETF-001](../records/MN-XSR-ETF-001.json) | 100% | 20.4% | 22.0% | **0.42** | failed |
| [MN-XSM-CRY-028](../records/MN-XSM-CRY-028.json) | 100% | 51.2% | 52.6% | **0.42** | failed |
| [MN-MR-ETF-022](../records/MN-MR-ETF-022.json) | 13% | 13.6% | 15.1% | **0.43** | passed |
| [MN-FAC-ETF-006](../records/MN-FAC-ETF-006.json) | 100% | 13.3% | 14.0% | **0.43** | failed |
| [MN-MR-ETF-005](../records/MN-MR-ETF-005.json) | 18% | 17.2% | 19.3% | **0.43** | passed |
| [MN-TSM-ETF-022](../records/MN-TSM-ETF-022.json) | 43% | 30.4% | 33.1% | **0.43** | passed |
| [MN-VOL-ETF-001](../records/MN-VOL-ETF-001.json) | 51% | 32.5% | 33.5% | **0.44** | passed |
| [MN-SEA-ETF-003](../records/MN-SEA-ETF-003.json) | 14% | 13.6% | 14.5% | **0.45** | failed |
| [MN-TSM-ETF-020](../records/MN-TSM-ETF-020.json) | 59% | 19.5% | 19.8% | **0.47** | passed |
| [MN-XSM-CRY-022](../records/MN-XSM-CRY-022.json) | 100% | 41.9% | 43.2% | **0.47** | failed |
| [MN-MAC-ETF-007](../records/MN-MAC-ETF-007.json) | 39% | 33.6% | 34.4% | **0.49** | passed |
| [MN-MR-ETF-020](../records/MN-MR-ETF-020.json) | 12% | 12.2% | 12.2% | **0.49** | passed |
| [MN-XSM-ETF-011](../records/MN-XSM-ETF-011.json) | 100% | 16.9% | 16.9% | **0.50** | failed |
| [MN-FAC-ETF-002](../records/MN-FAC-ETF-002.json) | 100% | 10.5% | 10.4% | **0.52** | failed |
| [MN-MR-CRY-006](../records/MN-MR-CRY-006.json) | 100% | 45.8% | 45.0% | **0.53** | failed |
| [MN-MR-ETF-007](../records/MN-MR-ETF-007.json) | 18% | 22.1% | 21.3% | **0.53** | failed |
| [MN-XSM-CRY-010](../records/MN-XSM-CRY-010.json) | 100% | 45.8% | 45.0% | **0.53** | failed |
| [MN-XSM-CRY-016](../records/MN-XSM-CRY-016.json) | 100% | 53.8% | 52.2% | **0.54** | failed |
| [MN-TSM-ETF-004](../records/MN-TSM-ETF-004.json) | 59% | 17.8% | 15.9% | **0.57** | failed |
| [MN-MR-CRY-009](../records/MN-MR-CRY-009.json) | 14% | 43.0% | 40.4% | **0.58** | failed |
| [MN-MR-ETF-025](../records/MN-MR-ETF-025.json) | 9% | 20.6% | 19.0% | **0.58** | failed |
| [MN-XSM-ETF-001](../records/MN-XSM-ETF-001.json) | 100% | 17.4% | 16.2% | **0.58** | failed |
| [MN-MR-ETF-010](../records/MN-MR-ETF-010.json) | 17% | 18.8% | 16.8% | **0.59** | passed |
| [MN-TSM-CRY-004](../records/MN-TSM-CRY-004.json) | 60% | 75.0% | 72.7% | **0.60** | passed |
| [MN-MR-ETF-013](../records/MN-MR-ETF-013.json) | 6% | 8.8% | 7.7% | **0.61** | passed |
| [MN-TSM-ETF-008](../records/MN-TSM-ETF-008.json) | 66% | 15.8% | 14.5% | **0.61** | passed |
| [MN-MR-ETF-002](../records/MN-MR-ETF-002.json) | 41% | 12.6% | 11.0% | **0.62** | passed |
| [MN-XSM-CRY-015](../records/MN-XSM-CRY-015.json) | 100% | 48.1% | 42.3% | **0.63** | passed |
| [MN-FAC-ETF-009](../records/MN-FAC-ETF-009.json) | 100% | 14.2% | 12.5% | **0.64** | failed |
| [MN-MR-CRY-001](../records/MN-MR-CRY-001.json) | 24% | 58.2% | 53.7% | **0.64** | failed |
| [MN-MR-ETF-018](../records/MN-MR-ETF-018.json) | 15% | 15.8% | 13.5% | **0.64** | passed |
| [MN-XSM-CRY-017](../records/MN-XSM-CRY-017.json) | 100% | 54.4% | 48.7% | **0.65** | failed |
| [MN-MR-ETF-014](../records/MN-MR-ETF-014.json) | 7% | 4.2% | 3.3% | **0.69** | passed |
| [MN-SEA-ETF-006](../records/MN-SEA-ETF-006.json) | 14% | 14.4% | 11.5% | **0.69** | failed |
| [MN-MAC-ETF-001](../records/MN-MAC-ETF-001.json) | 62% | 37.9% | 33.9% | **0.70** | passed |
| [MN-XSM-CRY-012](../records/MN-XSM-CRY-012.json) | 100% | 55.7% | 48.2% | **0.71** | failed |
| [MN-MR-ETF-011](../records/MN-MR-ETF-011.json) | 19% | 21.7% | 17.9% | **0.71** | failed |
| [MN-XSM-ETF-004](../records/MN-XSM-ETF-004.json) | 100% | 19.9% | 16.1% | **0.72** | failed |
| [MN-FAC-ETF-005](../records/MN-FAC-ETF-005.json) | 100% | 14.6% | 11.7% | **0.73** | failed |
| [MN-XSR-ETF-004](../records/MN-XSR-ETF-004.json) | 100% | 32.1% | 25.5% | **0.74** | failed |
| [MN-XSR-ETF-006](../records/MN-XSR-ETF-006.json) | 100% | 29.4% | 23.1% | **0.75** | failed |
| [MN-XSM-ETF-010](../records/MN-XSM-ETF-010.json) | 100% | 14.0% | 12.3% | **0.76** | failed |
| [MN-MAC-ETF-008](../records/MN-MAC-ETF-008.json) | 15% | 15.7% | 10.8% | **0.77** | passed |
| [MN-MR-ETF-016](../records/MN-MR-ETF-016.json) | 8% | 11.9% | 8.0% | **0.79** | passed |
| [MN-FAC-ETF-004](../records/MN-FAC-ETF-004.json) | 100% | 21.7% | 19.7% | **0.82** | failed |
| [MN-XSM-ETF-014](../records/MN-XSM-ETF-014.json) | 100% | 23.9% | 17.1% | **0.82** | failed |
| [MN-TSM-ETF-002](../records/MN-TSM-ETF-002.json) | 61% | 31.6% | 20.6% | **0.84** | failed |
| [MN-FAC-CRY-005](../records/MN-FAC-CRY-005.json) | 100% | 61.2% | 43.7% | **0.88** | failed |
| [MN-XSM-ETF-006](../records/MN-XSM-ETF-006.json) | 100% | 17.7% | 12.9% | **0.88** | failed |
| [MN-MR-CRY-003](../records/MN-MR-CRY-003.json) | 100% | 78.2% | 65.5% | **0.89** | failed |
| [MN-MR-ETF-012](../records/MN-MR-ETF-012.json) | 17% | 30.3% | 18.6% | **0.89** | failed |
| [MN-FAC-ETF-007](../records/MN-FAC-ETF-007.json) | 100% | 23.9% | 16.2% | **0.90** | failed |
| [MN-FAC-CRY-002](../records/MN-FAC-CRY-002.json) | 100% | 77.1% | 57.6% | **0.93** | failed |
| [MN-TSM-ETF-019](../records/MN-TSM-ETF-019.json) | 52% | 19.8% | 13.0% | **0.93** | failed |
| [MN-SEA-ETF-008](../records/MN-SEA-ETF-008.json) | 100% | 21.5% | 10.6% | **0.94** | failed |
| [MN-XSM-ETF-003](../records/MN-XSM-ETF-003.json) | 100% | 18.1% | 12.3% | **0.94** | failed |
| [MN-XSM-ETF-015](../records/MN-XSM-ETF-015.json) | 100% | 17.7% | 9.6% | **0.94** | failed |
| [MN-XSM-ETF-013](../records/MN-XSM-ETF-013.json) | 100% | 16.5% | 12.9% | **0.94** | failed |
| [MN-TSM-ETF-021](../records/MN-TSM-ETF-021.json) | 71% | 10.5% | 8.8% | **0.94** | passed |
| [MN-XSM-ETF-016](../records/MN-XSM-ETF-016.json) | 100% | 18.7% | 13.0% | **0.95** | failed |
| [MN-TSM-ETF-024](../records/MN-TSM-ETF-024.json) | 72% | 26.9% | 17.9% | **0.96** | passed |
| [MN-XSM-ETF-012](../records/MN-XSM-ETF-012.json) | 100% | 18.6% | 9.6% | **0.97** | failed |
| [MN-MR-ETF-026](../records/MN-MR-ETF-026.json) | 15% | 41.9% | 18.0% | **0.97** | failed |
| [MN-SEA-ETF-007](../records/MN-SEA-ETF-007.json) | 100% | 27.9% | 17.3% | **0.97** | failed |
| [MN-MR-ETF-017](../records/MN-MR-ETF-017.json) | 10% | 40.2% | 12.9% | **0.98** | failed |
| [MN-SEA-ETF-009](../records/MN-SEA-ETF-009.json) | 100% | 23.4% | 12.4% | **0.98** | failed |
| [MN-MR-ETF-015](../records/MN-MR-ETF-015.json) | 7% | 19.6% | 2.8% | **0.99** | failed |
| [MN-XSM-ETF-009](../records/MN-XSM-ETF-009.json) | 100% | 22.1% | 9.7% | **0.99** | failed |
| [MN-MR-CRY-002](../records/MN-MR-CRY-002.json) | 100% | 91.1% | 63.8% | **1.00** | failed |
| [MN-MR-ETF-021](../records/MN-MR-ETF-021.json) | 14% | 44.8% | 16.5% | **1.00** | failed |
| [MN-TSM-ETF-003](../records/MN-TSM-ETF-003.json) | 51% | 38.8% | 18.5% | **1.00** | failed |
| [MN-XSM-ETF-002](../records/MN-XSM-ETF-002.json) | 100% | 23.1% | 9.2% | **1.00** | failed |
| [MN-XSM-ETF-005](../records/MN-XSM-ETF-005.json) | 100% | 22.5% | 10.1% | **1.00** | failed |

Not in the table:

- stored as a return series, no positions to shift: MN-CAR-CRY-001, MN-CAR-CRY-002, MN-CAR-CRY-004, MN-CAR-CRY-005, MN-MR-CRY-010, MN-SA-CRY-001, MN-SA-CRY-002, MN-SA-CRY-003, MN-TSM-CRY-007
- the record has no validation drawdown to compare with: left out: MN-TSM-CRY-001

Data: [`evidence/drawdown_timing.csv`](../evidence/drawdown_timing.csv). The window is the validation window of each record; no holdout
day is used. Recompute: `uv run tools/drawdown_timing.py`. For your own strategy: `monte-neo verify` prints the same test as
`drawdown_p_value` in `timing_significance`.

The question was asked by a reader under the strategy of the day. Not investment advice.
