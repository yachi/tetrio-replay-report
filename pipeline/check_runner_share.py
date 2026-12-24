"""CI gate: research workflows leave hosted runners free for verify.yml.

The repo is public, so GitHub-hosted runners are free but capped at about 20 running jobs per
account. verify.yml needs most of them: a full run is ~53 jobs and ~7 200 runner-seconds, so on
20 runners its wall clock is ~6-8 minutes. On 2026-12-22 one research run (a 90-job matrix of
jobs up to 3 h each) took every runner, and verify waited for runners for up to ~4 h per job:
push run 51007523769 did 1 463 runner-seconds of work in 9.1 h of wall clock.

GitHub has no job priority, so the only lever that adds no resource is to stop a research matrix
from taking the whole pool. The rule, for every workflow file except verify.yml:

  1. the hosted jobs of one workflow that can run at the same time take at most CAP runners.
     Two jobs can run at once unless one `needs` the other (directly or through others), so the
     figure is the heaviest set of mutually independent jobs (a max-weight antichain of the
     `needs` graph), each job weighing min(its matrix size, its `strategy.max-parallel`). A
     matrix decided by an expression, and a reusable-workflow job (`uses:`), weigh unbounded.
  2. every RESEARCH workflow (one no pull_request, schedule or main push triggers) holding more
     than one hosted job uses the one shared top-level concurrency group RESEARCH_GROUP with
     `cancel-in-progress: false`, so two research workflows never run at once: the second waits.

Self-hosted jobs (`runs-on` naming `self-hosted`) are exempt: they do not draw on the hosted pool.
With CAP 8 and one research run at a time, verify keeps about 12 runners: 7 200 / 12 = 600 s,
against ~470 s on the whole pool (reviewed with Neon, 2026-12-22).

GitHub keeps ONE pending run per concurrency group: a third research dispatch while one runs and
one waits cancels the waiting one. The gate cannot prevent that; dispatch one at a time.

What this does NOT do: it cannot see a workflow that exists only on an unmerged branch, because
it reads the tree it runs on, and verify.yml runs on pull requests and main. The same rule is
written in CLAUDE.md, which is what a session writing a branch-only workflow reads.

    python3 -m pipeline.check_runner_share              # check .github/workflows
    python3 -m pipeline.check_runner_share --selftest   # planted workflows, each must be refused
"""
from __future__ import annotations

import argparse
import itertools
import re
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
EXEMPT_FILES = {"verify.yml"}   # the workload this gate protects
POOL = 20                       # GitHub's hosted-runner cap for this account (measured, not configurable)
CAP = 8                         # most hosted jobs one workflow may run at once
RESEARCH_GROUP = "research-hosted"
GATE_EVENTS = {"pull_request", "pull_request_target", "schedule", "merge_group"}
MAX_JOBS = 20                   # the antichain search is exhaustive; refuse a workflow past this
INF = float("inf")


def _on(doc: dict) -> dict:
    # PyYAML (YAML 1.1) reads the bare key `on` as True.
    on = doc.get("on", doc.get(True))
    if isinstance(on, str):
        return {on: None}
    if isinstance(on, list):
        return {k: None for k in on}
    return on if isinstance(on, dict) else {}


def is_research(doc: dict) -> bool:
    on = _on(doc)
    if GATE_EVENTS & set(on):
        return False
    push = on.get("push")
    if "push" in on:
        br = (push or {}).get("branches") if isinstance(push, dict) else None
        if br is None or any(b == "main" or "*" in b for b in br):
            return False
    return True


def _hosted(job: dict) -> bool:
    if "uses" in job:
        return True
    ro = job.get("runs-on")
    names = ro if isinstance(ro, list) else [ro]
    return not any(isinstance(n, str) and n == "self-hosted" for n in names)


def matrix_size(strategy) -> float:
    """Jobs the matrix can expand to (an upper bound); INF when an expression decides it."""
    if not strategy:
        return 1
    if not isinstance(strategy, dict):
        return INF
    if "matrix" not in strategy:
        return 1
    m = strategy["matrix"]
    if not isinstance(m, dict):
        return INF
    n, axes = 1, 0
    for k, v in m.items():
        if k in ("include", "exclude"):
            continue
        if not isinstance(v, list):
            return INF
        n *= len(v)
        axes += 1
    inc = m.get("include") or []
    if not isinstance(inc, list) or not isinstance(m.get("exclude") or [], list):
        return INF
    # excludes are ignored (an exclude that matches nothing removes nothing); an include entry
    # either extends a combination or adds one, so count each as added
    return (n if axes else 0) + len(inc)


def max_parallel(job: dict):
    mp = (job.get("strategy") or {}).get("max-parallel") if isinstance(job.get("strategy"), dict) else None
    return mp if type(mp) is int and mp >= 1 else None


def weight(job: dict) -> float:
    if "uses" in job:
        return INF
    size = matrix_size(job.get("strategy"))
    mp = max_parallel(job)
    return min(size, mp) if mp is not None else size


