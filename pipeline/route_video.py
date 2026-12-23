"""影片實戰例子 on a route page: one game read off a video, replayed by rule and drawn beside the route.

A route page may name a video file (`RouteSiteProfile.video_example`, a path under the repo). The file
holds a board read off a video just before the route's first spin (a TST for 山岳積み2号, under the key
`tst`; any T-spin under `spin`, whose `kind` is `tss`, `tsd` or `tst`), that spin, and every placement
after it to a Perfect Clear. This module checks the read against the route and the rules, and renders
the section:

* the start board equals the route's node (`bag2_node`, or `spin_node`) by occupancy (its `U` cells
  read empty);
* only when the file names `bag1_cells` (a TST route): those cells are, letter for letter, a board of
  the T-placed ranking (`analysis/tst-openers-tp-no180.json`) with the named piece held; that board
  lists a shape whose names carry the bag-2 node and whose TST cells are the node's `U` cells, and the
  section prints that ranking's figures;
* the spin fills the `U` cells, clears the stated rows and leaves the route's after board;
* every later placement is a whole tetromino of its letter, on empty cells, resting on the floor or a
  filled cell, clearing the stated rows; a `spin: tsd` or `spin: tss` placement is a T with three
  corners filled and both corners on its nub side filled; the last leaves the board empty.

Whether each placement can be REACHED from spawn is not checked, and the section says so. The video
is not corpus data: it is in no count, window or agreement set. The figures printed beside it are read
off the ranking artefact at render time, never typed here or in the prose.
"""

import json
import hashlib
import math
import os
from fractions import Fraction

from pipeline.check_runner_share import schedule_free

W = 10

SHAPES = {
    "i": [(0, 0), (1, 0), (2, 0), (3, 0)],
    "o": [(0, 0), (1, 0), (0, 1), (1, 1)],
    "t": [(0, 0), (1, 0), (2, 0), (1, 1)],
    "s": [(0, 0), (1, 0), (1, 1), (2, 1)],
    "z": [(1, 0), (2, 0), (0, 1), (1, 1)],
    "j": [(0, 0), (1, 0), (2, 0), (0, 1)],
    "l": [(0, 0), (1, 0), (2, 0), (2, 1)],
}


def _need(ok, msg):
    if not ok:
        raise SystemExit(f"route_video: {msg}")


def _norm(cells):
    mx, my = min(x for x, _ in cells), min(y for _, y in cells)
    return frozenset((x - mx, y - my) for x, y in cells)


def _rotations(piece):
    out, cur = set(), SHAPES[piece]
    for _ in range(4):
        out.add(_norm(cur))
        cur = [(y, -x) for x, y in cur]
    return out


ROT = {p: _rotations(p) for p in SHAPES}


def rows_to_grid(rows):
    """Rows top->bottom ('-' empty) -> grid bottom-up, list of lists."""
    return [list(r) for r in reversed(rows)]


def grid_to_rows(grid, height):
    g = [r for r in grid] + [["-"] * W for _ in range(max(0, height - len(grid)))]
    return ["".join(r) for r in reversed(g[:height])]


def _filled(grid, x, y):
    if x < 0 or x >= W or y < 0:
        return True
    return y < len(grid) and grid[y][x] != "-"


def _occ(grid):
    return {(x, y) for y, r in enumerate(grid) for x, c in enumerate(r) if c != "-"}


def lock(grid, piece, cells, lines, label):
    """Place `piece` at `cells` (bottom-up coords) and clear full rows; returns the new grid."""
    _need(_norm(cells) in ROT[piece], f"{label}: {cells} is not a {piece.upper()}")
    for x, y in cells:
        _need(0 <= x < W and y >= 0 and not _filled(grid, x, y), f"{label}: cell {(x, y)} is not empty")
    _need(any(y == 0 or _filled(grid, x, y - 1) for x, y in cells), f"{label}: the piece rests on nothing")
    g = [r[:] for r in grid]
    top = max(y for _, y in cells)
    while len(g) <= top:
        g.append(["-"] * W)
    for x, y in cells:
        g[y][x] = piece
    full = [y for y, r in enumerate(g) if all(c != "-" for c in r)]
    _need(len(full) == lines, f"{label}: clears {len(full)} rows, the read says {lines}")
    g = [r for y, r in enumerate(g) if y not in full]
    while g and all(c == "-" for c in g[-1]):
        g.pop()
    return g


