#!/usr/bin/env python3
"""ネッシー砲's corpus route artefact: which rounds opened with it, and how far they went.

    python3 pipeline/sim/emit-nessie-facts.py --out analysis/nessie-facts.json
    python3 pipeline/sim/emit-nessie-facts.py --check        # the committed artefact is current

The opener is the no-180 T-placed board pair t556 (S held) / t571 (Z held, its mirror) of
`analysis/tst-openers-tp-no180.json`, named in `pipeline/openers/bag1-local-names.json`. It is
CONSTRUCTED as an opener (no web page draws it), so this artefact is quarantined exactly like the
route pages' (`report_eligible: false`, no claim id, no badge). One file holds the drawings
(`nodes`) and the corpus cases (`cases`), in the route-artefact shape `replay_labels.route_items`
and `routes_techniques_section` read.

The rule, per player-round, on the replay page's own decoder (`replay_section.decode_boards`, the
same boards `replay_labels` re-checks every label against):
  * bag 1: the board after six locks equals t556 cell for cell (colour too), or its mirror t571;
  * bag 2: the first board after locks 6-19 equal, by occupancy and with no garbage, to one of the
    board's bag-2 endings with the TST slot open (the tilings `tst-openers-tp-builds-no180.json`
    builds), in the bag-1 hand;
  * Perfect Clear: the first lock within 14 after that board that clears lines and empties it.
A stage past the round's verified prefix is recorded with `verified: false` and labels nothing."""
import argparse
import glob
import hashlib
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from pipeline.replay_section import decode_boards, NEXT_SHOWN  # noqa: E402

OUT = "analysis/nessie-facts.json"
BOARDS = "analysis/tst-openers-tp-no180.json"
BUILDS = "analysis/tst-openers-tp-builds-no180.json"
BOARD, MIRROR = "t556", "t571"
BAG1_LOCKS = 6
BAG2_FIRST, BAG2_LAST = 6, 19
PC_WINDOW = 14
MIRROR_LETTER = {"J": "L", "L": "J", "S": "Z", "Z": "S"}


