"""影片實戰例子 on a route page: one game read off a video, replayed by rule and drawn beside the route.

A route page may name a video file (`RouteSiteProfile.video_example`, a path under the repo). The file
holds a board read off a video just before the route's TST, the TST, and every placement after it to a
Perfect Clear. This module checks the read against the route and the rules, and renders the section:

* the start board equals the route's bag-2 node by occupancy (its `U` cells read empty), and its
  bag-1 cells are, letter for letter, a board of the T-placed ranking (`analysis/tst-openers-tp-no180.json`)
  with the named piece held; that board lists a shape whose names carry the bag-2 node and whose
  TST cells are the node's `U` cells;
* the TST fills the `U` cells, clears the stated rows and leaves the route's after board;
* every later placement is a whole tetromino of its letter, on empty cells, resting on the floor or a
  filled cell, clearing the stated rows; a `spin: tsd` placement is a T with three corners filled and
  both corners on its nub side filled; the last leaves the board empty.

Whether each placement can be REACHED from spawn is not checked, and the section says so. The video
is not corpus data: it is in no count, window or agreement set. The figures printed beside it are read
off the ranking artefact at render time, never typed here or in the prose.
"""

import json
import os
from fractions import Fraction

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


def _route_occ(rows):
    g = rows_to_grid([r.replace("U", "-") for r in rows])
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


def replay(v, by_id):
    """Check the read; returns the boards to draw: [(label key, rows top->bottom)]."""
    node, after = by_id[v["bag2_node"]], by_id[v["after_node"]]
    grid = rows_to_grid(v["start_rows"])
    _need(_occ(grid) == _route_occ(node["rows"]),
          f"the video's board before the TST is not {v['bag2_node']} by occupancy")
    u = _route_u(node["rows"])
    _need(sorted(map(tuple, v["tst"]["cells"])) == u, f"the TST cells are not {v['bag2_node']}'s U cells {u}")
    _need(t_spin_full(grid, v["tst"]["cells"]), "the TST's T does not have its corners filled")
    height = max(len(node["rows"]) - 1, len(v["start_rows"]))
    boards = [("before_tst", grid_to_rows(grid, height))]
    grid = lock(grid, "t", [tuple(c) for c in v["tst"]["cells"]], v["tst"]["lines"], "TST")
    _need(_occ(grid) == _route_occ(after["rows"]), f"the board after the TST is not {v['after_node']} by occupancy")
    boards.append(("after_tst", grid_to_rows(grid, height)))
    ps = v["placements"]
    _need(ps and ps[-1].get("pc") is True and sum(1 for p in ps if p.get("pc")) == 1,
          "the last placement, and only it, must be the Perfect Clear")
    for n, p in enumerate(ps, 1):
        cells = [tuple(c) for c in p["cells"]]
        if p.get("spin") == "tsd":
            _need(p["piece"] == "t" and p["lines"] == 2 and t_spin_full(grid, cells), f"placement {n} is not a full TSD")
            boards.append(("before_tsd", grid_to_rows(grid, height)))
        if p.get("pc"):
            boards.append(("before_pc", grid_to_rows(grid, height)))
        grid = lock(grid, p["piece"], cells, p["lines"], f"placement {n}")
        if p.get("spin") == "tsd":
            boards.append(("after_tsd", grid_to_rows(grid, height)))
    _need(not grid, "the board is not empty after the last placement")
    return boards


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


def section(site, routes, by_id, board_svg, esc, repo):
    """The section's HTML lines."""
    v = load(repo, site.p.video_example)
    PR = site.PROSE["video"]
    boards = replay(v, by_id)
    r = rates(repo, v, by_id)
    src = v["source"]
    out = [f'  <section class="scp-sec" id="video"><h2>{esc(PR["heading"])}</h2>',
           f'  <p>{esc(PR["source"].format(game=src["game"], seconds=int(src["duration_s"])))}</p>',
           f'  <p>{esc(PR["read"])}</p>',
           f'  <p>{esc(PR["quarantine"])}</p>',
           '  <div class="scp-grid">']
    for key, rows in boards:
        out.append(f'    <figure class="scp-node">{board_svg(rows, PR["boards"][key])}'
                   f'<figcaption>{esc(PR["boards"][key])}</figcaption></figure>')
    out.append(f'    <figure class="scp-node"><figcaption>{esc(PR["pc_done"])}</figcaption></figure>')
    out.append("  </div>")
    out.append(f'  <h3>{esc(PR["rates_heading"])}</h3>')
    link = f'<a href="tst-openers.html#c{esc(r["rep"])}">{esc(PR["rates_link"])}</a>'
    out.append("  <p>" + esc(PR["rates_board"]).format(link=link) + "</p>")
    out.append("  <ul>")
    out.append(f'    <li>{esc(PR["rate_built"].format(n2=r["n2"], n=r["built_n"], pm=per_mille(Fraction(r["built_n"], r["n2"]))))}</li>')
    out.append(f'    <li>{esc(PR["rate_shape"].format(n2=r["n2"], n=r["shape_n"], pm=per_mille(Fraction(r["shape_n"], r["n2"]))))}</li>')
    out.append(f'    <li>{esc(PR["rate_pc3"].format(bag=r["bag"], n=r["p5"], pm=per_mille(Fraction(r["p5"], r["bag"]))))}</li>')
    out.append("  </ul>")
    out.append(f'  <p>{esc(PR["rate_not"])}</p>')
    out.append("  </section>")
    return out