def _ancestors(jobs: dict) -> dict:
    anc: dict[str, set] = {}

    def go(n: str, seen: tuple) -> set:
        if n in anc:
            return anc[n]
        if n in seen:
            raise ValueError(f"needs cycle at {n}")
        nd = jobs[n].get("needs") or []
        nd = [nd] if isinstance(nd, str) else nd
        out: set = set()
        for x in nd:
            if x in jobs:
                out |= {x} | go(x, seen + (n,))
        anc[n] = out
        return out

    for j in jobs:
        go(j, ())
    return anc


def heaviest_concurrent(jobs: dict) -> tuple[float, list]:
    """Max-weight set of hosted jobs no two of which are ordered by `needs`."""
    hosted = [j for j in jobs if _hosted(jobs[j])]
    if len(hosted) > MAX_JOBS:
        return INF, hosted
    anc = _ancestors(jobs)
    best, arg = 0.0, []
    for r in range(1, len(hosted) + 1):
        for sub in itertools.combinations(hosted, r):
            if any(a in anc[b] or b in anc[a] for a, b in itertools.combinations(sub, 2)):
                continue
            w = sum(weight(jobs[j]) for j in sub)
            if w > best:
                best, arg = w, list(sub)
    return best, arg


# The exact lines this gate's rule adds to a workflow. An artefact that hashes the workflow it
# was computed by (analysis/mountainous2-video-pc.json hashes route-pc.yml) hashes it WITHOUT
# them: they change when jobs run, never what a job computes, so adding them must not make a
# committed result read as stale.
_SCHEDULE_LINES = re.compile(
    rb"^[ ]*max-parallel: \d+   # check_runner_share: leave runners for verify\n"
    rb"|^# One research workflow at a time \(pipeline/check_runner_share\.py\): a second waits\.\n"
    rb"concurrency:\n  group: research-hosted\n  cancel-in-progress: false\n\n", re.M)


def schedule_free(data: bytes) -> bytes:
    """A workflow file's bytes without the scheduling lines this gate's rule adds."""
    return _SCHEDULE_LINES.sub(b"", data)


def _yaml():
    import yaml  # here, not at the top: pages import schedule_free and need no YAML
    return yaml


def check_doc(name: str, doc) -> list[str]:
    if not isinstance(doc, dict) or not isinstance(doc.get("jobs"), dict):
        return [f"{name}: no jobs mapping"]
    jobs = {k: v for k, v in doc["jobs"].items() if isinstance(v, dict)}
    errs: list[str] = []
    w, arg = heaviest_concurrent(jobs)
    if w > CAP:
        errs.append(f"{name}: hosted jobs {sorted(arg)} can run at once on {w} runners, more "
                    f"than {CAP}: set strategy.max-parallel (each matrix) so they sum to <= {CAP}")
    nhosted = sum(1 for j in jobs.values() if _hosted(j))
    spread = any(_hosted(j) and matrix_size(j.get('strategy')) > 1 for j in jobs.values())
    if is_research(doc) and (nhosted > 1 or spread):
        c = doc.get("concurrency")
        if not (isinstance(c, dict) and c.get("group") == RESEARCH_GROUP
                and c.get("cancel-in-progress") is False):
            errs.append(f"{name}: a research workflow needs `concurrency: {{group: {RESEARCH_GROUP}, "
                        f"cancel-in-progress: false}}` at the top level (has {c!r})")
    return errs


def check(root: Path = WORKFLOWS) -> list[str]:
    files = sorted(p for p in [*root.glob("*.yml"), *root.glob("*.yaml")] if p.name not in EXEMPT_FILES)
    if not files:
        return [f"no workflow files under {root}"]
    errs: list[str] = []
    for p in files:
        errs += check_doc(p.name, _yaml().safe_load(p.read_text()))
    return errs


_GOOD = """
name: ok
on: {workflow_dispatch: {}}
concurrency: {group: research-hosted, cancel-in-progress: false}
jobs:
  prep:
    runs-on: ubuntu-24.04
    steps: [{run: "true"}]
  shard:
    needs: prep
    runs-on: ubuntu-24.04
    strategy: {max-parallel: 8, matrix: {s: [0,1,2,3,4,5,6,7,8,9,10,11]}}
    steps: [{run: "true"}]
  merge:
    needs: shard
    runs-on: ubuntu-24.04
    steps: [{run: "true"}]
  mac:
    runs-on: [self-hosted, macbook]
    strategy: {matrix: {s: [0,1,2,3,4,5,6,7,8,9,10,11]}}
    steps: [{run: "true"}]
"""
_GROUP = "concurrency: {group: research-hosted, cancel-in-progress: false}\n"

