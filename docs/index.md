# Documentation

- [Catalog](catalog.md): every record, by category, with its verdict, ARL, Sharpe and the command that reproduces it.
- [How many independent results?](independence.md): the 79 passes overlap; how much, and how to recompute it.
- [Is the shallow drawdown a merit of the signal?](drawdown-timing.md): every strategy against 200 time-shifted copies of itself, one number each.
- [Try a registry strategy yourself](try.md): reproduce, import, re-verify and deploy with Monte-Neo.
- [Contributing a strategy](../CONTRIBUTING.md): the issue form (a bot evaluates it and opens the pull request), or a pull request by hand; special thanks.
- Reproduction pipeline: [`reproduce/lab/`](../reproduce/lab) (lab code), [`reproduce/manifest.json`](../reproduce/manifest.json)
  (id, lab idea, n_trials, expected numbers), [`tools/reproduce.py`](../tools/reproduce.py), [`tools/reproduce_all.py`](../tools/reproduce_all.py).
- ARL levels and depth: see the [Monte-Neo ARL guide](https://github.com/NeoZorK/Monte-Neo).
- Record schema: [`schema/strategy-evaluation-1.draft.json`](../schema/strategy-evaluation-1.draft.json).
