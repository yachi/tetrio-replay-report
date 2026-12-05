"""docs/pc6-openers.html: every bag-1 board of the opener database at most six rows tall, ranked by how often bags 2 and
3 clear all six rows, and by the attack that Perfect Clear sends under TETR.IO's rules.

The figures are read off analysis/pc6-openers.json (schema pc6-openers/1, built by pipeline/sim/emit-pc6.py from the
pc6-rs shards of .github/workflows/pc6.yml). Per board and per bag-1 soft-drop budget (`inf`, `0`) the artefact holds
`pair_<bk>` = [n, sum] (n = bag-1 orders x continuations that clear, the better hand per bag-1 order; sum = their attack),
`single_<bk>` the same for the board alone, and `pair_built_<bk>` the bag-1 orders either hand builds. D = 5040 x 211680.

  joint      = n / D                      全清率
  E[attack]  = sum / D                    期望攻擊 (a game with no PC counts zero)
  E[atk|PC]  = sum / n                    全清時攻擊
  PC | built = n / (pair_built x 211680)  砌到後全清
  built      = pair_built / 5040          砌到

Constructed and quarantined like the TST pages: nobody played these boards, no claim id, no badge, in no count. Every
figure is computed here and the audit recomputes each one from the `data-*` attributes of its row; the prose carries no
figure (冇第二份) and no simplified glyph. The search is clairvoyant (solution-finder's `percent`), so every figure is an
upper bound, which the method section says.

  python3 -m pipeline.pc6_page --selftest
  python3 -m pipeline.pc6_page --out-dir <dir>
"""
import importlib.util
import json
import math
import os
import re
import sys
from fractions import Fraction

from pipeline import tst_openers_page as OP
from pipeline import tst_openers_tp_page as T
from pipeline.claims.build_claims import SIMPLIFIED

HERE = os.path.dirname(os.path.abspath(__file__))
PROSE_PATH = os.path.join(HERE, "pc6_prose.json")
ARTEFACT = os.path.join("analysis", "pc6-openers.json")
EX_ARTEFACT = os.path.join("analysis", "pc6-openers-examples.json")
EX_SCHEMA = "pc6-openers-examples/1"
ST_ARTEFACT = os.path.join("analysis", "pc6-openers-setups.json")
ST_SCHEMA = "pc6-openers-setups/1"
JS_PATH = os.path.join(HERE, "pc6_page.js")
PAGE = "pc6-openers.html"
PREFIX = "pc6-openers"
SCHEMA = "pc6-openers/1"
BUDGETS = ("inf", "0")
TOP_ATK = 10
# Tokens in the prose that carry a digit and are no figure: a rotation's name, the game's, a file name.
NAME_TOKENS = ("Gemini 4 Neon", "180", "TETR.IO", "pc6-openers.json", "cs/0210020", "eight04")
_esc = OP._esc


def _need(ok, msg):
    if not ok:
        raise SystemExit(f"pc6_page: {msg}")


def load_prose():
    with open(PROSE_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_artefact(repo=T.REPO):
    path = os.environ.get("PC6_ARTEFACT") or os.path.join(repo, ARTEFACT)
    with open(path, encoding="utf-8") as f:
        art = json.load(f)
    _need(art.get("schema") == SCHEMA, f"{path}: schema {art.get('schema')!r}, expected {SCHEMA}")
    _need(art.get("constructed") is True and art.get("report_eligible") is False, "artefact is not marked constructed")
    return art


def load_examples(art, repo=T.REPO):
    """analysis/pc6-openers-examples.json: one worked bag-2 + PC example per target, built against this pc6-openers.json."""
    path = os.environ.get("PC6_EXAMPLES") or os.path.join(repo, EX_ARTEFACT)
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    _need(doc.get("schema") == EX_SCHEMA, f"{path}: schema {doc.get('schema')!r}, expected {EX_SCHEMA}")
    _need(doc.get("constructed") is True and doc.get("report_eligible") is False, "examples artefact is not marked constructed")
    apath = os.environ.get("PC6_ARTEFACT") or os.path.join(repo, ARTEFACT)
    _need(doc["md5"]["pc6-openers.json"] == _md5(apath), "examples artefact is stale: pc6-openers.json moved")
    return doc


def load_setups(art, repo=T.REPO):
    """analysis/pc6-openers-setups.json: per board with a PC, the bag-2 end shapes covering most PC deals, built against
    this pc6-openers.json."""
    path = os.environ.get("PC6_SETUPS") or os.path.join(repo, ST_ARTEFACT)
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    _need(doc.get("schema") == ST_SCHEMA, f"{path}: schema {doc.get('schema')!r}, expected {ST_SCHEMA}")
    _need(doc.get("constructed") is True and doc.get("report_eligible") is False, "setups artefact is not marked constructed")
    _need(doc.get("den") == SUF_N, "setups artefact denominator is not 5040 x 42")
    apath = os.environ.get("PC6_ARTEFACT") or os.path.join(repo, ARTEFACT)
    _need(doc["md5"]["pc6-openers.json"] == _md5(apath), "setups artefact is stale: pc6-openers.json moved")
    return doc


_STM = None


def _st_emitter():
    global _STM
    if _STM is None:
        spec = importlib.util.spec_from_file_location("emit_pc6_setups", os.path.join(HERE, "sim", "emit-pc6-setups.py"))
        _STM = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_STM)
    return _STM


def _md5(p):
    import hashlib
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


_EXM = None


def _ex_emitter():
    global _EXM
    if _EXM is None:
        spec = importlib.util.spec_from_file_location("emit_pc6_examples", os.path.join(HERE, "sim", "emit-pc6-examples.py"))
        _EXM = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_EXM)
    return _EXM


def board_ids(art):
    """A board's name in the examples artefact: `b` + its index in the pc6-openers artefact."""
    return {b["key"]: f"b{i}" for i, b in enumerate(art["boards"])}


