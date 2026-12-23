"""Gate: the per-session topout series handbook/corpus.md prints, re-derived from facts.json.

    python3 -m pipeline.check_topout_series            # re-derive and compare
    python3 -m pipeline.check_topout_series --render   # the fragments, ready to paste
    python3 -m pipeline.check_topout_series --selftest # controls + planted corruptions

The series (yachi:pinglamb topouts per session, and topouts as a % of the session's rounds) was
typed by hand for twenty-three sessions and then stopped being updated: nine nights landed
without it (item 3 of the 2026-12-22 100x plan, yachi: 「Go」). It is now three MARKED FRAGMENTS (the session count, the tallies, the rates)
(`pipeline/docs_gate.py`) rendered over every session on disk, in date order.

A topout is a player-round whose `gameoverreason` is `topout` (facts.json, twice-extracted).
The rate is both players' topouts over the session's rounds, x100, rounded half up to one
decimal: a series value, with no claim riding on it (CLAUDE.md's rounding rule).

THE CONTROL THAT THIS IS THE ORIGINAL MEASUREMENT: `PUBLISHED_23` is the series as it was typed
by hand over the first twenty-three sessions. `--selftest` requires the renderer to reproduce
every value of it from facts.json — the hand count and this one agreeing, not one copied twice.
"""
import argparse
import glob
import json
import os
import re
import sys
from decimal import ROUND_HALF_UP, Decimal

from .docs_gate import fragment_mutants, fragment_problems, load_docs, render_fragments, reword

DOCS = ("handbook/corpus.md",)
REWORD = reword("pipeline/check_topout_series.py")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYERS = ("yachi", "pinglamb")

#: the series as typed by hand through 2026-11-17 (23 sessions), kept as the control
PUBLISHED_23 = (
    "8:3 · 4:4 · 5:4 · 6:2 · 0:4 · 11:2 · 4:3 · 9:4 · 3:4 · 5:6 · 7:5 · 4:2 · 11:12 · 15:9 · "
    "14:13 · 7:5 · 4:4 · 0:2 · 5:1 · 5:6 · 10:16 · 5:3 · 2:1",
    "13.9 · 16.0 · 14.1 · 15.1 · 8.0 · 15.5 · 10.0 · 17.8 · 15.2 · 16.9 · 23.5 · 12.2 · 18.1 · "
    "16.0 · 18.5 · 11.8 · 14.5 · 6.7 · 9.5 · 16.2 · 20.0 · 11.9 · 12.5",
)


def derive(root=REPO):
    """[(date, {player: topouts}, rounds)] for every session report on disk, by date."""
    out = []
    for f in sorted(glob.glob(os.path.join(root, "sessions", "*", "report", "facts.json"))):
        date = f.split(os.sep)[-3]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            raise SystemExit(f"{f}: {date!r} is not a session date; the series counts sessions only")
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        tops, n = dict.fromkeys(PLAYERS, 0), 0
        for m in d["matches"]:
            for r in m["rounds"]:
                n += 1
                if set(r["players"]) != set(PLAYERS):
                    raise SystemExit(f"{f}: a round's players are {sorted(r['players'])}, not {list(PLAYERS)}")
                for u, p in r["players"].items():
                    tops[u] += p["gameoverreason"] == "topout"
        if not n:
            raise SystemExit(f"{f}: no rounds")
        out.append((date, tops, n))
    if not out:
        raise SystemExit("no sessions/*/report/facts.json")
    return out


def _rate(tops, n):
    # exact: 100*k/n has a terminating or repeating expansion; Decimal division to 28 digits
    # cannot land on a .x5 boundary it did not reach exactly, because n <= 10**4
    v = Decimal(100 * sum(tops.values())) / Decimal(n)
    return str(v.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def tallies(data, k=None):
    return " · ".join(f"{t['yachi']}:{t['pinglamb']}" for _, t, _ in data[:k])


def rates(data, k=None):
    return " · ".join(_rate(t, n) for _, t, n in data[:k])


FRAGMENTS = {
    "topout:sessions": (lambda d: str(len(d)), DOCS),
    "topout:tallies": (tallies, DOCS),
    "topout:rates": (rates, DOCS),
}


def problems(data, docs):
    out = []
    for name in DOCS:
        text = docs.get(name)
        if text is None:
            out.append(f"{name}: not found. {REWORD}")
            continue
        out += fragment_problems(name, text, FRAGMENTS, data, REWORD, "topout:")
    return out


def selftest():
    ok = True
    data = derive()
    for label, got, want in (("tallies", tallies(data, 23), PUBLISHED_23[0]),
                             ("rates", rates(data, 23), PUBLISHED_23[1])):
        good = got == want
        ok &= good
        print(f"  {'ok ' if good else 'BAD'} control: the first 23 {label} reproduce the hand-typed series"
              + ("" if good else f"\n      got  {got}\n      want {want}"))
    # the rounding is half up, not half even: 2 of 16 is 12.5 exactly, 1 of 16 is 6.25 -> 6.3
    for t, n, want in (({"yachi": 1, "pinglamb": 0}, 16, "6.3"), ({"yachi": 1, "pinglamb": 1}, 16, "12.5"),
                       ({"yachi": 0, "pinglamb": 0}, 5, "0.0")):
        good = _rate(t, n) == want
        ok &= good
        print(f"  {'ok ' if good else 'BAD'} control: {sum(t.values())} of {n} prints {_rate(t, n)} (want {want})")
    live = problems(data, load_docs(REPO, DOCS))
    ok &= not live
    print(f"  {'ok ' if not live else 'BAD'} control: the committed document agrees: "
          f"{'yes' if not live else live[0]}")

    def doc_of(name):
        return "prelude\n\n" + render_fragments(FRAGMENTS, data, name) + "\npostlude\n"

    caught = planted = 0
    for label, name, text, must_fail in fragment_mutants(FRAGMENTS, data, DOCS, doc_of, "topout:"):
        planted += 1
        failed = bool(problems(data, {name: text}))
        good = failed == must_fail
        ok &= good
        caught += failed
        if not good:
            print(f"  BAD {label}: {'rejected' if failed else 'accepted'}")
    print(f"  {'ok ' if ok else 'BAD'} {planted} planted corruptions, {caught} caught")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="gate the topout series handbook/corpus.md prints")
    ap.add_argument("--render", action="store_true", help="print the fragments to paste")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    data = derive()
    if a.render:
        for name in DOCS:
            print(f"=== {name} ===")
            print(render_fragments(FRAGMENTS, data, name), end="")
        return 0
    bad = problems(data, load_docs(REPO, DOCS))
    for b in bad:
        print(f"FAIL {b}", file=sys.stderr)
    if bad:
        return 1
    print(f"  ok  topout series over {len(data)} sessions agrees")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
