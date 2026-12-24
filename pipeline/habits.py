"""盤面習慣 — four per-player habits read off one session's replay timeline (yachi, 2026-12-21: 「1-4」).

    python3 -m pipeline.habits sessions/<date> --write   # write sessions/<date>/sim/habit-facts.json
    python3 -m pipeline.habits sessions/<date> --check   # fail unless the committed file is what this writes

The ideas come from the evaluation terms of the Puyo Puyo Tetris AI "Hoiko" (ultimacrown/HoikoCode20230120:
its hole, roof, height and wasted-T/I terms, and its combo bookkeeping). That repository carries no licence,
so none of its code is here; every rule below is this module's own and is stated where it is applied.

Source: the SESSION's `sim/replay-facts.json` (the animated replay's timeline: per lock the piece, its cells,
lines, spin, the garbage inserted before it and the hold flag), decoded with `replay_section.decode_boards`,
the decoder every replay page uses. facts.json supplies the anchor and nothing else.

The four habits, per player, over every round (definitions reviewed with Neon, 2026-12-21):
  1. T 同 I 點用 — after the opener window (0-based lock > WINDOW, the convention of every opener metric),
     each T lock by what it did (full T-spin clear, mini, plain clear, nothing), and each I lock: a quad, a
     non-quad while the board before it held an open four-deep well (`_well`: an I dropped there would
     have cleared four), or a non-quad with no such well. Only the middle one is "wasted"; a 7-bag adds
     2.8 rows, so most I's cannot be quads.
  2. 長命窿 — a lock that leaves a covered hole (an empty cell with a filled cell above it in its column)
     in the player's OWN stack (a row holding no garbage) that was not covered before it and is STILL a
     covered hole `LASTING` locks later (two bags; the next T can be 13 locks away), carried through every
     garbage insertion and line clear in between. A hole still open when the round ends sooner is
     counted at the last lock. Burying a garbage row's hole is not counted.
  3. 太高 — per round: whether the player's own stack (garbage rows left out) ever passed `HIGH` rows,
     and whether the whole stack passed `DANGER` rows; if it did, whether it came back to `HIGH` or
     under afterwards (recovered) and whether the player won the round.
  4. 斷 combo — runs of at least `COMBO_MIN` consecutive clearing locks. A run that ends with no garbage
     left on the board is a clean finish and a run cut by the round's end is neither; the rest stopped
     with garbage still there, and the piece that stopped them is tallied and drawn.

Anchors: four counts the replay itself records, read through facts.json (twice-extracted), per
player-round: pieces (= locks), quads (= locks clearing four), full T-spin clears and `topcombo` (= the
longest run of clearing locks). The emitter refuses to write an artefact that disagrees and lists none
as exceptions: the timeline's piece, lines and spin are what every habit above reads.

Every figure is an integer count; nothing is rounded.
"""
import hashlib
import json
import os
import sys

from pipeline import replay_section

SCHEMA = "habit-facts/1"
REL = os.path.join("sim", "habit-facts.json")
WINDOW = 21          # 0-based locks 0..21 are the opener window (WINDOW_PIECES, every opener metric)
LASTING = 14         # a hole still there two bags later (the next T can be 13 locks away)
HIGH, DANGER = 10, 15
COMBO_MIN = 4        # consecutive clearing locks
SHOW = 3             # examples kept per player and habit
SHOWN = 5            # next-queue length decode_boards needs


def _heights(board):
    w = len(board[0])
    h = [0] * w
    for y in range(len(board) - 1, -1, -1):
        row = board[y]
        for x in range(w):
            if h[x] == 0 and row[x] is not None:
                h[x] = y + 1
    return h


def _holes(board, heights):
    return {(x, y) for x in range(len(heights)) for y in range(heights[x]) if board[y][x] is None}


def _garbage_rows(board):
    """Garbage rows sit at the bottom (insertion is at the bottom and a row clears only when full): a row
    holding a 'G' cell is one."""
    return sum(1 for row in board if "G" in row)


def _well(board):
    """True when some column is an open four-deep well: four stacked rows each missing exactly that column's
    cell, and nothing above them in it, i.e. an I dropped there clears four."""
    w = len(board[0])
    h = _heights(board)
    for x in range(w):
        n, k = 0, h[x]   # column x is empty from h[x] up; count rows from there that miss only x
        while k < len(board) and all(board[k][c] is not None for c in range(w) if c != x):
            n += 1
            k += 1
        if n >= 4:
            return True
    return False


