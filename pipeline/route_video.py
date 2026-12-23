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
