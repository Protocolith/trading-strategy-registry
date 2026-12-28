"""How many independent results stand behind the records that pass the validation gate?

    python3 tools/independence.py          # print the table and write docs/independence.md
    python3 tools/independence.py --check  # exit 1 when docs/independence.md is out of date (CI)

Input: evidence/monthly_returns_validation.csv, the monthly net returns of the backtests up to the end of validation (nothing
from a holdout). No dependencies.

The effective number is N^2 / sum of squared correlations over all pairs (the participation ratio of the correlation
matrix): N strategies that never move together count as N, N copies of one strategy count as 1. A short sample makes
unrelated series look correlated, so the squared correlation expected by chance, 1 / (months - 1), is removed first.
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "evidence" / "monthly_returns_validation.csv"
DOC = ROOT / "docs" / "independence.md"
FAMILIES = {
    "CAR": "carry and funding", "FAC": "factors", "MAC": "macro and cross-asset", "MR": "mean reversion", "SEA": "calendar",
    "TSM": "time-series momentum", "VOL": "volatility", "XSM": "cross-sectional momentum",
}
WINDOWS = (  # name, id filter, first month, last month
    ("ETF, validation", "-ETF-", "2015-01", "2020-12"),
    ("Crypto, validation", "-CRY-", "2021-01", "2024-12"),
    ("ETF and crypto, common months", "-", "2018-01", "2020-12"),
)


def load() -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    with DATA.open(newline="") as f:
        for row in csv.DictReader(f):
            out.setdefault(row["catalog_id"], {})[row["month"]] = float(row["net_return"])
    return out


def months(first: str, last: str) -> list[str]:
    a, b = (int(x[:4]) * 12 + int(x[5:]) - 1 for x in (first, last))
    return [f"{t // 12}-{t % 12 + 1:02d}" for t in range(a, b + 1)]


def unit(x: list[float]) -> list[float] | None:
    """Demeaned and scaled to length 1; None for a strategy that never traded in the window."""
    mean = sum(x) / len(x)
    d = [v - mean for v in x]
    size = math.sqrt(sum(v * v for v in d))
    return [v / size for v in d] if size > 1e-12 else None


def clusters(c: list[list[float]], cut: float) -> int:
    """Average-linkage groups: two groups merge while their mean correlation is at least ``cut``."""
    groups = [[i] for i in range(len(c))]
    while len(groups) > 1:
        best = max(
            (sum(c[i][j] for i in a for j in b) / (len(a) * len(b)), p, q)
            for p, a in enumerate(groups) for q, b in enumerate(groups) if p < q
        )
        if best[0] < cut:
            break
        groups[best[1]] += groups.pop(best[2])
    return len(groups)


def measure(data: dict[str, dict[str, float]], key: str, first: str, last: str) -> dict[str, float]:
    span = months(first, last)
    rows = [u for k, s in sorted(data.items()) if key in k and all(m in s for m in span) and (u := unit([s[m] for m in span]))]
    n, t = len(rows), len(span)
    c = [[sum(x * y for x, y in zip(a, b, strict=True)) for b in rows] for a in rows]
    pairs = [c[i][j] for i in range(n) for j in range(i)]
    chance = 1.0 / (t - 1)
    excess = max(0.0, 2.0 * sum((r * r - chance) / (1.0 - chance) for r in pairs))
    return {
        "n": n, "months": t, "mean": sum(pairs) / len(pairs), "raw": n * n / (n + 2.0 * sum(r * r for r in pairs)),
        "effective": n * n / (n + excess), "clusters": clusters(c, 0.5), "twins": sum(r > 0.9 for r in pairs),
    }


def families(data: dict[str, dict[str, float]], key: str, first: str, last: str) -> list[tuple[str, int, float | None, float, float]]:
    """Per signal family: strategies, mean correlation inside, mean correlation with the other families, effective number."""
    span = months(first, last)
    rows = {k: u for k, s in sorted(data.items()) if key in k and all(m in s for m in span) and (u := unit([s[m] for m in span]))}
    chance = 1.0 / (len(span) - 1)
    out = []
    for fam in sorted({k.split("-")[1] for k in rows}):
        own = [k for k in rows if k.split("-")[1] == fam]
        inside = [sum(x * y for x, y in zip(rows[a], rows[b], strict=True)) for i, a in enumerate(own) for b in own[:i]]
        across = [sum(x * y for x, y in zip(rows[a], rows[b], strict=True)) for a in own for b in rows if b not in own]
        excess = max(0.0, 2.0 * sum((r * r - chance) / (1.0 - chance) for r in inside))
        out.append((fam, len(own), sum(inside) / len(inside) if inside else None, sum(across) / len(across), len(own) ** 2 / (len(own) + excess)))
    return sorted(out, key=lambda t: (-t[1], t[0]))


def page() -> str:
    data = load()
    lines = [
        "# How many independent results?", "",
        "79 records pass the validation gate. That is a count of passes, not of independent results: strategies of one family on",
        "related markets win and lose in the same months. This page measures how much they overlap.", "",
        "| Window | Strategies | Months | Mean correlation | Effective number | Before noise correction | Groups at correlation 0.5 | Pairs above 0.9 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, key, first, last in WINDOWS:
        m = measure(data, key, first, last)
        lines.append(
            f"| {name} ({first} to {last}) | {m['n']} | {m['months']} | {m['mean']:+.2f} | **{m['effective']:.1f}** | {m['raw']:.1f} | {m['clusters']} | {m['twins']} |"
        )
    lines += [
        "", "## By signal family", "",
        "Do the passes share a signal? The family is the second part of the id (`MN-TSM-ETF-023` is time-series momentum).", "",
        "| Class | Family | Strategies | Mean correlation inside | With other families | Effective number |", "|---|---|---|---|---|---|",
    ]
    for name, key, first, last in WINDOWS[:2]:
        for fam, n, inside, across, eff in families(data, key, first, last):
            lines.append(f"| {name.split(',')[0]} | {FAMILIES[fam]} ({fam}) | {n} | {'' if inside is None else f'{inside:+.2f}'} | {across:+.2f} | {eff:.1f} |")
    lines += [
        "", "Most families overlap more inside than with the rest. ETF momentum does not, and the two ETF calendar rules are a single pair.",
        "So a family label is a poor cluster: the groups in the first table come from the returns.",
        "Correlation of returns also misses strategies that hold the same position for different reasons; positions are not compared yet.",
        "", "## How to read it", "",
        "- The effective number is `N^2 / sum of squared correlations`. Strategies that never move together count one each; copies",
        "  of one strategy count as one.",
        "- 36 to 72 months is a short sample. Read 10.7 as \"about ten\", not as a decimal.",
        "- The two asset classes were validated on different years. Together the passes answer between the common-months number",
        "  and the sum of the two classes, not 79.",
        "- Correlation is measured in the past. In a crisis strategies move together more than this table shows.",
        "- It says nothing about whether a strategy has an edge. It says how many separate questions the catalog has answered.", "",
        f"Data: [`evidence/{DATA.name}`](../evidence/{DATA.name}), monthly net returns of {len(data)} of the 79 records up to the end of validation",
        "(MN-ALC-MLT-001 is a book of three sleeves without a stored monthly series). No holdout month is used.",
        "Recompute: `python3 tools/independence.py`.", "",
        "The question was asked by a reader under the announcement of the catalog.", "",
    ]
    return "\n".join(lines)


def main() -> int:
    text = page()
    if "--check" in sys.argv[1:]:
        if not DOC.is_file() or DOC.read_text(encoding="utf-8") != text:
            print("docs/independence.md is out of date: run python3 tools/independence.py")
            return 1
        print("ok: docs/independence.md is current")
        return 0
    DOC.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