VIEW = 20            # rows of board kept per example


def _view(board, heights):
    """The top VIEW rows of the stack (y-up, bottom first) and the row they start at."""
    top = max(max(heights), 1)
    lo = max(0, top + 1 - VIEW)
    return lo, ["".join(c if c is not None else "." for c in board[y]) for y in range(lo, min(top + 1, len(board)))]


def _walk(data, rnd, p):
    """Per lock: (piece, lines, spin, holes before, holes after, heights after, board after rows, garbage
    rows inserted, cleared rows (pre-clear y))."""
    out = []
    prev = [[None] * data["board"]["width"] for _ in range(data["board"]["rows"])]
    for lk, (piece, full, board) in zip(p["locks"], replay_section.decode_boards(data, rnd["seq"], p["locks"], SHOWN)):
        ins = sum(a for _c, a in lk[4])
        before = [r[:] for r in prev]
        rows = len(before)
        for column, amount in lk[4]:   # exactly decode_boards' insertion
            new = []
            for _ in range(amount):
                row = ["G"] * len(before[0])
                row[column] = None
                new.append(row)
            before[0:0] = new
            del before[rows - amount - 1:rows - 1]
        hb = _holes(before, _heights(before))
        ha_heights = _heights(board)
        ha = _holes(board, ha_heights)
        snap = [r[:] for r in board]
        out.append({"piece": piece, "lines": lk[2], "spin": lk[3], "attack": lk[6], "held": lk[5],
                    "ins": ins, "full": list(full), "before": hb, "after": ha, "heights": ha_heights,
                    "board": snap, "pre": before})
        prev = snap
    return out


def _carry(y, step):
    """Where row y of the board after lock i sits after the next lock (its garbage, then its clear); None
    if that row was cleared."""
    y += step["ins"]
    if y in step["full"]:
        return None
    return y - sum(1 for f in step["full"] if f < y)


def _new_holes(steps, i):
    s = steps[i]
    # the hole set before this lock, already shifted by its garbage (computed on `pre`)
    return sorted(h for h in s["after"] if _back(h, s) not in s["before"])


def _back(h, s):
    """A cell of the board after lock s, mapped to the board before it (after its garbage), or None when
    it sits on a row this lock completed... which cannot hold a hole. Rows above cleared rows move up."""
    x, y = h
    for f in sorted(s["full"]):
        if f <= y:
            y += 1
    return (x, y)


def _lasting(steps, i, holes):
    last = min(i + LASTING, len(steps) - 1)
    alive = []
    for x, y in holes:
        yy = y
        for j in range(i + 1, last + 1):
            yy = _carry(yy, steps[j])
            if yy is None:
                break
        if yy is not None and (x, yy) in steps[last]["after"]:
            alive.append([x, y])
    return alive


def _who_won(p):
    return p["ending"] == "winner"