def t_spin_full(grid, cells):
    """True when a T at `cells` has three corners filled and both corners on its nub side filled."""
    cells = [tuple(c) for c in cells]
    cs = set(cells)
    centre = [c for c in cells if sum((c[0] + dx, c[1] + dy) in cs for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) == 3]
    _need(len(centre) == 1, f"{cells} is not a T")
    cx, cy = centre[0]
    nub = [(x - cx, y - cy) for x, y in cells if (x, y) != (cx, cy) and (2 * cx - x, 2 * cy - y) not in cs][0]
    corners = [(cx + a, cy + b) for a in (-1, 1) for b in (-1, 1)]
    front = [(cx + nub[0] + nub[1], cy + nub[1] + nub[0]), (cx + nub[0] - nub[1], cy + nub[1] - nub[0])]
    return sum(_filled(grid, *c) for c in corners) >= 3 and all(_filled(grid, *c) for c in front)


def t_spin_corners(grid, cells):
    """True when a T at `cells` has at least three of its four corners filled: a T-spin by the corner rule. Whether
    it is full or mini also depends on the last kick (TETR.IO upgrades a mini whose last rotation used the far kick),
    which only the engine that found the play knows; exact_frames asks this much and takes "full" from the engine."""
    cells = [tuple(c) for c in cells]
    cs = set(cells)
    centre = [c for c in cells if sum((c[0] + dx, c[1] + dy) in cs for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) == 3]
    _need(len(centre) == 1, f"{cells} is not a T")
    cx, cy = centre[0]
    return sum(_filled(grid, cx + a, cy + b) for a in (-1, 1) for b in (-1, 1)) >= 3


def _route_u(rows):
    h = len(rows)
    return sorted((x, h - 1 - i) for i, r in enumerate(rows) for x, c in enumerate(r) if c == "U")


def _route_occ(rows, u_filled=False):
    """A route board's occupancy. `U` is the empty slot on a board before the spin, and the T's surviving
    cells on an after-the-spin board (the routes legend), so an after board passes u_filled=True."""
    g = rows_to_grid([r if u_filled else r.replace("U", "-") for r in rows])
    while g and all(c == "-" for c in g[-1]):
        g.pop()
    return _occ(g)


def load(repo, rel):
    with open(os.path.join(repo, rel), encoding="utf-8") as f:
        v = json.load(f)
    _need(v.get("schema") == "route-video/1" and v.get("report_eligible") is False and v.get("video_tier") is True,
          f"{rel} is not route-video/1 marked report_eligible: false / video_tier: true")
    return v


