"""Split the bun test files over the typescript job's shards by measured time (LPT).

bun's own `--shard=k/n` deals the sorted file list round-robin, so one shard can draw several of
the slowest files while another draws none. This module deals them by weight instead: files in
descending order of their measured seconds (ties by path), each to the shard with the least load
so far (ties to the lowest index) -- Graham's LPT rule. The weights live in `.github/ts-timings.json`
(file -> seconds, summed from a CI run's per-test times); a tracked test file the weights do not
name gets their median, and a weight naming no tracked file is ignored. So stale weights can only
unbalance the shards, never drop or repeat a file: the file list is always every test file git
tracks, and `--check` proves the shards partition it.

    python3 -m pipeline.test_shard --weights .github/ts-timings.json --shards 4 --shard 2   # its files
    python3 -m pipeline.test_shard --weights .github/ts-timings.json --shards 4 --check
    python3 -m pipeline.test_shard --selftest
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

# bun's own discovery pattern, .mts and .cts included.
TEST_RE = re.compile(r"(\.|_)(test|spec)\.(ts|tsx|mts|cts|js|mjs|cjs|jsx)$")


def tracked_tests() -> list[str]:
    # -z: a path git would C-quote (non-ASCII, a quote) comes through as it is.
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, text=True, check=True).stdout
    return sorted(f for f in out.split("\0") if TEST_RE.search(f))


def median(xs: list[float]) -> float:
    s = sorted(xs)
    if not s:
        return 1.0
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2


def lpt(files: list[str], weights: dict[str, float], n: int) -> list[list[str]]:
    known = [weights[f] for f in files if f in weights]
    default = median(known)
    w = {f: float(weights.get(f, default)) for f in files}
    order = sorted(files, key=lambda f: (-w[f], f))
    shards: list[list[str]] = [[] for _ in range(n)]
    load = [0.0] * n
    for f in order:
        i = min(range(n), key=lambda j: (load[j], j))
        shards[i].append(f)
        load[i] += w[f]
    return [sorted(s) for s in shards]


def check(files: list[str], shards: list[list[str]]) -> list[str]:
    errs = []
    seen: dict[str, int] = {}
    for i, s in enumerate(shards):
        if not s:
            errs.append(f"shard {i + 1} has no files")
        for f in s:
            if f in seen:
                errs.append(f"{f} is in shards {seen[f] + 1} and {i + 1}")
            seen[f] = i
    for f in files:
        if f not in seen:
            errs.append(f"{f} is in no shard")
    for f in seen:
        if f not in files:
            errs.append(f"{f} is not a tracked test file")
    return errs


def selftest() -> int:
    files = [f"t/{c}.test.ts" for c in "abcdefg"]
    weights = {"t/a.test.ts": 10, "t/b.test.ts": 9, "t/c.test.ts": 4, "t/d.test.ts": 3,
               "t/e.test.ts": 3, "t/gone.test.ts": 99}
    got = lpt(files, weights, 3)
    fails = []
    # f and g are unknown and get the median of the known tracked weights (a,b,c,d,e -> 4).
    # Dealt a10 b9 c4 f4 g4 d3 e3 (ties by path): g joins c and f, d joins b, e joins a.
    want = [["t/a.test.ts", "t/e.test.ts"], ["t/b.test.ts", "t/d.test.ts"],
            ["t/c.test.ts", "t/f.test.ts", "t/g.test.ts"]]
    if got != want:
        fails.append(f"lpt: {got} != {want}")
    if check(files, got):
        fails.append(f"check refused a partition: {check(files, got)}")
    if lpt(files, weights, 3) != got or lpt(list(reversed(files)), weights, 3) != got:
        fails.append("lpt depends on input order")
    mutants = {
        "dropped": [got[0][1:], got[1], got[2]],
        "repeated": [got[0], got[1] + [got[0][0]], got[2]],
        "foreign": [got[0] + ["t/gone.test.ts"], got[1], got[2]],
        "empty": [got[0] + got[1], [], got[2]],
    }
    for name, m in mutants.items():
        if not check(files, m):
            fails.append(f"mutant {name} not refused")
    for f in fails:
        print("FAIL", f)
    print(f"test_shard selftest: {len(mutants)} mutants, {len(fails)} failures")
    return 1 if fails else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--weights")
    ap.add_argument("--shards", type=int)
    ap.add_argument("--shard", type=int)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.weights or not a.shards or a.shards < 1 or (a.shard is None) == (not a.check):
        ap.error("give --weights, --shards and exactly one of --shard k / --check")
    with open(a.weights, encoding="utf-8") as fh:
        weights = json.load(fh)
    files = tracked_tests()
    shards = lpt(files, weights, a.shards)
    if a.check:
        errs = check(files, shards)
        for e in errs:
            print("FAIL", e)
        unknown = [f for f in files if f not in weights]
        stale = [f for f in weights if f not in files]
        loads = [sum(weights.get(f, median([weights[g] for g in files if g in weights])) for f in s)
                 for s in shards]
        print(f"{len(files)} tracked test files over {a.shards} shards "
              f"({', '.join(str(len(s)) for s in shards)} files; "
              f"{', '.join(f'{x:.0f}' for x in loads)} s by weight); "
              f"{len(unknown)} without a weight, {len(stale)} stale weights")
        return 1 if errs else 0
    if not 1 <= a.shard <= a.shards:
        ap.error("--shard must be in 1..--shards")
    mine = shards[a.shard - 1]
    if not mine:
        # bun given no path runs EVERY test file, so an empty list must stop the job here.
        print(f"shard {a.shard}/{a.shards} has no test files", file=sys.stderr)
        return 1
    for f in mine:
        print("./" + f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