def session(sdir):
    with open(os.path.join(sdir, "sim", "replay-facts.json"), "rb") as fh:
        raw = fh.read()
    data = json.loads(raw)
    with open(os.path.join(sdir, "report", "facts.json"), encoding="utf-8") as fh:
        facts = json.load(fh)
    matches = {m["file"]: m for m in facts["matches"]}
    users = list(facts["players"])
    pl = {u: {"user": u, "rounds": 0,
              "waste": {"T": {"pieces": 0, "full_tspin": 0, "mini": 0, "plain_clear": 0, "no_clear": 0,
                              "spin_no_clear": 0},
                        "I": {"pieces": 0, "quad": 0, "well_not_quad": 0, "no_well": 0}},
              "holes": {"locks": 0, "locks_scored": 0, "locks_lasting": 0, "lasting_cells": 0, "worst": []},
              "height": {"rounds_own_high": 0, "rounds_own_high_lost": 0, "rounds_danger": 0,
                         "rounds_danger_recovered": 0, "rounds_danger_recovered_won": 0,
                         "rounds_danger_won": 0, "rounds_danger_lost": 0},
              "combos": {"runs": 0, "broken": 0, "clean": 0, "round_end": 0, "longest": [], "breakers": {}}}
          for u in users}
    anchor = {"player_rounds": 0, "agree": 0, "exceptions": []}
    for rnd in data["rounds"]:
        fr = matches[rnd["file"]]
        mi = fr["index"]
        for p in rnd["players"]:
            u = p["user"]
            fp = fr["rounds"][rnd["round"]]["players"][u]
            locks = p["locks"]
            P = pl[u]
            P["rounds"] += 1
            where = {"match": mi, "round": rnd["round"] + 1}
            # anchors
            run = best = 0
            for lk in locks:
                run = run + 1 if lk[2] > 0 else 0
                best = max(best, run)
            got = {"pieces": len(locks), "quads": sum(1 for lk in locks if lk[2] == 4),
                   "tspin_clears": sum(1 for lk in locks if lk[3] == 2 and lk[2] > 0), "topcombo": best}
            c = fp["clears"]
            want = {"pieces": fp["pieces"], "quads": c["quads"],
                    "tspin_clears": c["tspin_singles"] + c["tspin_doubles"] + c["tspin_triples"],
                    "topcombo": fp["topcombo"]}
            anchor["player_rounds"] += 1
            if got == want:
                anchor["agree"] += 1
            else:
                anchor["exceptions"].append({**where, "user": u, "timeline": got, "replay": want})
            steps = _walk(data, rnd, p)
            # 1. T and I use, after the opener window
            for i, s in enumerate(steps):
                if i <= WINDOW:
                    continue
                if s["piece"] == "T":
                    w = P["waste"]["T"]
                    w["pieces"] += 1
                    if s["spin"] == 2 and s["lines"] > 0:
                        w["full_tspin"] += 1
                    elif s["spin"] == 1:
                        w["mini"] += 1
                    elif s["spin"] == 2:
                        w["spin_no_clear"] += 1
                    elif s["lines"] > 0:
                        w["plain_clear"] += 1
                    else:
                        w["no_clear"] += 1
                elif s["piece"] == "I":
                    w = P["waste"]["I"]
                    w["pieces"] += 1
                    if s["lines"] == 4:
                        w["quad"] += 1
                    elif _well(s["pre"]):
                        w["well_not_quad"] += 1
                    else:
                        w["no_well"] += 1
            # 2. lasting holes in the player's own stack (rows holding no garbage)
            H = P["holes"]
            for i, s in enumerate(steps):
                H["locks"] += 1
                g = _garbage_rows(s["board"])
                new = [h for h in _new_holes(steps, i) if h[1] >= g]
                if not new:
                    continue
                H["locks_scored"] += 1
                alive = _lasting(steps, i, new)
                if not alive:
                    continue
                H["locks_lasting"] += 1
                H["lasting_cells"] += len(alive)
                lo, rows = _view(s["board"], s["heights"])
                H["worst"].append({**where, "lock": i + 1, "piece": s["piece"], "holes": alive,
                                   "garbage_rows": g, "from_row": lo, "board": rows,
                                   "placed": _placed(data, rnd, p, i, s)})
            # 3. height: own stack (garbage rows left out) and whole stack, and recovery
            hi = da = None
            for i, s in enumerate(steps):
                own = max(s["heights"]) - _garbage_rows(s["board"])
                if hi is None and own > HIGH:
                    hi = i
                if da is None and max(s["heights"]) > DANGER:
                    da = i
            won = _who_won(p)
            Hh = P["height"]
            if hi is not None:
                Hh["rounds_own_high"] += 1
                Hh["rounds_own_high_lost"] += 0 if won else 1
            if da is not None:
                Hh["rounds_danger"] += 1
                back = next((j for j in range(da + 1, len(steps)) if max(steps[j]["heights"]) <= HIGH), None)
                if back is not None:
                    Hh["rounds_danger_recovered"] += 1
                    Hh["rounds_danger_recovered_won"] += 1 if won else 0
                else:
                    Hh["rounds_danger_lost" if not won else "rounds_danger_won"] += 1
            # 4. combos, and the ones that stopped with garbage still on the board
            C = P["combos"]
            i = 0
            while i < len(steps):
                if steps[i]["lines"] == 0:
                    i += 1
                    continue
                j = i
                while j < len(steps) and steps[j]["lines"] > 0:
                    j += 1
                n = j - i
                if n >= COMBO_MIN:
                    C["runs"] += 1
                    if j >= len(steps):
                        C["round_end"] += 1
                    elif _garbage_rows(steps[j - 1]["board"]) == 0:
                        C["clean"] += 1
                    else:
                        end = steps[j]["piece"]
                        C["broken"] += 1
                        C["breakers"][end] = C["breakers"].get(end, 0) + 1
                        last = steps[j]
                        lo, rows = _view(last["board"], last["heights"])
                        C["longest"].append({**where, "start": i + 1, "length": n,
                                             "attack": sum(steps[k]["attack"] for k in range(i, j)),
                                             "ended_by": end, "end_lock": j + 1,
                                             "garbage_rows": _garbage_rows(last["board"]),
                                             "from_row": lo, "board": rows,
                                             "placed": _placed(data, rnd, p, j, steps[j])})
                i = j
    for P in pl.values():
        P["holes"]["worst"].sort(key=lambda e: (-len(e["holes"]), e["match"], e["round"], e["lock"]))
        P["holes"]["worst"] = P["holes"]["worst"][:SHOW]
        P["combos"]["longest"].sort(key=lambda e: (-e["length"], -e["attack"], e["match"], e["round"], e["start"]))
        P["combos"]["longest"] = P["combos"]["longest"][:SHOW]
        P["combos"]["breakers"] = dict(sorted(P["combos"]["breakers"].items(), key=lambda kv: (-kv[1], kv[0])))
    if anchor["exceptions"]:
        raise SystemExit(f"habits: {len(anchor['exceptions'])} player-round(s) disagree with the replay's own "
                         f"counters, e.g. {anchor['exceptions'][0]}")
    return {
        "schema": SCHEMA,
        "session": data["session"],
        "report_eligible": False,
        "means": "Four per-player habits read off the simulated replay timeline: how T and I pieces were used "
                 "after the opener window (an I that missed an open four-deep well), placements leaving holes "
                 "in the player's own stack still covered two bags later, own-stack height past 10 rows and "
                 "whole-stack height past 15 rows with recovery, and combos stopped with garbage still on the "
                 "board.",
        "not_eligible_because": "The boards are the replay simulator's; no second implementation checks "
                                "which lock left which hole. The anchor covers the counts every habit reads.",
        "rules": {"opener_window_last_lock_0based": WINDOW, "lasting_locks": LASTING, "high_rows": HIGH,
                  "danger_rows": DANGER, "combo_min_locks": COMBO_MIN, "examples_kept": SHOW},
        "md5": {"replay_facts": hashlib.md5(raw).hexdigest(),
                "habits_py": _md5(__file__)},
        "anchor": anchor,
        "players": [pl[u] for u in users],
    }