def md5(rel):
    with open(os.path.join(REPO, rel), "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()


def load(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as fh:
        return json.load(fh)


def rows_of(cells):
    """{y-UP index: letter} -> top-first rows, '-' empty."""
    h = max(c // 10 for c in cells) + 1
    return ["".join(cells.get(y * 10 + x, "-").lower() for x in range(10)) for y in range(h - 1, -1, -1)]


def nodes():
    boards = {b["name"]: b for b in load(BOARDS)["boards"]}
    b, m = boards[BOARD], boards[MIRROR]
    assert b.get("held") == "S" or b.get("held") is None, b.get("held")
    grid = {c: p for p, cs in b["pieces"] for c in cs}
    mgrid = {(c // 10) * 10 + 9 - c % 10: MIRROR_LETTER.get(p, p) for p, cs in b["pieces"] for c in cs}
    assert mgrid == {c: p for p, cs in m["pieces"] for c in cs}, "t571 is not t556's mirror"
    out = [{"id": "bag1.nessie", "bag": 1, "parent": None, "locks": BAG1_LOCKS,
            "label": f"bag 1: {BOARD} (S held); {MIRROR} (Z held) is its mirror",
            "rows": rows_of(grid), "grid": {str(k): v for k, v in sorted(grid.items())}}]
    builds = load(BUILDS)["builds"]
    for key in sorted(k for k in builds if k.split("#")[0] == BOARD):
        order = builds[key]["order"]
        cells = {c: p for p, cs, _sd in order for c in cs}
        cls = key.split("#")[1]
        out.append({"id": f"2.ending{cls}", "bag": 2, "parent": "bag1.nessie", "locks": len(order),
                    "label": f"bag 2: ending {cls}, the TST slot open ({key} of {BUILDS})",
                    "rows": rows_of(cells)})
    return out


def occ(rows, mirrored):
    rs = ["".join("." if ch in "-U" else "#" for ch in r) for r in rows]
    if mirrored:
        rs = [r[::-1] for r in rs]
    while rs and set(rs[0]) == {"."}:
        rs.pop(0)
    return rs


def board_occ(board):
    """None if any garbage; else occupancy rows top first, trimmed."""
    rs = []
    for row in reversed(board):
        if any(v == "G" for v in row):
            return None
        rs.append("".join("." if v is None else "#" for v in row))
    while rs and set(rs[0]) == {"."}:
        rs.pop(0)
    return rs


def cases(ns, sessions):
    b1 = ns[0]
    want = {int(k): v for k, v in b1["grid"].items()}
    mwant = {(c // 10) * 10 + 9 - c % 10: MIRROR_LETTER.get(p, p) for c, p in want.items()}
    endings = [n for n in ns if n["bag"] == 2]
    out = []
    for s in sessions:
        data = load(f"sessions/{s}/sim/replay-facts.json")
        facts = load(f"sessions/{s}/report/facts.json")
        at = {(m["file"], fr["index"]): (mi + 1, ri + 1) for mi, m in enumerate(facts["matches"])
              for ri, fr in enumerate(m["rounds"])}
        for rr in data["rounds"]:
            for p in rr["players"]:
                locks = p["locks"]
                if len(locks) < BAG1_LOCKS:
                    continue
                boards = [[row[:] for row in bd] for _p, _f, bd in decode_boards(data, rr["seq"], locks, NEXT_SHOWN)]
                g = {y * 10 + x: boards[BAG1_LOCKS - 1][y][x] for y in range(len(boards[0]))
                     for x in range(10) if boards[BAG1_LOCKS - 1][y][x]}
                mir = None
                if g == want:
                    mir = False
                elif g == mwant:
                    mir = True
                if mir is None:
                    continue
                v = p["prefix"]["verified_to"]
                mi, ri = at[(rr["file"], rr["round"])]
                c = {"session": s, "file": rr["file"], "round_index0": rr["round"], "match": mi, "round": ri,
                     "player": p["user"], "verified_to": v, "board": MIRROR if mir else BOARD,
                     "bag1": {"node": "bag1.nessie", "mirrored": mir, "lock": BAG1_LOCKS,
                              "matched_variants": [f"bag1.nessie{' (mirrored)' if mir else ''} @{BAG1_LOCKS}"]},
                     "bag2": None, "pc": None, "snapshots": []}
                for i in range(BAG2_FIRST, min(BAG2_LAST, len(boards) - 1) + 1):
                    o = board_occ(boards[i])
                    hit = [n for n in endings if o is not None and o == occ(n["rows"], mir)]
                    if hit:
                        c["bag2"] = {"node": hit[0]["id"], "lock": i, "mirrored": mir,
                                     "garbage_rows_stripped": 0, "verified": i <= v}
                        for k in range(i + 1, min(i + PC_WINDOW, len(boards) - 1) + 1):
                            if locks[k][2] > 0 and all(x is None for row in boards[k] for x in row):
                                c["pc"] = {"node": "pc", "lock": k, "verified": k <= v}
                                break
                        break
                deepest = c["pc"] or c["bag2"] or c["bag1"]
                c["deepest"] = "pc" if c["pc"] else deepest["node"]
                c["deepest_lock"] = deepest["lock"]
                out.append(c)
    return out


def build():
    sessions = sorted(os.path.basename(os.path.dirname(os.path.dirname(f)))
                      for f in glob.glob(os.path.join(REPO, "sessions/*/sim/replay-facts.json")))
    ns = nodes()
    cs = cases(ns, sessions)
    return {
        "schema": "nessie-facts/1",
        "report_eligible": False,
        "means": "which corpus rounds opened with ネッシー砲 (t556 / t571) and how far each went",
        "not_eligible_because": "one decoder over one simulator's boards; the opener is constructed, no web page draws it",
        "rules": {"bag1_locks": BAG1_LOCKS, "bag1_match": "cell for cell, colour too, as drawn or mirrored",
                  "bag2_locks": [BAG2_FIRST, BAG2_LAST], "bag2_garbage": "refuse",
                  "bag2_match": "by occupancy, no garbage, in the bag-1 hand",
                  "pc_window": PC_WINDOW},
        "inputs": {BOARDS: md5(BOARDS), BUILDS: md5(BUILDS), "pipeline/sim/emit-nessie-facts.py":
                   md5("pipeline/sim/emit-nessie-facts.py")},
        "sessions": sessions,
        "nodes": ns,
        "cases": cs,
    }


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    text = dump(build())
    if a.check:
        with open(os.path.join(REPO, OUT), encoding="utf-8") as fh:
            if fh.read() != text:
                sys.exit(f"{OUT} is stale: re-run pipeline/sim/emit-nessie-facts.py --out {OUT}")
        print(f"{OUT}: current")
        return
    with open(a.out or os.path.join(REPO, OUT), "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"wrote {a.out or OUT}")


if __name__ == "__main__":
    main()
