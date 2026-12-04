# /// script
# requires-python = ">=3.11"
# dependencies = ["monte-neo==0.57.1", "pandas==3.1.1", "numpy==2.5.5", "pyarrow==26.0.1"]
# ///
"""Reproduce every entry of reproduce/manifest.json (or one shard of them) and write a report.

    uv run tools/reproduce_all.py                      # everything, resumable
    uv run tools/reproduce_all.py --shard 3/8          # entries 3, 11, 19 ... (CI matrix)
    uv run tools/reproduce_all.py --only MN-MR-ETF-004,MN-TSM-CRY-005
    uv run tools/reproduce_all.py --status             # progress of the last run

Each entry runs in its own process (tools/reproduce.py --json), so one failure never stops the rest. Results go to
<cache>/reproduce_all/results.jsonl (one line per id, appended atomically); an id already there is skipped, so the same
command resumes after a crash, a power cut or Ctrl-C. Progress bar with ETA on stdout, log in <cache>/reproduce_all/log.txt,
summary in <cache>/reproduce_all/summary.md (and in the GitHub job summary when run in Actions).
Exit code: 0 all reproduced, 1 some differ or failed. Not investment advice.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def out_dir() -> Path:
    d = Path(os.environ.get("REGISTRY_CACHE") or Path.home() / ".cache" / "trading-strategy-registry") / "reproduce_all"
    d.mkdir(parents=True, exist_ok=True)
    return d


def done_ids(res: Path) -> dict[str, dict]:
    out = {}
    if res.exists():
        for line in res.read_text().splitlines():
            try:
                r = json.loads(line)
                out[r["id"]] = r
            except (json.JSONDecodeError, KeyError):
                continue  # a torn last line after a power cut
    return out


def log(msg: str) -> None:
    with (out_dir() / "log.txt").open("a") as f:
        f.write(f"{datetime.now(UTC).isoformat(timespec='seconds')} {msg}\n")


def one(cid: str, timeout: int) -> dict:
    t = time.time()
    try:
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "reproduce.py"), cid, "--json"], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"id": cid, "status": "timeout", "seconds": round(time.time() - t)}
    try:
        res = json.loads(r.stdout[r.stdout.index("{"):])
        status = ("reproduced_data_revised" if res.get("data_revision") else "reproduced") if res["reproduced"] else "different"
        return {"id": cid, "status": status, "comparison": res["comparison"], "note": res.get("data_revision"), "seconds": res["seconds"]}
    except (ValueError, KeyError):
        return {"id": cid, "status": "error", "exit": r.returncode, "error": (r.stderr or r.stdout)[-600:], "seconds": round(time.time() - t)}


def summary(results: dict[str, dict], total: int) -> str:
    st: dict[str, int] = {}
    for r in results.values():
        st[r["status"]] = st.get(r["status"], 0) + 1
    lines = [f"# Reproduction report ({datetime.now(UTC).date()})", "", f"{len(results)} of {total} entries run: "
             + ", ".join(f"{k} {v}" for k, v in sorted(st.items())), ""]
    bad = [r for r in results.values() if r["status"] not in ("reproduced", "reproduced_data_revised")]
    rev = [r for r in results.values() if r["status"] == "reproduced_data_revised"]
    if rev:
        lines += ["Provider data revisions (verdict and ARL reproduced; see the note):", ""] + [f"- {r['id']}: {r.get('note')}" for r in rev] + [""]
    if bad:
        lines += ["| Id | Status | Detail |", "|---|---|---|"]
        for r in sorted(bad, key=lambda x: x["id"]):
            det = "; ".join(f"{c['field']}: record {c['record']}, got {c['reproduced']}" for c in r.get("comparison", []) if not c["ok"]) or r.get("error", "")[-200:].replace("\n", " ")
            lines.append(f"| {r['id']} | {r['status']} | {det} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", default="1/1", help="k/n: run every n-th entry starting at k (1-based)")
    ap.add_argument("--only", help="comma-separated ids")
    ap.add_argument("--timeout", type=int, default=7200, help="seconds per entry (default 7200: first wide-universe download)")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--retry-failed", action="store_true", help="run again the ids that did not reproduce")
    a = ap.parse_args()
    ids = sorted(json.loads((ROOT / "reproduce" / "manifest.json").read_text())["entries"])
    if a.only:
        ids = [i for i in a.only.split(",") if i]
    k, n = (int(x) for x in a.shard.split("/"))
    ids = ids[k - 1::n]
    res_p = out_dir() / "results.jsonl"
    done = done_ids(res_p)
    if a.retry_failed:
        done = {i: r for i, r in done.items() if r["status"] == "reproduced"}
    if a.status:
        print(summary({i: r for i, r in done.items() if i in ids}, len(ids)))
        return 0
    todo = [i for i in ids if i not in done]
    log(f"start shard {a.shard}: {len(ids)} ids, {len(todo)} to run")
    t0 = time.time()
    for j, cid in enumerate(todo, 1):
        r = one(cid, a.timeout)
        with res_p.open("a") as f:
            f.write(json.dumps(r) + "\n")
            f.flush()
            os.fsync(f.fileno())
        done[cid] = r
        el = time.time() - t0
        eta = el / j * (len(todo) - j)
        pct = 100 * j // len(todo)
        bar = "#" * (pct * 30 // 100)
        print(f"[{bar:<30}] {pct:3d}% {j}/{len(todo)} ETA {eta / 60:5.1f} min | {cid}: {r['status']} ({r['seconds']} s)", flush=True)
        log(f"{cid}: {r['status']} {r.get('seconds')} s")
    rep = summary({i: r for i, r in done.items() if i in ids}, len(ids))
    (out_dir() / "summary.md").write_text(rep)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(rep)
    print(rep)
    return 0 if all(done[i]["status"] in ("reproduced", "reproduced_data_revised") for i in ids if i in done) else 1


if __name__ == "__main__":
    raise SystemExit(main())
