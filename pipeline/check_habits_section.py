"""Gate: the 盤面習慣 section stays a faithful, quarantined render of sim/habit-facts.json.

    python3 -m pipeline.check_habits_section sessions/2026-12-13/report
    python3 -m pipeline.check_habits_section sessions/2026-12-13/report --selftest

`build_report --check` re-renders the region, so a HAND edit to the report is caught there. What it
cannot catch is a CODE edit to `habits_section.py` that drops a control sentence, or an artefact that
`pipeline.habits` would no longer write: that is this gate's job (`python3 -m pipeline.habits <session>
--check` is run beside it in CI).

Checked:
  1. no artefact -> no region; an artefact -> exactly the region rendering it produces;
  2. the region carries every sentence in `habits_section.REQUIRED`;
  3. no claim badge or `data-claim` inside the region;
  4. the artefact says `report_eligible: false`;
  5. the anchor is whole: agree + exceptions == player_rounds, and no exception;
  6. every player's counts add up: the T and I splits sum to their pieces, the hole, height and combo
     counts nest, and the pieces that stopped a combo sum to the broken combos.

`--selftest` plants one corruption per check and fails unless every one is rejected.
"""
import json
import os
import sys

from pipeline import habits_section, region

NAME = habits_section.NAME


def _region(doc):
    start, end = region.markers(NAME, "pipeline/build_report.py")
    if start not in doc:
        return None
    i = doc.index(start) + len(start)
    return doc[i:doc.index(end, i)]


def _counts(p):
    out = []
    u = p["user"]
    T, I = p["waste"]["T"], p["waste"]["I"]
    if T["full_tspin"] + T["mini"] + T["plain_clear"] + T["no_clear"] + T["spin_no_clear"] != T["pieces"]:
        out.append(f"{u}: the T split does not sum to the T pieces")
    if I["quad"] + I["well_not_quad"] + I["no_well"] != I["pieces"]:
        out.append(f"{u}: the I split does not sum to the I pieces")
    H = p["holes"]
    if not (H["locks"] >= H["locks_scored"] >= H["locks_lasting"] and H["lasting_cells"] >= H["locks_lasting"]):
        out.append(f"{u}: the hole counts do not nest")
    h = p["height"]
    r = p["rounds"]
    if not (r >= h["rounds_own_high"] >= h["rounds_own_high_lost"]
            and r >= h["rounds_danger"] >= h["rounds_danger_recovered"] >= h["rounds_danger_recovered_won"]
            and h["rounds_danger"] == h["rounds_danger_recovered"] + h["rounds_danger_won"] + h["rounds_danger_lost"]):
        out.append(f"{u}: the height counts do not nest")
    C = p["combos"]
    if C["runs"] != C["broken"] + C["clean"] + C["round_end"]:
        out.append(f"{u}: the combo runs do not add up")
    if sum(C["breakers"].values()) != C["broken"]:
        out.append(f"{u}: the combo breakers do not sum to the broken combos")
    return out


def problems(data, doc, players):
    out = []
    body = _region(doc)
    if data is None:
        if body is not None:
            out.append(f"report has a {NAME} region but the session has no artefact")
        return out
    if body is None:
        return [f"the session has sim/habit-facts.json but the report has no {NAME} region"]
    if data.get("report_eligible") is not False:
        out.append("the artefact declares itself report-eligible")
    a = data["anchor"]
    if a["agree"] + len(a["exceptions"]) != a["player_rounds"] or a["exceptions"]:
        out.append("the anchor is not whole")
    for p in data["players"]:
        out += _counts(p)
    for m in habits_section.REQUIRED:
        if m not in body:
            out.append(f"control sentence missing: {m}")
    if "data-claim" in body or "claim-badge" in body or "✓</" in body:
        out.append("a claim badge appears on simulator output")
    expected = habits_section.section(data, players)
    if body.strip() != (expected or "").strip():
        out.append("the region is not what rendering sim/habit-facts.json produces")
    return out


def _load(report_dir):
    with open(os.path.join(report_dir, "report.html"), encoding="utf-8") as fh:
        doc = fh.read()
    with open(os.path.join(report_dir, "facts.json"), encoding="utf-8") as fh:
        facts = json.load(fh)
    return habits_section.load(report_dir), doc, facts["players"]


def _selftest(report_dir):
    data, doc, players = _load(report_dir)
    body = _region(doc)
    if data is None or body is None:
        print(f"FAIL selftest needs a session with habit data; {report_dir} has none", file=sys.stderr)
        return 1
    head, tail = doc.split(body, 1)
    cp = lambda: json.loads(json.dumps(data))
    cases = [("the committed report as it stands", data, doc, False)]
    for m in habits_section.REQUIRED:
        cases.append((f"a control sentence is deleted ({m})", data, head + body.replace(m, "", 1) + tail, True))
    title = habits_section.TITLE
    cases.append(("a claim badge appears", data,
                  head + body.replace(title, title + '<span class="claim-badge">✓</span>', 1) + tail, True))
    elig = cp(); elig["report_eligible"] = True
    cases.append(("the artefact declares itself report-eligible", elig, doc, True))
    moved = cp(); moved["players"][0]["waste"]["I"]["quad"] += 1; moved["players"][0]["waste"]["I"]["no_well"] -= 1
    cases.append(("data moved but the report was not rebuilt", moved, doc, True))
    broken = cp(); broken["anchor"]["agree"] -= 1
    cases.append(("an anchor that no longer adds up", broken, doc, True))
    for label, path, delta in (("the T split", ("waste", "T", "mini"), 1),
                               ("the I split", ("waste", "I", "well_not_quad"), 1),
                               ("the hole counts", ("holes", "locks_lasting"), 10 ** 6),
                               ("the height counts", ("height", "rounds_danger_lost"), 1),
                               ("the combo runs", ("combos", "clean"), 1)):
        bad = cp(); node = bad["players"][0]
        for k in path[:-1]:
            node = node[k]
        node[path[-1]] += delta
        cases.append((f"{label} no longer add up", bad, doc, True))
    brk = cp(); brk["players"][0]["combos"]["breakers"]["X"] = 1
    cases.append(("a breaker tally off by one", brk, doc, True))
    start, end = region.markers(NAME, "pipeline/build_report.py")
    cases.append(("an artefact with no region", data, doc.replace(body, "").replace(start, "").replace(end, ""), True))

    ok = True
    for name, d, dc, must_fail in cases:
        failed = bool(problems(d, dc, players))
        good = failed == must_fail
        ok &= good
        print(f"  {'ok ' if good else 'BAD'} {name}: {'rejected' if failed else 'accepted'}")
    print(f"{'ok ' if ok else 'FAIL'} selftest {sum(1 for c in cases if c[3])} corruptions")
    return 0 if ok else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv:
        print("usage: check_habits_section <report dir> [--selftest]", file=sys.stderr)
        return 2
    if "--selftest" in argv:
        return _selftest(argv[0])
    data, doc, players = _load(argv[0])
    bad = problems(data, doc, players)
    for b in bad:
        print(f"FAIL {argv[0]}: {b}", file=sys.stderr)
    if bad:
        return 1
    print(f"ok  {argv[0]}: " + ("no habit data and no section" if data is None else
          f"{NAME} matches sim/habit-facts.json and stays outside the claims chain"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