def find_board(art, start, held, bag1):
    """The ranking board on exactly the read bag-1 cells, whose pieces sit letter for letter in the start
    grid, with `held` in the hold. (Letters alone are not enough: a bag-2 O or I can stand in for one.)"""
    want = {x + W * y for x, y in bag1}
    hits = [b for b in art["boards"] if b["held"] == held.upper()
            and {i for _p, idx in b["pieces"] for i in idx} == want and all(
        all(start[i // W][i % W] == p.lower() if i // W < len(start) else False for i in idx) for p, idx in b["pieces"])]
    _need(len(hits) == 1, f"{len(hits)} ranking boards match the video's bag 1 with {held} held (want exactly one)")
    return hits[0]


#: a T-spin kind -> the rows it clears
SPIN_LINES = {"tss": 1, "tsd": 2, "tst": 3}


def first_spin(v):
    """(kind, the spin's read, the route node it starts from): `tst` + `bag2_node`, or `spin` + `spin_node`."""
    if "tst" in v:
        return "tst", v["tst"], v["bag2_node"]
    s = v["spin"]
    _need(s.get("kind") in SPIN_LINES and s["lines"] == SPIN_LINES[s["kind"]] and s["piece"] == "t",
          f"the first spin {s} is not a T clearing its kind's rows")
    return s["kind"], s, v["spin_node"]


def replay(v, by_id):
    """Check the read; returns the boards to draw: [(label key, rows top->bottom)]. A placement's spin
    boards are keyed before_<kind> / after_<kind>, with _2 added when the first spin is that kind."""
    kind, spin, node_id = first_spin(v)
    name = kind.upper()
    node, after = by_id[node_id], by_id[v["after_node"]]
    grid = rows_to_grid(v["start_rows"])
    _need(_occ(grid) == _route_occ(node["rows"]),
          f"the video's board before the {name} is not {node_id} by occupancy")
    u = _route_u(node["rows"])
    _need(sorted(map(tuple, spin["cells"])) == u, f"the {name} cells are not {node_id}'s U cells {u}")
    _need(t_spin_full(grid, spin["cells"]), f"the {name}'s T does not have its corners filled")
    height = max(len(node["rows"]) - 1, len(v["start_rows"]))
    grids = [(f"before_{kind}", grid)]
    grid = lock(grid, "t", [tuple(c) for c in spin["cells"]], spin["lines"], name)
    _need(_occ(grid) == _route_occ(after["rows"], u_filled=True), f"the board after the {name} is not {v['after_node']} by occupancy")
    grids.append((f"after_{kind}", grid))
    ps = v["placements"]
    _need(ps and ps[-1].get("pc") is True and sum(1 for p in ps if p.get("pc")) == 1,
          "the last placement, and only it, must be the Perfect Clear")
    for n, p in enumerate(ps, 1):
        cells = [tuple(c) for c in p["cells"]]
        sp = p.get("spin")
        key = f"{sp}_2" if sp == kind else sp
        if sp:
            _need(sp in ("tsd", "tss") and p["piece"] == "t" and p["lines"] == SPIN_LINES[sp] and t_spin_full(grid, cells),
                  f"placement {n} is not a full {str(sp).upper()}")
            grids.append((f"before_{key}", grid))
        if p.get("pc"):
            grids.append(("before_pc", grid))
        grid = lock(grid, p["piece"], cells, p["lines"], f"placement {n}")
        if sp:
            grids.append((f"after_{key}", grid))
    _need(not grid, "the board is not empty after the last placement")
    height = max([height] + [len(g) for _k, g in grids])
    return [(k, grid_to_rows(g, height)) for k, g in grids]


def rates(repo, v, by_id):
    """Figures read off the no-180 ranking: (rep name, board, shape index, deals built, per-shape built, p5)."""
    from pipeline import tst_openers_tp_page as P
    art, cat = P.load_inputs(repo, tag="-no180")
    start = rows_to_grid(v["start_rows"])
    b = find_board(art, start, v["held_bag1"], v["bag1_cells"])
    u = _route_u(by_id[v["bag2_node"]]["rows"])
    want = f"{v['opener']} {v['bag2_node']}"
    idx = [i for i, s in enumerate(b["shapes"]) if want in cat[s]["names"]]
    _need(len(idx) == 1, f"board {b['name']} lists {len(idx)} shapes named {want!r}")
    i = idx[0]
    _need(sorted(map(tuple, cat[b["shapes"][i]]["tst"])) == [tuple(c) for c in u],
          f"shape {b['shapes'][i]}'s TST cells are not {v['bag2_node']}'s U cells")
    cls = [c for c in b["classes"] if c[0] == i]
    _need(len(cls) == 1, f"shape index {i} has {len(cls)} classes on board {b['name']}")
    rep = [r for r, p in P.pairs(art, cat) if b["name"] in (r["name"], p["name"])]
    _need(len(rep) == 1, f"board {b['name']} is in {len(rep)} mirror pairs")
    built, _n, _j = P.figs(b, P.BK_SET)
    return dict(rep=rep[0]["name"], board=b["name"], built_n=b["cum"][P.BK_SET][-1], n2=P.N2,
                shape_n=b["built1"][i], p5=cls[0][2], bag=P.BAG, built=built)


def per_mille(fr):
    """Floored 每 1000 次."""
    return int(Fraction(fr) * 1000)


def row_masks(rows):
    """Rows top->bottom -> the route-pc-rs form: bottom-first, bit x = column x, empty rows dropped from the top."""
    m = [sum(1 << x for x, c in enumerate(r) if c != "-") for r in reversed(rows)]
    while m and m[-1] == 0:
        m.pop()
    return ",".join(map(str, m))


def wilson(k, n, z=1.96):
    """Wilson score 95% interval for k of n, as floats."""
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def sampled(repo, rel, boards):
    """The sampled route counts, checked against the replayed after-TST board."""
    with open(os.path.join(repo, rel), encoding="utf-8") as f:
        art = json.load(f)
    _need(art.get("schema") == "route-video-pc/1" and art.get("no180") is True and art.get("report_eligible") is False,
          f"{rel}: not a no-180 route-video-pc/1 marked report_eligible: false")
    for path, md5 in art["md5"].items():
        with open(os.path.join(repo, path), "rb") as f:
            _need(hashlib.md5(schedule_free(f.read()) if path.startswith(".github/workflows/") else f.read()).hexdigest() == md5, f"{rel}: stale, {path} changed since the run")
    after = dict(boards)["after_tst"]
    _need(art["rows"] == row_masks(after), f"{rel}: rows {art['rows']} are not the replayed after-TST board {row_masks(after)}")
    n, c = art["sample"], art["counts"]
    _need(n == len(art["streams"]) and c["route7"] <= c["tsd7"] <= c["pc7"], f"{rel}: counts do not hold together")
    out = {"n": n, "space": art["space"], "shards": len(art["seeds"])}
    for k in ("pc7", "tsd7", "route7"):
        lo, hi = wilson(c[k], n)
        out[k] = dict(k=c[k], pm=per_mille(Fraction(c[k], n)), lo=math.floor(lo * 1000), hi=math.ceil(hi * 1000))
    return out


def garbage_calc(b2b, combo, lines, spin):
    """oracle-rs `garbage_calc` (TETR.IO's garbageCalcV2, B2B chaining on); spin is None, "mini" or "full"."""
    if lines == 0:
        g = 0.0
    elif lines <= 3:
        g = {"full": (2.0, 4.0, 6.0), "mini": (0.0, 1.0, 2.0)}.get(spin, (0.0, 1.0, 2.0))[lines - 1]
    elif lines == 4:
        g = 10.0 if spin else 4.0
    else:
        g = (12.0 + 2.0 * (lines - 5)) if spin else (5.0 + (lines - 5))
    if lines > 0 and b2b > 0:
        l = math.log1p(b2b * 0.8)
        g += math.floor(1 + l) + (0.0 if b2b == 1 else (1 + l % 1) / 3)
    if combo > 0:
        g *= 1 + 0.25 * combo
        if combo > 1:
            g = max(math.log1p(combo * 1.25), g)
    return g


ALLCLEAR = 10


def attack(clears):
    """Walk (lines, spin, pc) locks from a fresh round (b2b -1, combo -1) by oracle-rs `Engine::lock`:
    returns [(lines, spin, pc, b2b, combo, sent)] for the clearing locks."""
    b2b = combo = -1
    out = []
    for lines, spin, pc in clears:
        if lines == 0:
            combo = -1
            continue
        combo += 1
        b2b = b2b + 1 if (spin or lines >= 4) else -1
        g = garbage_calc(max(b2b, 0), max(combo, 0), lines, spin)
        sent = math.floor(g) + (ALLCLEAR if pc else 0)
        out.append((lines, spin, pc, max(b2b, 0), max(combo, 0), sent))
    return out


def video_clears(v):
    """The video's locks from the TST on, as (lines, spin, pc)."""
    locks = [(first_spin(v)[1]["lines"], "full", False)]
    for p in v["placements"]:
        locks.append((p["lines"], "full" if p.get("spin") in ("tsd", "tss") else None, bool(p.get("pc"))))
    return locks


def section(site, routes, by_id, board_svg, esc, repo):
    """The section's HTML lines."""
    v = load(repo, site.p.video_example)
    PR = site.PROSE["video"]
    boards = replay(v, by_id)
    src = v["source"]
    out = [f'  <section class="scp-sec" id="video"><h2><a class="scp-self" href="#video">{esc(PR["heading"])}</a></h2>',
           '  <style>#video a.scp-self { color: inherit; text-decoration: none; } '
           '#video a.scp-self::after { content: " #"; opacity: .35; }</style>',
           f'  <p>{esc(PR["source"].format(game=src["game"], seconds=int(src["duration_s"])))}</p>',
           f'  <p>{esc(PR["read"])}</p>',
           f'  <p>{esc(PR["quarantine"])}</p>',
           '  <div class="scp-grid">']
    for key, rows in boards:
        out.append(f'    <figure class="scp-node">{board_svg(rows, PR["boards"][key])}'
                   f'<figcaption>{esc(PR["boards"][key])}</figcaption></figure>')
    out.append(f'    <figure class="scp-node"><figcaption>{esc(PR["pc_done"])}</figcaption></figure>')
    out.append("  </div>")
    if "bag1_cells" in v:
        out += _rate_lines(site, v, by_id, boards, esc, repo, PR)
    if getattr(site.p, "video_exact", ""):
        out += exact_lines(site, v, boards, esc, repo, PR, first_spin(v)[0])
    out += _attack_lines(v, esc, PR)
    out.append("  </section>")
    return out


def _rate_lines(site, v, by_id, boards, esc, repo, PR):
    """The T-placed ranking's figures and the sampled route counts (a TST route only)."""
    from pipeline.route_page import pct_span
    r = rates(repo, v, by_id)
    out = []
    out.append(f'  <h3 id="video-rates"><a class="scp-self" href="#video-rates">{esc(PR["rates_heading"])}</a></h3>')
    link = f'<a href="tst-openers.html#c{esc(r["rep"])}">{esc(PR["rates_link"])}</a>'
    out.append("  <p>" + esc(PR["rates_board"]).format(link=link) + "</p>")
    out.append("  <ul>")
    for key, den, num, dk in (("rate_built", r["n2"], r["built_n"], "n2"), ("rate_shape", r["n2"], r["shape_n"], "n2"),
                              ("rate_pc3", r["bag"], r["p5"], "bag")):
        pm = per_mille(Fraction(num, den))
        out.append(f'    <li>{esc(PR[key]).format(**{dk: den}, n=num, pm=pm, pct=pct_span(pm, num, den))}</li>')
    out.append("  </ul>")
    sp = sampled(repo, site.p.video_rates, boards)
    out.append(f'  <h3 id="video-route"><a class="scp-self" href="#video-route">{esc(PR["route_heading"])}</a></h3>')
    out.append(f'  <p>{esc(PR["route_intro"].format(**sp))}</p>')
    out.append("  <ul>")
    for k in ("pc7", "tsd7", "route7"):
        f = sp[k]
        out.append(f'    <li>{esc(PR["route_" + k]).format(n=sp["n"], **f, pct=pct_span(f["pm"], f["k"], sp["n"]), lop=pct_span(f["lo"]), hip=pct_span(f["hi"]))}</li>')
    out.append("  </ul>")
    out.append(f'  <p>{esc(PR["route_note"])}</p>')
    return out


def _attack_lines(v, esc, PR):
    """The video's clears walked through the attack table."""
    out = []
    clears = video_clears(v)
    got = attack(clears)
    out.append(f'  <h3 id="video-attack"><a class="scp-self" href="#video-attack">{esc(PR["attack_heading"])}</a></h3>')
    out.append(f'  <p>{esc(PR["attack_intro"])}</p>')
    out.append("  <ul>")
    for lines, spin, pc, b2b, combo, sent in got:
        kind = PR["attack_kind"]["pc" if pc else ("spin" if spin else "plain")][str(lines)]
        out.append(f'    <li>{esc(PR["attack_item"].format(kind=kind, b2b=b2b, combo=combo, sent=sent, pc=ALLCLEAR if pc else 0))}</li>')
    out.append("  </ul>")
    total = sum(g[-1] for g in got)
    alt = sum(g[-1] for g in attack([(0, None, False) if (c[0] and not c[1] and c[0] < 4) else c for c in clears]))
    last = got[-1]
    _need(last[2], "the last clear is not the Perfect Clear")
    out.append(f'  <p>{esc(PR["attack_total"].format(total=total, last=last[-1], alt=alt))}</p>')
    out.append(f'  <p>{esc(PR["attack_note"])}</p>')
    return out


# ---- every route of the same kind, counted exactly (`RouteSiteProfile.video_exact`) ------------------------------
# A route6 artefact (pipeline/sim/emit-route6.py) on the board the video's first spin leaves: how many dealt streams
# reach a Perfect Clear, one holding a full TSS, and one holding a TSS and a Tetris (the video's kind), and every
# (TSS place, Tetris column) group with one worked play. Every worked play is replayed HERE by this module's own
# rules (hold, whole pieces on empty resting cells, clears, the TSS corner rule, the empty end), and drawn as frames
# for a step player. The figures are read off the artefact at render time, never typed.

#: the step player's piece colours: the route page's own .scb- fills
EXACT_COL = {"i": "#3fb8c4", "o": "#d9b638", "t": "#9b5fd0", "s": "#4caf50", "z": "#d64f4a", "j": "#4a72d1", "l": "#e08a35"}


def exact_load(repo, rel, boards, kind):
    """The exact artefact, refused when stale or not on the replayed after-spin board."""
    with open(os.path.join(repo, rel), encoding="utf-8") as f:
        art = json.load(f)
    _need(art.get("schema") == "route-video-exact/1" and art.get("no180") is True and art.get("report_eligible") is False,
          f"{rel}: not a no-180 route-video-exact/1 marked report_eligible: false")
    for path, md5 in art["md5"].items():
        with open(os.path.join(repo, path), "rb") as f:
            _need(hashlib.md5(f.read()).hexdigest() == md5, f"{rel}: stale, {path} changed since the run")
    after = dict(boards)[f"after_{kind}"]
    _need(art["rows"] == row_masks(after), f"{rel}: rows {art['rows']} are not the replayed after-{kind} board {row_masks(after)}")
    _need(art["streams"] == 5040 * 42 and art["route"] <= art["tss"] <= art["pc"] <= art["streams"],
          f"{rel}: counts do not hold together")
    return art


def exact_frames(after_rows, h, g):
    """Replay one group's worked play from the after-spin board (letters kept) by the hold rule and lock(); returns
    the frames [{b: rows bottom first, f: full rows, n: new cells, k: caption key, p, i, held, lines}] and checks the
    play's first full TSS and first Tetris are the group's."""
    grid = rows_to_grid(after_rows)
    while grid and all(c == "-" for c in grid[-1]):
        grid.pop()
    deal = g["deal"].lower()
    hold, ptr = None, 0
    snap = lambda gr: ["".join(r) for r in gr] + ["-" * W] * (h - len(gr))
    frames = [{"b": snap(grid), "f": [], "n": [], "k": "start"}]
    cleared, tss, quad = 0, None, None
    for n, (p, cells, held, lines, spin) in enumerate(g["plan"], 1):
        p = p.lower()
        cur = deal[ptr]
        if held:
            if hold is None:
                _need(deal[ptr + 1] == p, f"group example step {n}: holds {cur} but {p} is not next")
                hold, ptr = cur, ptr + 2
            else:
                _need(hold == p, f"group example step {n}: swaps for {p} but the hold has {hold}")
                hold, ptr = cur, ptr + 1
        else:
            _need(cur == p, f"group example step {n}: places {p} but the current piece is {cur}")
            ptr += 1
        xy = [(c % W, c // W) for c in cells]
        _need(all(y < h for _x, y in xy), f"group example step {n}: outside the {h}-row frame")
        if spin:
            _need(p == "t" and lines == 1 and t_spin_corners(grid, xy), f"group example step {n}: not a T-spin Single by the corner rule")
            if tss is None:
                tss = (sorted(cells), cleared)
        if lines == 4 and quad is None:
            quad = xy[0][0]
        g2 = [r[:] for r in grid]
        while len(g2) <= max(y for _x, y in xy):
            g2.append(["-"] * W)
        for x, y in xy:
            g2[y][x] = p
        full = [y for y, r in enumerate(g2) if all(c != "-" for c in r)]
        frames.append({"b": snap(g2), "f": full, "n": list(cells), "k": "step", "i": n, "p": p.upper(), "held": bool(held),
                       "lines": lines, "spin": bool(spin)})
        grid = lock(grid, p, xy, lines, f"group example step {n}")
        cleared += lines
        if lines:
            frames.append({"b": snap(grid), "f": [], "n": [], "k": "pc" if not grid else "cleared"})
    _need(not grid, "a group example does not end on an empty board")
    _need(tss == (sorted(g["tss"]), g["tss_after"]) and ("tetris_col" not in g or quad == g["tetris_col"]),
          f"a group example's first TSS {tss} / Tetris column {quad} is not its group's")
    return frames


EXACT_JS = r"""
(()=>{const COL=JSON.parse(document.getElementById('vx-col').textContent),NS='http://www.w3.org/2000/svg',cs=18;
for(const fig of document.querySelectorAll('#video figure.vx-anim')){
 const F=JSON.parse(fig.dataset.frames),T=JSON.parse(fig.dataset.t),H=F[0].b.length;
 const svg=document.createElementNS(NS,'svg');svg.setAttribute('width',10*cs);svg.setAttribute('height',H*cs);
 svg.setAttribute('viewBox',`0 0 ${10*cs} ${H*cs}`);svg.setAttribute('class','scb');const R=[];
 for(let y=0;y<H;y++)for(let x=0;x<10;x++){const r=document.createElementNS(NS,'rect');r.setAttribute('x',x*cs+.5);r.setAttribute('y',(H-1-y)*cs+.5);
  r.setAttribute('width',cs-1);r.setAttribute('height',cs-1);svg.append(r);R.push(r);}
 const cap=document.createElement('figcaption'),bar=document.createElement('div');bar.className='vx-bar';
 const mk=(t,f)=>{const b=document.createElement('button');b.type='button';b.textContent=t;b.onclick=f;bar.append(b);return b;};
 let i=0,tm=null;
 const draw=()=>{const fr=F[i],nw=new Set(fr.n);for(let y=0;y<H;y++)for(let x=0;x<10;x++){const k=fr.b[y][x],r=R[y*10+x];
   r.setAttribute('fill',k==='-'?'var(--bg-sunken)':COL[k]);r.setAttribute('opacity',fr.f.includes(y)&&!nw.has(y*10+x)?.55:1);
   r.setAttribute('stroke',nw.has(y*10+x)?'var(--ink)':'none');}
  cap.textContent=fr.c;};
 const stop=()=>{clearTimeout(tm);tm=null;pl.textContent=T.play;};
 const tick=()=>{if(i>=F.length-1){stop();return;}i++;draw();tm=setTimeout(tick,F[i].f.length?900:600);};
 mk(T.prev,()=>{stop();i=Math.max(0,i-1);draw();});
 const pl=mk(T.play,()=>{if(tm){stop();return;}if(i>=F.length-1)i=0;draw();pl.textContent=T.pause;tm=setTimeout(tick,600);});
 mk(T.next,()=>{stop();i=Math.min(F.length-1,i+1);draw();});
 fig.append(svg,bar,cap);draw();}})();
"""


def exact_caption(fr, PR, m):
    if fr["k"] != "step":
        return PR["x_frame"][fr["k"]]
    tags = [PR["x_step"].format(n=fr["i"], m=m, p=fr["p"], held=PR["x_held"] if fr["held"] else "")]
    if fr["spin"]:
        tags.append(PR["x_tag_tss"])
    if fr["lines"] == 4:
        tags.append(PR["x_tag_tetris"])
    if fr["lines"]:
        tags.append(PR["x_clear"].format(n=fr["lines"]))
    return " · ".join(tags)


def _group_blocks(gs, idp, item, mine, after, h, n, t, esc, PR):
    """One <details> per group: its count, its example deal and a step player of its replayed worked play."""
    from pipeline.route_page import pct_span
    out, titles = [], set()
    for i, g in enumerate(gs):
        frames = exact_frames(after, h, g)
        m = len(g["plan"])
        for fr in frames:
            fr["c"] = exact_caption(fr, PR, m)
            for key in ("k", "i", "p", "held", "lines", "spin"):
                fr.pop(key, None)
        pm = per_mille(Fraction(g["streams"], n))
        cols = sorted({c % W for c in g["tss"]})
        xy = [(c % W, c // W) for c in g["tss"]]
        cx, cy = [c for c in xy if sum((c[0] + dx, c[1] + dy) in xy for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) == 3][0]
        nub = [(x - cx, y - cy) for x, y in xy if (x, y) != (cx, cy) and (2 * cx - x, 2 * cy - y) not in xy][0]
        point = PR["g_point"][{(0, 1): "up", (0, -1): "down", (-1, 0): "left", (1, 0): "right"}[nub]]
        rows = sorted({y for _x, y in xy})
        title = item.format(i=i + 1, a=cols[0] + 1, b=cols[-1] + 1, r1=rows[0] + 1, r2=rows[-1] + 1, point=point,
                            q=g.get("tetris_col", -1) + 1, after=g["tss_after"], k=g["streams"], n=n, pct="{pct}")
        place = title.split("·")[0].split("：", 1)[1]
        _need(place not in titles, f"two groups read the same: {place}")
        titles.add(place)
        mark = f' <b>{esc(PR["g_mine"])}</b>' if i == mine else ""
        f = json.dumps(frames, ensure_ascii=False, separators=(",", ":"))
        out.append(f'  <details class="vx-group" id="{idp}-{i + 1}"{" open" if i == mine else ""}><summary>'
                   f'{esc(title).format(pct=pct_span(pm, g["streams"], n))}{mark}</summary>'
                   f'<p class="vx-deal">{esc(PR["g_deal"].format(d=g["deal"]))}</p>'
                   f'<figure class="vx-anim" data-frames="{esc(f)}" data-t="{esc(t)}"></figure></details>')
    return out


def exact_lines(site, v, boards, esc, repo, PR, kind):
    """The exact counts, every group, and one animated worked play per group."""
    from pipeline.route_page import pct_span
    art = exact_load(repo, site.p.video_exact, boards, kind)
    n = art["streams"]
    after = dict(boards)[f"after_{kind}"]
    # the video's own group: its later TSS and Tetris, in the frame after the first spin
    vt = vq = None
    cleared = 0
    grid = rows_to_grid(v["start_rows"])
    grid = lock(grid, "t", [tuple(c) for c in first_spin(v)[1]["cells"]], first_spin(v)[1]["lines"], "spin")
    for p in v["placements"]:
        cells = [tuple(c) for c in p["cells"]]
        if p.get("spin") == "tss" and vt is None:
            vt = (sorted(x + W * y for x, y in cells), cleared)
        if p["lines"] == 4 and vq is None:
            vq = cells[0][0]
        grid = lock(grid, p["piece"], cells, p["lines"], "video")
        cleared += p["lines"]
    out = [f'  <h3 id="video-exact"><a class="scp-self" href="#video-exact">{esc(PR["x_heading"])}</a></h3>',
           f'  <p>{esc(PR["x_intro"].format(n=n))}</p>', "  <ul>"]
    for k in ("pc", "tss", "route"):
        pm = per_mille(Fraction(art[k], n))
        out.append(f'    <li>{esc(PR["x_" + k]).format(n=n, k=art[k], pct=pct_span(pm, art[k], n))}</li>')
    out.append("  </ul>")
    out.append(f'  <p>{esc(PR["x_note"])}</p>')
    gs = art["groups"]
    mine = [i for i, g in enumerate(gs) if (sorted(g["tss"]), g["tss_after"]) == vt and g["tetris_col"] == vq]
    _need(len(mine) == 1, f"{len(mine)} groups are the video's own (TSS {vt}, Tetris column {vq})")
    out.append(f'  <h3 id="video-groups"><a class="scp-self" href="#video-groups">{esc(PR["g_heading"].format(g=len(gs)))}</a></h3>')
    out.append(f'  <p>{esc(PR["g_intro"].format(g=len(gs), route=art["route"]))}</p>')
    t = json.dumps({k: PR["x_btn"][k] for k in ("play", "pause", "prev", "next")}, ensure_ascii=False)
    out += _group_blocks(gs, "video-group", PR["g_item"], mine[0], after, art["h"], n, t, esc, PR)
    ts = art["tss_groups"]
    tmine = [i for i, g in enumerate(ts) if (sorted(g["tss"]), g["tss_after"]) == vt]
    _need(len(tmine) == 1, f"{len(tmine)} TSS places are the video's own")
    out.append(f'  <h3 id="video-tss"><a class="scp-self" href="#video-tss">{esc(PR["s_heading"].format(g=len(ts)))}</a></h3>')
    out.append(f'  <p>{esc(PR["s_intro"].format(g=len(ts), tss=art["tss"]))}</p>')
    out += _group_blocks(ts, "video-tss", PR["s_item"], tmine[0], after, art["h"], n, t, esc, PR)
    out.append(f'  <p>{esc(PR["g_note"])}</p>')
    out.append('  <style>#video .vx-bar { display: flex; gap: 6px; margin: 6px 0; } '
               '#video .vx-bar button { font: inherit; padding: 4px 12px; border-radius: 6px; border: 1px solid var(--muted); '
               'background: transparent; color: inherit; } #video details.vx-group { margin: 6px 0; } '
               '#video .vx-deal { font-family: ui-monospace, monospace; }</style>')
    out.append(f'  <script type="application/json" id="vx-col">{json.dumps(EXACT_COL)}</script><script>{EXACT_JS}</script>')
    return out


def selftest():
    """Mutants of the stick spin video and its exact artefact: each must be refused by replay / exact_load /
    exact_frames. (山岳積み2号's video is guarded by its page renders byte for byte.)"""
    import copy
    import tempfile
    from pipeline.stickspin_page import STICKSPIN_SITE as P
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(repo, P.routes_rel), encoding="utf-8") as f:
        by_id = {n["id"]: n for n in json.load(f)["nodes"]}
    v = load(repo, P.video_example)
    boards = replay(v, by_id)
    kind = first_spin(v)[0]
    art = exact_load(repo, P.video_exact, boards, kind)
    after = dict(boards)[f"after_{kind}"]
    for g in art["groups"]:
        exact_frames(after, art["h"], g)

    def refused(name, fn):
        try:
            fn()
        except SystemExit:
            print(f"  ok  {name}")
            return 0
        print(f"  SURVIVED  {name}")
        return 1

    def with_art(a2):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "analysis"))
            for rel in a2["md5"]:
                os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
                with open(os.path.join(repo, rel), "rb") as s, open(os.path.join(d, rel), "wb") as t:
                    t.write(s.read())
            with open(os.path.join(d, P.video_exact), "w") as f:
                json.dump(a2, f)
            exact_load(d, P.video_exact, boards, kind)

    bad = 0
    g0 = art["groups"][0]
    for name, mut in (
        ("an example cell moved", lambda g: g["plan"][0][1].__setitem__(0, g["plan"][0][1][0] + 1)),
        ("an example piece letter changed", lambda g: g["plan"][0].__setitem__(0, "Z" if g["plan"][0][0] != "Z" else "S")),
        ("an example's hold flag flipped", lambda g: g["plan"][0].__setitem__(2, not g["plan"][0][2])),
        ("an example's TSS flag dropped", lambda g: [st.__setitem__(4, False) for st in g["plan"]]),
        ("an example's group label moved", lambda g: g.__setitem__("tetris_col", (g["tetris_col"] + 1) % W)),
        ("an example's TSS cells relabelled", lambda g: g.__setitem__("tss_after", g["tss_after"] + 1)),
        ("an example's last step dropped", lambda g: g["plan"].pop()),
        ("an example's deal changed", lambda g: g.__setitem__("deal", g["deal"][1:] + g["deal"][0])),
    ):
        g = copy.deepcopy(g0)
        mut(g)
        bad += refused(name, lambda: exact_frames(after, art["h"], g))
    for name, mut in (
        ("the artefact on another board", lambda a: a.__setitem__("rows", "911,911,515,3")),
        ("route above tss", lambda a: a.__setitem__("route", a["tss"] + 1)),
        ("a partial run", lambda a: a.__setitem__("streams", a["streams"] - 1)),
        ("stale code hash", lambda a: a["md5"].__setitem__(next(iter(a["md5"])), "0" * 32)),
        ("a run with 180", lambda a: a.__setitem__("no180", False)),
    ):
        a2 = copy.deepcopy(art)
        mut(a2)
        bad += refused(name, lambda: with_art(a2))
    v2 = copy.deepcopy(v)
    v2["placements"][4]["cells"] = [[3, 3], [4, 3], [5, 3], [4, 2]]
    bad += refused("the video's second TSS moved", lambda: replay(v2, by_id))
    if bad:
        raise SystemExit(f"route_video selftest: {bad} mutant(s) survived")
    print("ok  route_video selftest: every mutant refused")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        raise SystemExit("usage: python3 -m pipeline.route_video --selftest")