def _placed(data, rnd, p, i, s):
    """The placed piece's cells on the board AFTER its lock (x, y-up), [] when its row(s) cleared."""
    b = data["board"]
    piece = s["piece"]
    cells = replay_section._place_cells(data["shapes"], b["width"], b["rows"], piece, p["locks"][i][1])
    out = []
    full = sorted(s["full"])
    for c in cells:
        y, x = divmod(c, b["width"])
        if y in full:
            continue
        out.append([x, y - sum(1 for f in full if f < y)])
    return sorted(out)


def _md5(path):
    with open(path, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()


def render(sdir):
    return json.dumps(session(sdir), ensure_ascii=False, indent=1, sort_keys=False) + "\n"


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0].startswith("-"):
        print("usage: python3 -m pipeline.habits sessions/<date> [--write|--check]", file=sys.stderr)
        return 2
    sdir = argv[0].rstrip("/")
    path = os.path.join(sdir, REL)
    text = render(sdir)
    if "--write" in argv:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {path}")
        return 0
    if "--check" in argv:
        try:
            with open(path, encoding="utf-8") as fh:
                old = fh.read()
        except FileNotFoundError:
            print(f"FAIL {path} missing", file=sys.stderr)
            return 1
        if old != text:
            print(f"FAIL {path} is not what pipeline.habits writes; re-run with --write", file=sys.stderr)
            return 1
        print(f"ok  {path}")
        return 0
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