_BAD = {
    "no max-parallel": _GOOD.replace("max-parallel: 8, ", ""),
    "max-parallel above CAP": _GOOD.replace("max-parallel: 8", "max-parallel: 20"),
    "max-parallel 0": _GOOD.replace("max-parallel: 8", "max-parallel: 0"),
    "max-parallel true": _GOOD.replace("max-parallel: 8", "max-parallel: true"),
    "no concurrency": _GOOD.replace(_GROUP, ""),
    "per-workflow group": _GOOD.replace("group: research-hosted", "group: \"${{ github.workflow }}\""),
    "cancel-in-progress": _GOOD.replace("cancel-in-progress: false", "cancel-in-progress: true"),
    "expression matrix": _GOOD.replace("matrix: {s: [0,1,2,3,4,5,6,7,8,9,10,11]}}\n    steps: [{run: \"true\"}]\n  merge",
                                       "matrix: {s: \"${{ fromJSON(needs.prep.outputs.s) }}\"}}\n    steps: [{run: \"true\"}]\n  merge", 1
                                       ).replace("max-parallel: 8, ", ""),
    "self-hosted job moved to hosted": _GOOD.replace("[self-hosted, macbook]", "ubuntu-24.04"),
    # a fast prep then the capped matrix, beside an independent job: 8 + 1 at once
    "independent job beside the matrix": _GOOD.replace(
        "  mac:\n    runs-on: [self-hosted, macbook]\n    strategy: {matrix: {s: [0,1,2,3,4,5,6,7,8,9,10,11]}}\n",
        "  mac:\n    runs-on: ubuntu-24.04\n    strategy: {max-parallel: 1, matrix: {s: [0,1]}}\n"),
    "reusable workflow job": _GOOD + "  call:\n    uses: octo/reusable/.github/workflows/w.yml@v1\n",
    "include entries past CAP": _GOOD.replace("matrix: {s: [0,1,2,3,4,5,6,7,8,9,10,11]}}\n    steps: [{run: \"true\"}]\n  merge",
                                              "matrix: {include: [{a: 1},{a: 2},{a: 3},{a: 4},{a: 5},{a: 6},{a: 7},{a: 8},{a: 9}]}}\n    steps: [{run: \"true\"}]\n  merge", 1
                                              ).replace("max-parallel: 8, ", ""),
    "branch-push research workflow, no group": _GOOD.replace(_GROUP, "").replace(
        "on: {workflow_dispatch: {}}", "on: {push: {branches: [claude/x]}, workflow_dispatch: {}}"),
}


def selftest() -> int:
    bad = 0

    def run(text: str, name: str = "w.yml") -> list[str]:
        return check_doc(name, _yaml().safe_load(text))

    if e := run(_GOOD):
        print("FAIL control refused:", *e, sep="\n  ")
        bad += 1
    gate = _GOOD.replace(_GROUP, "").replace("on: {workflow_dispatch: {}}", "on: {pull_request: {}}")
    if e := run(gate):
        print("FAIL a gate workflow was asked for the research group:", *e, sep="\n  ")
        bad += 1
    main_push = _GOOD.replace(_GROUP, "").replace("on: {workflow_dispatch: {}}", "on: {push: {branches: [main]}}")
    if run(main_push):
        print("FAIL a main-push workflow was asked for the research group")
        bad += 1
    for name, text in _BAD.items():
        if text == _GOOD:
            print(f"FAIL planted text equals the control: {name}")
            bad += 1
            continue
        e = run(text)
        print(("killed  " if e else "SURVIVED") + f" {name}" + (f": {e[0]}" if e else ""))
        bad += not e
    wf = (WORKFLOWS / "route-pc.yml").read_bytes() if (WORKFLOWS / "route-pc.yml").exists() else b""
    base = b"name: x\njobs:\n  a:\n    strategy:\n      matrix: {s: [1]}\n    env: {ROWS: 1}\n"
    added = base.replace(b"jobs:\n", b"# One research workflow at a time (pipeline/check_runner_share.py): a second waits.\n"
                         b"concurrency:\n  group: research-hosted\n  cancel-in-progress: false\n\njobs:\n").replace(
        b"    strategy:\n", b"    strategy:\n      max-parallel: 8   # check_runner_share: leave runners for verify\n")
    if schedule_free(added) != base:
        print("FAIL schedule_free does not remove exactly the lines the rule adds")
        bad += 1
    if schedule_free(added.replace(b"ROWS: 1", b"ROWS: 2")) == base:
        print("FAIL schedule_free hides a change to what a job computes")
        bad += 1
    if wf and b"check_runner_share" in schedule_free(wf):
        print("FAIL route-pc.yml keeps a runner-share line after schedule_free")
        bad += 1
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        if not check(d):
            print("FAIL an empty directory passed")
            bad += 1
        (d / "verify.yml").write_text(_BAD["no max-parallel"])
        (d / "w.yaml").write_text(_BAD["no max-parallel"])
        e = check(d)
        if not e or any(x.startswith("verify.yml") for x in e) or not all(x.startswith("w.yaml") for x in e):
            print("FAIL verify.yml must be exempt and *.yaml read:", e)
            bad += 1
    print(f"selftest: {'ok' if not bad else f'{bad} failure(s)'}")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    errs = check()
    for e in errs:
        print(e)
    n = len([p for p in [*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")] if p.name not in EXEMPT_FILES])
    print(f"check_runner_share: {n} workflows, CAP {CAP} of a ~{POOL}-runner pool: "
          f"{'ok' if not errs else f'{len(errs)} problem(s)'}")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