def _emitter():
    spec = importlib.util.spec_from_file_location("emit_pc6", os.path.join(HERE, "sim", "emit-pc6.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def dens(art):
    d = art["denominator"]
    return d["bag1_orders"], d["suffixes"]


# ------------------------------------------------------------------ figures

def num2(v):
    """A non-negative Fraction FLOORED to two decimals (約 means at least this much)."""
    n = math.floor(Fraction(v) * 100)
    return f"{n // 100}.{n % 100:02d}"


def figures(b, bk, art):
    """The row's figures at budget `bk`, as exact Fractions (None where the denominator is zero)."""
    B1, SUF = dens(art)
    D = B1 * SUF
    n, s = b[f"pair_{bk}"]
    sn = b[f"single_{bk}"][0]
    built = b[f"pair_built_{bk}"]
    return {
        "built": Fraction(built, B1),
        "joint": Fraction(n, D),
        "pcb": Fraction(n, built * SUF) if built else None,
        "eatk": Fraction(s, D),
        "apc": Fraction(s, n) if n else None,
        "single": Fraction(sn, D),
    }


def strings(f):
    return {"built": OP.pct(f["built"]), "joint": OP.pct(f["joint"]),
            "pcb": "–" if f["pcb"] is None else OP.pct(f["pcb"]),
            "eatk": num2(f["eatk"]), "apc": "–" if f["apc"] is None else num2(f["apc"]),
            "single": OP.pct(f["single"])}


def pairs(art):
    """One entry per mirror pair: (representative board, partner board or None for a self-mirror)."""
    by = {b["key"]: b for b in art["boards"]}
    seen, out = set(), []
    for b in art["boards"]:
        if b["key"] in seen:
            continue
        m = by.get(b["mirror"])
        _need(m is not None, f"{b['key']}: its mirror {b['mirror']} is not in the artefact")
        seen |= {b["key"], m["key"]}
        if m["key"] == b["key"]:
            out.append((b, None))
            continue
        for bk in BUDGETS:
            _need(b[f"pair_{bk}"] == m[f"pair_{bk}"] and b[f"pair_built_{bk}"] == m[f"pair_built_{bk}"],
                  f"{b['key']}: pair figures differ from its mirror's at {bk}")
        rep, other = sorted((b, m), key=lambda x: (-x["single_inf"][0], x["key"]))
        out.append((rep, other))
    return out


def ranked(art, bk, by="joint"):
    """[(rank, rep, partner)] of the pairs with a positive count at `bk`, competition ranks by n (then sum, key)."""
    P = [(r, o) for r, o in pairs(art) if r[f"pair_{bk}"][0] > 0]
    if by == "joint":
        P.sort(key=lambda x: (-x[0][f"pair_{bk}"][0], -x[0][f"pair_{bk}"][1], x[0]["key"]))
        val = lambda x: x[0][f"pair_{bk}"][0]
    else:
        P.sort(key=lambda x: (-x[0][f"pair_{bk}"][1], -x[0][f"pair_{bk}"][0], x[0]["key"]))
        val = lambda x: x[0][f"pair_{bk}"][1]
    out = []
    for i, x in enumerate(P):
        rank = 1 + sum(1 for y in P if val(y) > val(x))
        out.append((rank, x[0], x[1]))
    return out


def zero_pairs(art):
    return [(r, o) for r, o in pairs(art) if r["pair_inf"][0] == 0]


# ------------------------------------------------------------------ names and pictures

NAME_RE = re.compile(r"(.+?) \{(.*?)\}$")


def names(b, o):
    """The opener names of a pair (both hands' database pages), English（JP） where the JP name is given."""
    out = []
    for x in (b, o) if o else (b,):
        for raw in x["names"]:
            for part in raw.rsplit("|", 1)[0].split(" / "):
                m = NAME_RE.match(part.strip())
                en, jp = (part.strip(), "none")
                if m:
                    en = m.group(1)
                    for kv in m.group(2).split(", "):
                        k, _, v = kv.partition(":")
                        if k.strip() == "JP":
                            jp = v.strip()
                s = en if jp.strip().lower() in ("", "none") else f"{en}（{jp}）"
                if s not in out:
                    out.append(s)
    return out


def cells_of(key):
    cs, hold = key.split("|")
    return [(int(c) % 10, int(c) // 10) for c in cs.split(",")], hold


_EM = None


def picture(b, cs=11, exb=None):
    """The board drawn with one tiling whose pieces leave out the held kind: the example's bag-1 build when there is one
    (a tiling the bag-1 search builds), else the first tiling."""
    if exb and exb.get("b1"):
        col = {(c % 10, c // 10): p["kind"] for p in exb["b1"] for c in p["cells"]}
        _need(sorted(col) == sorted(cells_of(b["key"])[0]), f"{b['key']}: the example's bag-1 build is another board")
        return T.svg2(col, max(4, max(y for _x, y in col) + 1), cs)
    global _EM
    _EM = _EM or _emitter()
    cells, hold = cells_of(b["key"])
    want = set("IJLOSZT") - ({hold} if hold != "." else set())
    tl = [t for t in _EM.tilings(cells) if {k for k, _ in t} == want]
    _need(tl, f"{b['key']}: no tiling leaves out {hold}")
    col = {}
    for k, ids in sorted(tl)[0]:
        for c in ids:
            col[(c % 10, c // 10)] = k
    H = max(4, max(y for _x, y in col) + 1)
    return T.svg2(col, H, cs)


def _hold(b, P):
    h = cells_of(b["key"])[1]
    return P["hold_none"] if h == "." else P["hold"].format(k=h)


# ------------------------------------------------------------------ worked examples and the attack histogram

SUF_N = 211680


def pc_state(b):
    """The hand state the histogram is drawn for: f0 (hold free after bag 1), else f1 when f0 has no PC."""
    f0 = b["pc"].get("f0") or {}
    if f0.get("n"):
        return "f0", f0
    f1 = b["pc"].get("f1") or {}
    return ("f1", f1) if f1.get("n") else (None, None)


def hist_svg(h, W=8, H=56, label=""):
    """The attack histogram: one bar per attack value, height by count, each bar's count in data-n."""
    lo = next(i for i, v in enumerate(h) if v)
    top = max(h)
    xs = list(range(lo, len(h)))
    w = len(xs) * W + 2
    r = [f'<svg class="p6-h" width="{w}" height="{H + 14}" viewBox="0 0 {w} {H + 14}" role="img" aria-label="{_esc(label)}">']
    for j, a in enumerate(xs):
        v = h[a]
        bh = 0 if not v else max(1, round(v * H / top))
        r.append(f'<rect data-a="{a}" data-n="{v}" x="{1 + j * W}" y="{H - bh}" width="{W - 1}" height="{bh}" fill="#7c8cff"/>')
    marks = [a for a in xs if a == lo or a == len(h) - 1 or a % 5 == 0]
    for a in list(marks):  # drop a multiple of five that would sit on an end label
        if a % 5 == 0 and a not in (lo, len(h) - 1) and any(abs(a - e) * W < 14 for e in (lo, len(h) - 1)):
            marks.remove(a)
    for j, a in enumerate(xs):
        if a in marks:
            r.append(f'<text x="{1 + j * W + W / 2}" y="{H + 11}" font-size="9" text-anchor="middle" fill="currentColor">{a}</text>')
    r.append("</svg>")
    return "".join(r)


def ex_block(b, bid, exb, P, stb=None):
    st, f = pc_state(b)
    if st is None:
        return ""
    rate = OP.pct(Fraction(f["n"], SUF_N))
    tabs = []
    for i, e in enumerate(exb["ex"]):
        lab = P["ex_" + e["pick"]]
        if e.get("missed"):
            tabs.append(f'<button type="button" disabled data-i="{i}" title="{_esc(P["ex_missed"])}">{_esc(lab)} · {e["target"]}</button>')
        else:
            tabs.append(f'<button type="button" aria-pressed="false" data-i="{i}">{_esc(lab)} · {e["atk"]}</button>')
    f1 = b["pc"].get("f1") or {}
    rate1 = ""
    if st == "f0" and f1.get("n") and any(e.get("f") == 1 for e in exb["ex"]):
        r1 = OP.pct(Fraction(f1["n"], SUF_N))
        rate1 = f'<div class="sm">{_esc(P["hist_f1"])} <b data-rate1="{r1}">{r1}</b></div>'
    missed = f'<p class="sm muted">{_esc(P["ex_missed"])}</p>' if any(e.get("missed") for e in exb["ex"]) else ""
    return (f'<details class="p6-ex" data-ex="{bid}"><summary>{_esc(P["sum_pc"])} <b data-rate="{rate}">{rate}</b> · '
            f'{_esc(P["ex_sum"])}</summary>'
            f'<div class="p6-exb"><div class="p6-hw"><div class="sm">{_esc(P["hist_" + st])} '
            f'<b data-rate="{rate}">{rate}</b></div>{rate1}<div class="sm muted">{_esc(P["hist_title"])}</div>'
            f'{hist_svg(f["hist"], label=P["hist_title"])}</div>'
            f'<div class="p6-tabs">{"".join(tabs)}</div>{missed}{st_block(stb, len(exb["ex"]), P) if stb else ""}'
            f'<div class="p6-pl"></div>'
            f'<p class="sm muted">{_esc(P["ex_note"])}</p></div></details>')


def shape_cells(exb, st):
    """The board after bag 2, coloured: bag 1, then the worked deal's bag-2 placements (d < 7), full rows cleared as they
    fill. Its occupancy must be the shape the artefact names."""
    rows = [dict() for _ in range(6)]
    for p in exb["b1"]:
        for c in p["cells"]:
            rows[c // 10][c % 10] = p["kind"]
    for x in st["steps"][:7]:
        if x["act"] == "h":
            continue
        for c in x["cells"]:
            rows[c // 10][c % 10] = x["kind"]
        if x["lines"]:
            rows = [r for r in rows if len(r) < 10]
            rows += [dict() for _ in range(6 - len(rows))]
    rows = rows[:st["h"]]
    occ = [sum(1 << x for x in r) for r in rows]
    while occ and occ[-1] == 0:
        occ.pop()
    _need(occ == st["rows"], f"shape picture {occ} is not the artefact's shape {st['rows']}")
    return {(x, y): k for y, r in enumerate(rows) for x, k in r.items()}, len(rows)


def setup_figs(stb):
    """Per shape: its own coverage, the cumulative coverage of the picks so far (both over the 5040 x 42 deals), and the
    cumulative share of the board's PC deals."""
    out, cum = [], 0
    for s in stb["setups"]:
        cum += s["gain"]
        out.append((OP.pct(Fraction(s["cov"], SUF_N)), OP.pct(Fraction(cum, SUF_N)), OP.pct(Fraction(cum, stb["total"]))))
    return out


def st_block(stb, n0, P):
    """The bag-2 end shapes: one picture and three figures each, and a button that plays its worked deal (island ex index
    n0 + k)."""
    items = []
    for k, (s, (cov, cum, share)) in enumerate(zip(stb["setups"], setup_figs(stb))):
        col, H = shape_cells(stb, s)
        hold = P["hold_none"] if not s["hold"] else P["hold"].format(k=s["hold"])
        items.append(f'<div class="p6-st1" data-st="{k}">{T.svg2(col, max(H, 1), 9)}<div class="sm">'
                     f'{_esc(P["st_cov"])} <b data-cov="{cov}">{cov}</b> · {_esc(P["st_cum"])} <b data-cum="{cum}">{cum}</b> · '
                     f'{_esc(P["st_share"])} <b data-share="{share}">{share}</b><div class="muted">{_esc(hold)}</div>'
                     f'<div class="p6-tabs"><button type="button" aria-pressed="false" data-i="{n0 + k}">'
                     f'{_esc(P["st_play"])} · {s["atk"]}</button></div></div></div>')
    return (f'<div class="p6-sts" data-sts="{len(stb["setups"])}"><div class="sm"><b>{_esc(P["st_title"])}</b></div>'
            f'<p class="sm muted">{_esc(P["st_note"])}</p><div class="p6-stl">{"".join(items)}</div></div>')


def island(art, exdoc, stdoc=None):
    """The JSON island the stepper reads: per representative board with examples, its hold, bag-1 build and steps."""
    ids = board_ids(art)
    out = {}
    for _rk, b, _o in ranked(art, "inf"):
        bid = ids[b["key"]]
        exb = exdoc["boards"].get(bid)
        if not exb or pc_state(b)[0] is None:
            continue
        ex = []
        for e in exb["ex"]:
            if e.get("missed"):
                ex.append({"p": e["pick"], "t": e["target"], "m": 1})
            else:
                ex.append({"p": e["pick"], "f": e["f"], "t": e["target"], "s": e["seq"], "a": e["atk"],
                           "st": [[x["deal"], x["act"], x["kind"], x["cells"], x["lines"], x["spin"], x["atk"]] for x in e["steps"]]})
        stb = (stdoc or {"boards": {}})["boards"].get(bid)
        for s in (stb or {"setups": []})["setups"]:
            ex.append({"p": "st", "f": 0, "t": s["atk"], "s": s["seq"], "a": s["atk"],
                       "st": [[x["deal"], x["act"], x["kind"], x["cells"], x["lines"], x["spin"], x["atk"]] for x in s["steps"]]})
        out[bid] = {"h": exb["hold"], "b1": [[p["kind"], p["cells"]] for p in exb["b1"]], "ex": ex}
    return out


ISLAND_RE = re.compile(r'<script type="application/json" id="p6-ex">(.*?)</script>', re.S)
JS_KEYS = ("hud_hold", "hud_seq", "hud_atk", "step_b1", "step_hold", "step_swap", "step_place", "step_clear",
           "spin_full", "spin_mini", "step_pc", "lines", "nav_first", "nav_prev", "nav_next", "nav_last",
           "bag2", "bag3", "nav_first_l", "nav_prev_l", "nav_next_l", "nav_last_l", "board_l")


def _island_text(art, exdoc, P, stdoc=None):
    d = {"col": OP.COL, "t": {k: P[k] for k in JS_KEYS}, "b": island(art, exdoc, stdoc)}
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")


# ------------------------------------------------------------------ page

CSS = """
.p6-t{border-collapse:collapse;width:100%;margin:.6em 0 1.2em}
.p6-t th,.p6-t td{border-bottom:1px solid var(--grid,#ccc);padding:.35em .4em;vertical-align:top;text-align:left}
.p6-t td.num{white-space:nowrap;text-align:right}
.p6-b{display:flex;gap:.5em;align-items:flex-start}
.p6-b svg{flex:none}
.p6-src li{margin:.3em 0}
.p6-by{font-size:.9em;opacity:.8}
.p6-z{display:flex;flex-wrap:wrap;gap:.6em}
.p6-w{overflow-x:auto;max-width:100%}
.p6-ex{margin-top:.4em}.p6-ex summary{cursor:pointer;color:var(--link,#2b6cb0);font-size:.9em}
.p6-exb{display:flex;flex-direction:column;gap:.5em;margin:.5em 0}
.p6-tabs{display:flex;flex-wrap:wrap;gap:.3em}.p6-tabs button{font:inherit;font-size:.85em;padding:.2em .6em;border-radius:6px;border:1px solid var(--grid,#ccc);background:none;color:inherit;cursor:pointer}
.p6-tabs button[aria-pressed=true]{background:#7c8cff;color:#fff;border-color:#7c8cff}.p6-tabs button:disabled{opacity:.45;cursor:default}
.p6-pl{display:flex;flex-direction:column;gap:.35em}.p6-hud{display:flex;flex-wrap:wrap;gap:.8em;font-size:.85em;align-items:center}
.p6-seq span{display:inline-block;width:1.1em;text-align:center;border-radius:3px;font-weight:600}.p6-seq span.cur{outline:2px solid currentColor}
.p6-seq span.done{opacity:.55}.p6-seq span.un{opacity:.4;text-decoration:line-through}.p6-seq span.sep{width:.6em;opacity:.6}
.p6-nav button{font:inherit;min-width:2.6em;min-height:2.4em;padding:.15em .55em;margin-right:.3em}
.p6-cap{font-size:.9em;min-height:1.3em}
.p6-sts{border-top:1px solid var(--grid,#ccc);padding-top:.4em}.p6-stl{display:flex;flex-wrap:wrap;gap:.8em}.p6-st1{display:flex;gap:.4em;align-items:flex-start;max-width:17em}.p6-st1 svg{flex:none}.p6-h text{opacity:.7}
h1{overflow-wrap:anywhere}
@media (max-width:620px){.p6-t td:nth-child(n+7),.p6-t th:nth-child(n+7),.p6-t td:nth-child(3),.p6-t th:nth-child(3){display:none}
.p6-b{flex-direction:column}.p6-t{font-size:.9em}.p6-t th,.p6-t td{padding:.3em .25em}}
"""

COLS = ("built", "joint", "pcb", "eatk", "apc", "single")


def row_id(b):
    """The inf table's row id for a board: its cells, so a link from the other tables lands on its picture."""
    return "b" + b["key"].split("|")[0].replace(",", "-") + "h" + b["key"].split("|")[1].replace(".", "n")


def _row(rank, b, o, bk, art, P, pic, exdoc=None, ids=None, stdoc=None):
    s = strings(figures(b, bk, art))
    nm = names(b, o)
    label = " / ".join(_esc(x) for x in nm) if nm else f'<span class="muted">{_esc(P["unnamed"])}</span>'
    mir = P["mirror_self"] if o is None else P["mirror_pair"]
    attrs = " ".join(f'data-{k}="{s[k]}"' for k in COLS)
    rid = f' id="{row_id(b)}"' if pic else ""
    if not pic:
        label = f'<a href="#{row_id(b)}">{label}</a>'
    exb = exdoc["boards"].get(ids[b["key"]]) if pic and exdoc else None
    stb = stdoc["boards"].get(ids[b["key"]]) if exb and stdoc else None
    exh = ex_block(b, ids[b["key"]], exb, P, stb) if exb else ""
    board = (f'<div class="p6-b">{picture(b, exb=exb) if pic else ""}<div><b>{label}</b>'
             f'<div class="sm muted">{_esc(_hold(b, P))} · {_esc(mir)}</div>{exh}</div></div>')
    cells = "".join(f'<td class="num">{s[k]}</td>' for k in COLS)
    return f'<tr data-bk="{bk}" data-key="{b["key"]}" data-rank="{rank}" {attrs}{rid}><td>{rank}</td><td>{board}</td>{cells}</tr>'


def _short_row(rank, b, o, bk, art, P):
    s = strings(figures(b, bk, art))
    nm = names(b, o)
    label = " / ".join(_esc(x) for x in nm) if nm else _esc(P["unnamed"])
    label = f'<a href="#{row_id(b)}">{label}</a>'
    attrs = " ".join(f'data-{k}="{s[k]}"' for k in COLS)
    cells = "".join(f'<td class="num">{s[k]}</td>' for k in ("joint", "eatk", "apc"))
    return (f'<tr data-bk="atk" data-key="{b["key"]}" data-rank="{rank}" {attrs}><td>{rank}</td>'
            f'<td>{label}<div class="sm muted">{_esc(_hold(b, P))}</div></td>{cells}</tr>')


def render(art, P=None, exdoc=None, stdoc=None):
    P = P or load_prose()
    exdoc = exdoc if exdoc is not None else load_examples(art)
    stdoc = stdoc if stdoc is not None else load_setups(art)
    ids = board_ids(art)
    with open(OP.CSS_PATH, encoding="utf-8") as f:
        css = f.read().strip("\n")
    head = "".join(f"<th>{_esc(c)}</th>" for c in P["cols"])
    out = ['<!doctype html><html lang="zh-HK"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
           f"<title>{_esc(P['title'])}</title>", f'<meta name="description" content="{_esc(P["desc"])}">',
           "<style>", css, CSS.strip("\n"), "</style></head><body><main>",
           f'<nav class="sm"><a href="index.html">{_esc(P["back"])}</a></nav>',
           f"<h1>{_esc(P['title'])}</h1>", f'<p class="quar">{P["quarantine"]}</p>',
           f"<p>{_esc(P['intro'])}</p>", f'<p class="muted sm">{_esc(P["figs"])}</p>']
    for bk, h2, note in (("inf", "h2_inf", None), ("0", "h2_sd0", "sd0_note")):
        out.append(f'<h2 id="sd-{bk}">{_esc(P[h2])}</h2>')
        if note:
            out.append(f"<p>{_esc(P[note])}</p>")
        out.append(f'<div class="p6-w"><table class="p6-t"><thead><tr>{head}</tr></thead><tbody>')
        out += [_row(r, b, o, bk, art, P, bk == "inf", exdoc, ids, stdoc) for r, b, o in ranked(art, bk)]
        out.append("</tbody></table></div>")
    short = "".join(f"<th>{_esc(P['cols_short'][i])}</th>" for i in range(len(P["cols_short"])))
    out += [f'<h2 id="atk">{_esc(P["h2_atk"])}</h2>', f"<p>{_esc(P['atk_note'])}</p>",
            f'<div class="p6-w"><table class="p6-t"><thead><tr>{short}</tr></thead><tbody>']
    out += [_short_row(r, b, o, "inf", art, P) for r, b, o in ranked(art, "inf", by="atk")[:TOP_ATK]]
    out.append("</tbody></table></div>")
    Z = zero_pairs(art)
    out += [f'<h2 id="zero">{_esc(P["h2_zero"])}</h2>',
            f'<p data-zero="{len(Z)}">{_esc(P["zero"]).replace("{n}", str(len(Z)))}</p>', '<div class="p6-z">']
    for b, o in Z:
        nm = names(b, o)
        out.append(f'<div class="p6-b" data-zkey="{b["key"]}">{picture(b, 8)}<div class="sm">'
                   f'{_esc(" / ".join(nm)) if nm else _esc(P["unnamed"])}<div class="muted">{_esc(_hold(b, P))}</div></div></div>')
    out.append("</div>")
    out += [f'<h2 id="method">{_esc(P["h2_method"])}</h2>'] + [f"<p>{_esc(t)}</p>" for t in P["method"]]
    out += [f'<h2 id="neon">{_esc(P["h2_neon"])}</h2>', f'<p class="p6-by">{_esc(P["neon_by"])}</p>']
    out += [f"<p>{_esc(t)}</p>" for t in P["neon"]]
    out += [f'<h2 id="src">{_esc(P["h2_src"])}</h2>', f'<p class="muted sm">{_esc(P["src_note"])}</p>', '<ul class="p6-src">']
    out += [f'<li><a href="{_esc(u)}">{_esc(t)}</a>：{_esc(d)}</li>' for t, u, d in P["sources"]]
    with open(JS_PATH, encoding="utf-8") as f:
        js = f.read()
    out += ["</ul>", "</main>", f'<script type="application/json" id="p6-ex">{_island_text(art, exdoc, P, stdoc)}</script>',
            f"<script>{js}</script>", "</body></html>"]
    return "\n".join(out) + "\n"


def _pct_ind(n, d):
    """The audit's own floored percentage (written apart from OP.pct): one decimal from 0.1%, two below, `<0.01%`."""
    if n == 0:
        return "0%"
    t = n * 1000 // d
    if t >= 1:
        return f"{t // 10}.{t % 10}%"
    h = n * 10000 // d
    return f"0.0{h}%" if h else "<0.01%"


def _num_ind(n, d):
    h = n * 100 // d
    return f"{h // 100}.{h % 100:02d}"


def independent(b, bk, art):
    """The row's printed strings, recomputed from the raw integers without `figures`/`strings`."""
    B1, SUF = art["denominator"]["bag1_orders"], art["denominator"]["suffixes"]
    D = B1 * SUF
    n, s = b[f"pair_{bk}"]
    built = b[f"pair_built_{bk}"]
    return {"built": _pct_ind(built, B1), "joint": _pct_ind(n, D),
            "pcb": _pct_ind(n, built * SUF) if built else "–", "eatk": _num_ind(s, D),
            "apc": _num_ind(s, n) if n else "–", "single": _pct_ind(b[f"single_{bk}"][0], D)}


def invariants(art):
    """Facts the counter must satisfy whatever the formulas: counts inside their denominators, the pair at least the
    single hand, budget 0 at most budget inf, and attack only where a Perfect Clear is counted."""
    bad = []
    B1, SUF = art["denominator"]["bag1_orders"], art["denominator"]["suffixes"]
    _need((B1, SUF) == (5040, 5040 * 42), f"denominator {B1} x {SUF}, expected 5040 x 211680")
    for b in art["boards"]:
        for bk in BUDGETS:
            n, s = b[f"pair_{bk}"]
            sn, ss = b[f"single_{bk}"]
            built = b[f"pair_built_{bk}"]
            if not (0 <= sn <= n <= built * SUF and built <= B1):
                bad.append(f"{b['key']} {bk}: counts out of order")
            if (n == 0) != (s == 0) or (sn == 0) != (ss == 0):
                bad.append(f"{b['key']} {bk}: attack without a Perfect Clear, or none with one")
        if b["pair_0"][0] > b["pair_inf"][0] or b["pair_built_0"] > b["pair_built_inf"]:
            bad.append(f"{b['key']}: budget 0 above budget inf")
    return bad


UPPER = "上限"


ROW_RE = re.compile(r'<tr data-bk="(\w+)" data-key="([^"]*)" data-rank="(\d+)" ' +
                    " ".join(f'data-{k}="([^"]*)"' for k in COLS) + r'[^>]*>(.*?)</tr>', re.S)


def _prose_texts(P):
    out = [P[k] for k in ("title", "intro", "figs", "sd0_note", "atk_note", "neon_by", "src_note")]
    return out + list(P["method"]) + list(P["neon"])


def _all_prose(P):
    """Every string leaf of the prose, for the digit and glyph scans (placeholders like {n} removed)."""
    out = []
    def walk(x):
        if isinstance(x, str) and not x.startswith("https://"):
            out.append(re.sub(r"\{\w+\}", "", x))
        elif isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            for y in x.values():
                walk(y)
    walk(P)
    return out


DET_RE = re.compile(r'<details class="p6-ex" data-ex="([^"]+)">(.*?)</details>', re.S)


ST_RE = re.compile(r'<div class="p6-st1" data-st="(\d+)">(.*?)</button></div></div></div>', re.S)


def audit_setups(bid, body, b, exb, stb, P):
    """One block's bag-2 end shapes: present for every board with a PC, figures recomputed here, every witness replays
    to its shape, each button plays the right island entry."""
    bad = []
    if stb is None:
        return [f"{bid}: a board with a PC has no setups entry"]
    try:
        _st_emitter().check_board(bid, stb, b)
    except AssertionError as x:
        bad.append(f"{bid}: setups do not check: {x}")
    m = re.search(r'data-sts="(\d+)"', body)
    if not m or int(m.group(1)) != len(stb["setups"]):
        bad.append(f"{bid}: setups count differs from the artefact")
    sts = ST_RE.findall(body)
    if [int(k) for k, _ in sts] != list(range(len(stb["setups"]))):
        bad.append(f"{bid}: setup items differ from the artefact")
    cum = 0
    n0 = len(exb["ex"])
    for (k, item), s in zip(sts, stb["setups"]):
        cum += s["gain"]
        want = (_pct_ind(s["cov"], SUF_N), _pct_ind(cum, SUF_N), _pct_ind(cum, stb["total"]))
        got = tuple(re.findall(rf'data-{a}="([^"]*)">\1<', item) for a in ("cov", "cum", "share"))
        if got != tuple([w] for w in want):
            bad.append(f"{bid} shape {k}: printed {got}, artefact {want}")
        if "<svg" not in item:
            bad.append(f"{bid} shape {k}: no picture")
        if f'data-i="{n0 + int(k)}"' not in item:
            bad.append(f"{bid} shape {k}: button plays the wrong example")
    for t in ("st_title", "st_note"):
        if _esc(P[t]) not in body:
            bad.append(f"{bid}: prose {t} missing")
    return bad


def audit_examples(page, art, P, exdoc, stdoc):
    """The worked examples: the island is exactly the one built from the artefacts, every example replays from scratch,
    one block per island board in ranking order, and each block's histogram and rate are the artefact's."""
    bad = []
    m = ISLAND_RE.search(page)
    if not m or m.group(1) != _island_text(art, exdoc, P, stdoc):
        bad.append("examples island differs from the artefacts")
    isl = island(art, exdoc, stdoc)
    dets = DET_RE.findall(page)
    if [d[0] for d in dets] != list(isl):
        bad.append("example blocks differ from the island's boards")
    em = _ex_emitter()
    for _rk, b, _o in ranked(art, "inf"):
        bid = board_ids(art)[b["key"]]
        if pc_state(b)[0] is not None and bid not in exdoc["boards"]:
            bad.append(f"{bid}: a ranked board with a PC has no examples entry")
    for bid, exb in exdoc["boards"].items():
        for e in exb["ex"]:
            if not e.get("missed"):
                try:
                    em.replay(dict(exb, name=bid), e)
                except AssertionError as x:
                    bad.append(f"example {bid} {e['pick']} does not replay: {x}")
    byid = {f"b{i}": b for i, b in enumerate(art["boards"])}
    for bid, body in dets:
        b = byid.get(bid)
        if b is None:
            bad.append(f"example block for unknown board {bid}")
            continue
        st, f = pc_state(b)
        h = f["hist"]
        bars = [(int(a), int(n)) for a, n in re.findall(r'data-a="(\d+)" data-n="(\d+)"', body)]
        lo = next(i for i, v in enumerate(h) if v)
        if bars != [(a, h[a]) for a in range(lo, len(h))]:
            bad.append(f"{bid}: histogram differs from the artefact")
        rs = re.findall(r'data-rate="([^"]*)">([^<]*)<', body)
        want = OP.pct(Fraction(f["n"], SUF_N))
        if len(rs) != 2 or any(r != (want, want) for r in rs):
            bad.append(f"{bid}: PC rate printed {rs}, artefact {want}")
        if not re.match(r'<summary>[^<]*<b data-rate=', body):
            bad.append(f"{bid}: PC rate not in the summary")
        exl = exdoc["boards"][bid]["ex"]
        f1 = b["pc"].get("f1") or {}
        r1 = re.findall(r'data-rate1="([^"]*)">([^<]*)<', body)
        if st == "f0" and f1.get("n") and any(e.get("f") == 1 for e in exl):
            w1 = OP.pct(Fraction(f1["n"], SUF_N))
            if r1 != [(w1, w1)]:
                bad.append(f"{bid}: f1 rate printed {r1}, artefact {w1}")
        elif r1:
            bad.append(f"{bid}: f1 rate printed with no f1 example")
        if any(e.get("missed") for e in exl) != (f'<p class="sm muted">{_esc(P["ex_missed"])}</p>' in body):
            bad.append(f"{bid}: missed-example sentence wrong")
        tg = em.targets(b)
        for e in exl:
            if e["target"] != tg[["mode", "hi", "f1mode"].index(e["pick"])]:
                bad.append(f"{bid}: {e['pick']} target {e['target']} is not the histogram's {tg}")
            if not e.get("missed") and e["atk"] != e["target"]:
                bad.append(f"{bid}: {e['pick']} example attack {e['atk']} is not its target {e['target']}")
        if _esc(P["hist_" + st]) not in body:
            bad.append(f"{bid}: hand state not named")
        bad += audit_setups(bid, body, b, exdoc["boards"][bid], stdoc["boards"].get(bid), P)
        tabs = re.findall(r'<button type="button"( disabled)?(?: aria-pressed="false")? data-i="(\d+)"',
                          re.search(r'<div class="p6-tabs">(.*?)</div>', body, re.S).group(1))
        if len(tabs) != len(exdoc["boards"][bid]["ex"]) or [bool(t[0]) for t in tabs] != [bool(e.get("missed")) for e in exdoc["boards"][bid]["ex"]]:
            bad.append(f"{bid}: example tabs differ from the artefact")
    for bid, body in dets:
        for k in ("ex_sum", "ex_note", "hist_title"):
            if _esc(P[k]) not in body:
                bad.append(f"{bid}: prose {k} missing")
    if "innerHTML" in page:
        bad.append("innerHTML on the page")
    return bad


def audit(page, art, P=None, exdoc=None, stdoc=None):
    """Every row's rank, order and figures against the artefact; the zero list; the prose on the page, with no figure
    and no simplified glyph; the attribution; the worked examples."""
    P = P or load_prose()
    exdoc = exdoc if exdoc is not None else load_examples(art)
    stdoc = stdoc if stdoc is not None else load_setups(art)
    bad = invariants(art) + audit_examples(page, art, P, exdoc, stdoc)
    rows = ROW_RE.findall(page)
    by = {b["key"]: b for b in art["boards"]}
    partner = {r["key"]: o for r, o in pairs(art)}
    for bk, by_ in (("inf", "joint"), ("0", "joint"), ("atk", "atk")):
        got = [r for r in rows if r[0] == bk]
        exp = ranked(art, "inf" if bk == "atk" else bk, by=by_)
        if bk == "atk":
            exp = exp[:TOP_ATK]
        if [(g[1], int(g[2])) for g in got] != [(b["key"], rk) for rk, b, _o in exp]:
            bad.append(f"{bk}: rows or ranks differ from the artefact")
        for g in got:
            b = by.get(g[1])
            if b is None:
                bad.append(f"{bk}: unknown board {g[1]}")
                continue
            s = strings(figures(b, "inf" if bk == "atk" else bk, art))
            if s != independent(b, "inf" if bk == "atk" else bk, art):
                bad.append(f"{bk} {g[1]}: renderer's figures differ from the independent recompute")
            attrs = dict(zip(COLS, g[3:9]))
            if attrs != s:
                bad.append(f"{bk} {g[1]}: data says {attrs}, artefact {s}")
            body = g[9]
            if not re.match(rf"<td>{int(g[2])}</td>", body):
                bad.append(f"{bk} {g[1]}: printed rank differs from data-rank {g[2]}")
            if bk != "inf" and f'href="#{row_id(b)}"' not in body:
                bad.append(f"{bk} {g[1]}: no link to its picture")
            shown = re.findall(r'<td class="num">([^<]*)</td>', body)
            want = [s[k] for k in (("joint", "eatk", "apc") if bk == "atk" else COLS)]
            if shown != want:
                bad.append(f"{bk} {g[1]}: printed {shown}, expected {want}")
            if bk == "inf" and not re.search(r'<td><div class="p6-b"><svg', body):
                bad.append(f"inf {g[1]}: no picture")
            nm = names(b, partner.get(b["key"]))
            for x in nm:
                if _esc(x) not in body:
                    bad.append(f"{bk} {g[1]}: opener name {x} missing")
            if not nm and _esc(P["unnamed"]) not in body:
                bad.append(f"{bk} {g[1]}: nameless board not marked")
    Z = zero_pairs(art)
    m = re.search(r'data-zero="(\d+)"', page)
    if not m or int(m.group(1)) != len(Z) or re.findall(r'data-zkey="([^"]*)"', page) != [b["key"] for b, _o in Z]:
        bad.append("zero list differs from the artefact")
    if page.count('<div class="p6-b" data-zkey=') != len(Z) or len(re.findall(r'data-zkey="[^"]*"><svg', page)) != len(Z):
        bad.append("zero list pictures missing")
    for t in _prose_texts(P):
        if _esc(t) not in page:
            bad.append(f"prose missing from page: {t[:20]}")
    for k in ("figs", "desc"):
        if UPPER not in P[k]:
            bad.append(f"upper-bound caveat missing from {k}")
    if UPPER not in P["quarantine"] or UPPER not in P["index_card"]["blurb"] or not any(UPPER in c for c in P["cols"]):
        bad.append("upper-bound caveat missing from the quarantine, the index card or the column heads")
    for t in _all_prose(P):
        bare = t
        for tok in NAME_TOKENS:
            bare = bare.replace(tok, "")
        if re.search(r"[0-9０-９%％]", bare):
            bad.append(f"figure typed in prose: {t[:20]}")
        if any(c in SIMPLIFIED for c in t):
            bad.append(f"simplified glyph in prose: {t[:20]}")
    if "Neon" not in P["neon_by"] or _esc(P["neon_by"]) not in page:
        bad.append("Neon attribution missing")
    if P["quarantine"] not in page:
        bad.append("quarantine sentence missing")
    return bad


def render_all(repo=T.REPO):
    art = load_artefact(repo)
    page = render(art)
    bad = audit(page, art)
    _need(not bad, "; ".join(bad[:5]))
    return {PAGE: page}


def site_card(prose=None, repo=T.REPO):
    P = prose or load_prose()
    art = load_artefact(repo)
    return {"href": PAGE, "cases": len(ranked(art, "inf")), "unit": "個形", "kicker": P["index_card"]["kicker"],
            "title": P["title"], "blurb": P["index_card"]["blurb"]}


def selftest():
    art = load_artefact()
    P = load_prose()
    page = render(art, P)
    _need(not audit(page, art, P), "clean page fails its audit: " + "; ".join(audit(page, art, P)[:3]))
    row = ROW_RE.search(page).group(0)
    j = re.search(r'data-joint="([^"]*)"', row).group(1)
    atk = re.search(r'<tr data-bk="atk".*?</tr>', page, re.S).group(0)
    named = next(x for x in re.findall(r"<b>([^<]+)</b>", page) if x)
    P2 = json.loads(json.dumps(P))
    P2["neon"][0] += "全清率大約 5 成。"
    P3 = json.loads(json.dumps(P))
    P3["method"][0] += "这"
    rows = re.findall(r'<tr data-bk="inf".*?</tr>', page, re.S)
    mutants = {
        "wrong figure": page.replace(f'<td class="num">{j}</td>', '<td class="num">0.1%</td>', 1),
        "wrong data-joint": page.replace(row, row.replace(f'data-joint="{j}"', 'data-joint="99.9%"'), 1),
        "dropped row": page.replace(row, "", 1),
        "rows swapped": page.replace(rows[0], "\x00").replace(rows[1], rows[0]).replace("\x00", rows[1]) if len(rows) > 1 else page.replace(row, "", 1),
        "budget swapped": page.replace('<tr data-bk="0"', '<tr data-bk="inf"', 1),
        "atk row dropped": page.replace(atk, "", 1),
        "no picture": re.sub(r"<svg.*?</svg>", "", page, count=1, flags=re.S),
        "name dropped": page.replace(f"<b>{named}</b>", "<b></b>", 1),
        "zero count": re.sub(r'data-zero="\d+"', 'data-zero="999"', page, count=1),
        "no attribution": page.replace(_esc(P["neon_by"]), "", 1),
        "no quarantine": page.replace(P["quarantine"], "", 1),
    }
    det = DET_RE.search(page).group(0)
    bar = re.search(r'data-n="(\d+)"', det)
    mutants.update({
        "dropped example block": page.replace(det, "", 1),
        "wrong bar": page.replace(det, det.replace(bar.group(0), f'data-n="{int(bar.group(1)) + 1}"', 1), 1),
        "wrong PC rate": page.replace(det, re.sub(r'data-rate="[^"]*">[^<]*<', 'data-rate="99.9%">99.9%<', det, count=1), 1),
        "island step moved": page.replace('"st":[[', '"st":[["Z","p","Z",[0,1,2,3],0,0,0],[', 1),
        "no example note": page.replace(_esc(P["ex_note"]), "", 1),
        "innerHTML": page.replace("</body>", "<script>x.innerHTML=1</script></body>", 1),
    })
    zk = re.search(r'data-zkey="([^"]*)"', page).group(1)
    srow = re.search(r'<tr data-bk="0".*?</tr>', page, re.S).group(0)
    mutants.update({
        "printed rank": page.replace(row, re.sub(r"<td>\d+</td>", "<td>999</td>", row, count=1), 1),
        "zero key": page.replace(f'data-zkey="{zk}"', 'data-zkey="0,1,2,3|."', 1),
        "no link to picture": page.replace(srow, re.sub(r'<a href="#[^"]*">', "<a>", srow, count=1), 1),
    })
    out = [(n, bool(audit(m, art, P))) for n, m in mutants.items()]
    P4 = json.loads(json.dumps(P))
    P4["figs"] = P4["figs"].replace(UPPER, "")
    out.append(("no upper-bound caveat", bool(audit(render(art, P4), art, P4))))
    art2 = json.loads(json.dumps(art))
    b0 = next(x for x in art2["boards"] if x["pair_inf"][0] > 0)
    b0["single_inf"] = [b0["pair_inf"][0] + 1, b0["pair_inf"][1]]
    out.append(("single above pair", bool(audit(page, art2, P))))
    ex2 = json.loads(json.dumps(load_examples(art)))
    e2 = next(e for x in ex2["boards"].values() for e in x["ex"] if not e.get("missed"))
    e2["steps"][-1]["cells"] = [c + 1 for c in e2["steps"][-1]["cells"]]
    out.append(("example does not replay", bool(audit(render(art, P, ex2), art, P, ex2))))
    ex3 = json.loads(json.dumps(load_examples(art)))
    ex3["boards"].pop(next(iter(ex3["boards"])))
    out.append(("ranked board without examples", bool(audit(render(art, P, ex3), art, P, ex3))))
    ex4 = json.loads(json.dumps(load_examples(art)))
    xb = next(x for x in ex4["boards"].values() if {"mode", "hi"} <= {e["pick"] for e in x["ex"]})
    for e in xb["ex"]:
        e["pick"] = {"mode": "hi", "hi": "mode"}.get(e["pick"], e["pick"])
    out.append(("tabs on the wrong target", bool(audit(render(art, P, ex4), art, P, ex4))))
    st2 = json.loads(json.dumps(load_setups(art)))
    st2["boards"].pop(next(iter(st2["boards"])))
    out.append(("dropped setups board", bool(audit(render(art, P, None, st2), art, P, None, st2))))
    st3 = json.loads(json.dumps(load_setups(art)))
    s3 = next(iter(st3["boards"].values()))["setups"][-1]
    s3["steps"][-1]["cells"] = [c + 1 for c in s3["steps"][-1]["cells"]]
    out.append(("setup witness does not replay", bool(audit(page, art, P, None, st3))))
    item = ST_RE.search(page).group(0)
    out.append(("wrong setup coverage", bool(audit(page.replace(item, re.sub(r'data-cov="([^"]*)">[^<]*<', 'data-cov="99.9%">99.9%<', item, count=1), 1), art, P))))
    out.append(("dropped setup item", bool(audit(page.replace(item, "", 1), art, P))))
    out.append(("rate out of summary", bool(audit(page.replace(det, re.sub(r'<summary>.*?</summary>', f'<summary>{_esc(P["ex_sum"])}</summary>', det, count=1, flags=re.S), 1), art, P))))
    global strings
    keep = strings
    strings = lambda f: {**keep(f), "eatk": num2(f["eatk"] * 2)}
    try:
        out.append(("formula bug", bool(audit(render(art, P), art, P))))
    finally:
        strings = keep
    for n, pp in (("digit in prose", P2), ("simplified glyph", P3)):
        out.append((n, bool(audit(render(art, pp), art, pp))))
    for n, k in out:
        print(f"  {'killed' if k else 'SURVIVED'}: {n}")
    _need(all(k for _n, k in out), "a mutant survived")
    print(f"pc6_page selftest: {len(out)} of {len(out)} mutants killed")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a:
        selftest()
    else:
        d = a[a.index("--out-dir") + 1] if "--out-dir" in a else os.path.join(T.REPO, "docs")
        os.makedirs(d, exist_ok=True)
        for name, page in render_all().items():
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(page)
            print(f"wrote {os.path.join(d, name)}")
