"""TST 開局排名（T 先擺 / T 留 hold）: the bag-1 boards with the T placed AND the bag-1 boards with the T held, ranked
TOGETHER by how likely a random deal builds ANY two-bag TST shape holding the board and then clears a bag-3 Perfect Clear:
`docs/tst-openers.html`. A board is `kind` "placed" (six pieces, one of them the T, one other piece held) or "held" (the six
pieces IJLOSZ, the T in hold: `held == "T"`); one competition rank per budget over both kinds, and the kind bar only hides
cards, it never renumbers a rank.

    python3 -m pipeline.tst_openers_tp_page --out-dir /tmp/tst   # render it somewhere other than docs/
    python3 -m pipeline.tst_openers_tp_page --selftest           # the audit's mutants

The earlier ranking (T held in bag 1, one shape per card) is `pipeline/tst_openers_page.py`, kept as the reference page
`docs/tst-openers-held.html`. This page keeps that page's UX (cards with board drawings, a 「睇晒」 detail row per card,
folded worked Perfect Clears, a filter bar, a ranking table) and reuses its drawing, replay and rounding functions
instead of copying them.

Inputs: `analysis/tst-openers-tp.json` (the counter's per-board cumulative counts, `pipeline/sim/emit-tst-openers-tp.py`),
`analysis/tst-openers.json` and `pipeline/openers/tst-openers-shapes.json` (the shapes: names, cells, tilings, residue
rows) and `analysis/tst-openers-tp-pc-examples.json` (the worked PCs). The artefact is CONSTRUCTED and quarantined:
nobody played these boards, no claim id, no badge. Nothing is stored as a figure: built = cum_inf[-1] / 5040^2 and
the bag-3 PC chance of a budget k is sum(delta_k * p5) / 5040^3, from `cum` and `classes`.

The audit (inside `render_all`) reuses `replay_page.audit_quarantine` and adds: the cards are exactly the ranked pairs
in order; every card figure, every budget, the mirror board's figures, the ranks (printed only above the pruning
threshold, where ranks are complete) and the orders are RECOMPUTED by a second route straight from `cum` and `classes`;
the artefact's `classes` equal what the shapes' tilings holding the board give; the drawn tiling holds the board; every
worked PC replays from the card's residue; the printed pruning numbers are the artefact's; the data island is what the
renderer builds; no simplified glyph, no external request, no markup sink.

ROUNDING: every percentage is FLOORED (`tst_openers_page.pct`), computed in exact fractions.
"""
import collections
import bisect
import gc
import glob
import argparse
import base64
import copy
import hashlib
import itertools
import time
from decimal import Decimal
import html
import itertools
import json
import marshal
import math
import os
import re
import shutil
import sys
import tempfile
import zlib
from html.parser import HTMLParser
from fractions import Fraction

from pipeline import replay_page as RP
from pipeline import replay_section as RS
from pipeline import tst_openers_page as OP
from pipeline.claims.build_claims import SIMPLIFIED

HERE = OP.HERE
REPO = OP.REPO
OVERVIEW = "tst-openers.html"
HELD_PAGE = OP.OVERVIEW
PAGE_180 = "tst-openers-180.html"  # the same ranking counted with 180 rotations allowed; OVERVIEW is the no-180 one (the default)
SPIN_PAGES = {"no180": (OVERVIEW, "-no180"), "180": (PAGE_180, "")}  # spin -> (page, artefact tag)
PREFIX = OP.PREFIX
ART_PATH = os.path.join(REPO, "analysis", "tst-openers-tp.json")
PCX_PATH = os.path.join(REPO, "analysis", "tst-openers-tp-pc-examples.json")
PROSE_PATH = os.path.join(HERE, "tst_openers_tp_prose.json")
CSS_PATH = os.path.join(HERE, "tst_openers_tp_page.css")
JS_PATH = os.path.join(HERE, "tst_openers_tp_page.js")
SX_CSS_PATH = os.path.join(HERE, "tst_openers_tp_sets.css")
SX_JS_PATH = os.path.join(HERE, "tst_openers_tp_sets.js")
DATA_ID = OP.DATA_ID
BAG, N2, WALL = OP.BAG, OP.N2, OP.WALL
pct, _esc, _need = OP.pct, OP._esc, OP._need
BK = ["0", "1", "2", "inf"]          # the soft-drop budgets of the artefact, in its order
BK_SHOWN = "2"                       # the budget the page opens on (yachi 2026-11-23: 最多兩次 soft drop)
BK_SET = "inf"                       # the budget that decides which boards are ranked, the drawn class and family order
TABLE_BK = "1"                       # the budget the table ranks by
TABLE_SHOWN = 15
ORDER = "IJLOSTZ"
SW = {"J": "L", "L": "J", "S": "Z", "Z": "S"}
ID_OFFSET = 1000
KINDS = ("placed", "held")
_CARDKIND = re.compile(r'<article class="card[^"]*" data-pos="[^"]*" data-card="([^"]+)" data-rk="[^"]*" data-kind="(\w+)"')
_KBTN = re.compile(r'<button aria-pressed="\w+" data-k="(\w+)">(.*?)</button>', re.S)
_CARD = re.compile(r'<article class="card[^"]*" data-pos="[^"]*" data-card="([^"]+)" data-rk="([^"]*)"[^>]*>(.*?)</article>', re.S)
_TROW = re.compile(r'<tr data-p3="([^"]+)">(.*?)</tr>', re.S)
_IROW = re.compile(r'<tr data-inc="([^"]+)">(.*?)</tr>', re.S)
_MROW = re.compile(r'<tr data-mid="([^"]+)">(.*?)</tr>', re.S)
_G = re.compile(r'data-g="(\w+)">(.*?)</td>', re.S)
_PR = re.compile(r'<b data-pr="(\w+)">(.*?)</b>', re.S)
_MIR = re.compile(r'<div class="muted sm mir" data-same="([01])">(.*?)</div>', re.S)
_MF = re.compile(r'<b data-m="(\w+)">(.*?)</b>', re.S)


_COMPOSITE = set()  # ids of copied dicts, in a selftest worker, that the memos key by their values' ids


def _idmemo(fn):
    """Memoise a pure function of artefact objects by the IDENTITY of its non-scalar arguments, each pinned so its id is never
    reused. Sound here because the selftest deep-copies an artefact and edits the copy BEFORE anything reads it, so no object is
    mutated after it has been an argument; a corrupted copy is a different object and always misses. The audit and the
    renderer take the same boards over and over (every mutant re-audits the same clean artefact), which is what this saves."""
    cache = {}

    def key(a):
        if a is None or isinstance(a, (str, int, float, bool)):
            return a
        if id(a) in _COMPOSITE:  # a copied dict whose parts _share made the originals': keyed by them (see _share)
            return ("d",) + tuple(a) + tuple(id(v) for v in a.values())
        return id(a)

    def wrapped(*args):
        k = tuple(key(a) for a in args)
        hit = cache.get(k)
        if hit is None:
            hit = cache[k] = (args, fn(*args))
        return hit[1]
    wrapped.__wrapped__ = fn
    return wrapped


# ------------------------------------------------------------------ the catalogue (originals + mirrors)

def mirror_kind(k):
    return SW.get(k, k)


def mirror_cell(c):
    return (c // 10) * 10 + 9 - c % 10


def mirror_pieces(ps):
    return sorted(([mirror_kind(k), sorted(mirror_cell(c) for c in cs)] for k, cs in ps), key=lambda p: (p[0], p[1]))


def mirror_left(l):
    return "".join(sorted((mirror_kind(c) for c in l), key=ORDER.index))


def mirror_row(r):
    return int(format(r, "010b")[::-1], 2)


def piece_set(ps):
    return frozenset((k, tuple(sorted(cs))) for k, cs in ps)


def _filememo(fn):
    """Memoise a loader of (repo, tag) by the size and mtime of every file it can read (the analysis/tst-openers* artefacts
    and the shapes transcription), so a build that renders several pages off one artefact parses its tens of megabytes of
    JSON once. Callers share the returned objects, the convention `_idmemo` states: nothing edits a loaded artefact in place
    (the selftest deep-copies before it corrupts), so a shared object is safe; an edited file changes the key and reloads."""
    cache = {}

    def sig(repo):
        fs = sorted(glob.glob(os.path.join(repo, "analysis", "tst-openers*.json")))
        fs.append(os.path.join(repo, "pipeline", "openers", "tst-openers-shapes.json"))
        fs.append(os.path.join(repo, "pipeline", "openers", "tst-openers-shapes-enum.json"))
        out = []
        for f in fs:
            st = os.stat(f)
            out.append((f, st.st_size, st.st_mtime_ns))
        return tuple(out)

    def wrapped(repo=REPO, tag=""):
        k = (os.path.abspath(repo), tag, sig(repo))
        if k not in cache:
            cache[k] = fn(repo, tag)
        return cache[k]
    wrapped.__wrapped__ = fn
    wrapped.__doc__ = fn.__doc__
    return wrapped


@_filememo
def load_inputs(repo=REPO, tag=""):
    """(artefact, catalogue): `catalogue[sid]` = dict(names, cells, tst, rows, til=[dict(pieces, left, B, p5, set)]) for the
    127 transcribed shapes and the mirror shapes the artefact lists (id 1000 + the original's), the mirror's tilings in the
    original's order with the counter's own B and p5. Refuses an artefact built from other inputs.
    `tag` "-no180" reads the no-180 siblings (`analysis/tst-openers-tp-no180*.json`): there the original shapes' tilings
    come from `analysis/tst-openers-tp-no180-orig.json` (the run's own count, in tst-openers.json's `til` order, which that
    artefact's own md5 pins) and only their `rows` from analysis/tst-openers.json."""
    _need(tag in ("", "-no180"), f"unknown artefact tag {tag!r}")
    with open(os.path.join(repo, "analysis", f"tst-openers-tp{tag}.json"), "rb") as f:
        raw = f.read()
    art = json.loads(raw)
    _need(art["schema"] == "tst-openers-tp/5" and art["report_eligible"] is False and art["constructed"] is True
          and "families" in art,
          "the artefact is not tst-openers-tp/5 (with families) marked report_eligible: false / constructed: true")
    with open(os.path.join(repo, "analysis", f"tst-openers-tp-x{tag}.json"), encoding="utf-8") as f:
        x = json.load(f)
    _need(x["schema"] == "tst-openers-tp-x/1" and x["report_eligible"] is False and x["constructed"] is True
          and art["md5"].get("x") == hashlib.md5(json.dumps(x, sort_keys=True, separators=(",", ":"),
                                                             ensure_ascii=False).encode()).hexdigest(),
          "analysis/tst-openers-tp.json's families were built from another analysis/tst-openers-tp-x.json")
    with open(os.path.join(repo, "analysis", "tst-openers.json"), "rb") as f:
        old_raw = f.read()
    old = json.loads(old_raw)
    if tag:
        with open(os.path.join(repo, "analysis", "tst-openers-tp-no180-orig.json"), "rb") as f:
            orig_raw = f.read()
        orig = json.loads(orig_raw)
        _need(orig["schema"] == "tst-openers-tp-no180-orig/1" and orig.get("no180") is True
              and orig["md5"]["tst_openers"] == hashlib.md5(old_raw).hexdigest()
              and art["md5"]["tst_openers"] == hashlib.md5(orig_raw).hexdigest(),
              "analysis/tst-openers-tp-no180.json was built from another tst-openers-tp-no180-orig.json")
        rows = {o["id"]: o["rows"] for o in old["shapes"]}
        old = {"shapes": [dict(id=o["id"], rows=rows[o["id"]], til=o["til"]) for o in orig["shapes"]]}
    else:
        _need(art["md5"]["tst_openers"] == hashlib.md5(old_raw).hexdigest(),
              "analysis/tst-openers-tp.json was built from another analysis/tst-openers.json")
    with open(os.path.join(repo, "pipeline", "openers", "tst-openers-shapes.json"), encoding="utf-8") as f:
        shp = json.load(f)
    by = {s["id"]: s for s in shp["shapes"]}
    cat = {}
    for o in old["shapes"]:
        s = by[o["id"]]
        cat[o["id"]] = dict(names=list(s["names"]), cells=s["cells"], tst=s["tst"], rows=o["rows"],
                            til=[dict(pieces=t["pieces"], left=t["left"], B=t["B"], p5=t["p5"], set=piece_set(t["pieces"]))
                                 for t in o["til"]])
    sfx = art["mirror"]["suffix"]
    for ms in art["mirror_shapes"]:
        o = cat[ms["mirror_of"]]
        _need(ms["id"] == ID_OFFSET + ms["mirror_of"] and len(ms["til"]) == len(o["til"]), f"mirror shape {ms['id']} does not align")
        til = []
        for t, (_a, b, p5) in zip(o["til"], ms["til"]):
            ps = mirror_pieces(t["pieces"])
            til.append(dict(pieces=ps, left=mirror_left(t["left"]), B=b, p5=p5, set=piece_set(ps)))
        cat[ms["id"]] = dict(names=[n + sfx for n in o["names"]], cells=sorted([9 - x, y] for x, y in o["cells"]),
                             tst=sorted([9 - x, y] for x, y in o["tst"]), rows=[mirror_row(r) for r in o["rows"]], til=til)
    ep = os.path.join(repo, "analysis", f"tst-openers-tp-enum{tag}.json")
    if "enum" in art["md5"]:
        with open(ep, "rb") as f:
            eraw = f.read()
        _need(art["md5"]["enum"] == hashlib.md5(eraw).hexdigest(),
              "analysis/tst-openers-tp.json was built from another analysis/tst-openers-tp-enum.json")
        en = json.loads(eraw)
        _need(en["schema"] == "tst-openers-tp-enum/1" and en["report_eligible"] is False and en["constructed"] is True,
              "the enum artefact is not tst-openers-tp-enum/1 marked report_eligible: false / constructed: true")
        with open(os.path.join(repo, "pipeline", "openers", "tst-openers-shapes-enum.json"), "rb") as f:
            sraw = f.read()
        _need(en["md5"].get("enum_shapes") == hashlib.md5(sraw).hexdigest(),
              "the enum artefact was built from another pipeline/openers/tst-openers-shapes-enum.json")
        enames = {s["id"]: s["names"] for s in json.loads(sraw)["shapes"]}
        for e in en["shapes"]:
            _need(e["id"] not in cat, f"enum shape {e['id']} collides with a catalogued id")
            nm = list(enames[e["id"]]) if e["mirror_of"] is None else [n + sfx for n in enames[e["mirror_of"]]]
            cat[e["id"]] = dict(names=nm, cells=e["cells"], tst=e["tst"], rows=e["rows"],
                                til=[dict(pieces=t["pieces"], left=t["left"], B=t["B"], p5=t["p5"], set=piece_set(t["pieces"]))
                                     for t in e["til"]])
    lib = bag1_library(repo)
    for b in art["boards"]:
        _need(all(s in cat for s in b["shapes"]), f"board {b['name']} names a shape outside the catalogue")
        b["kind"] = "held" if b["held"] == "T" else "placed"
        b["b1"] = bag1_names(b, lib)
    for b in x["boards"]:
        _need(all(s in cat for s in b["shapes"]), f"extra board {b['name']} names a shape outside the catalogue")
        b["kind"] = "held" if b["held"] == "T" else "placed"
        b["b1"] = bag1_names(b, lib)
    art["xboards"] = x["boards"]
    with open(os.path.join(repo, "analysis", f"tst-openers-tp-sets{tag}.json"), encoding="utf-8") as f:
        sx = json.load(f)
    art["learn"] = sorted(learn_names((sx, {"budgets": sx["tsd"]["budgets"], "fixed": sx["tsd"]["fixed"]})))
    return art, cat


@_idmemo
def all_boards(art):
    """Memoised by identity (callers only read it). name -> board over the kept boards and the extra ones (`analysis/tst-openers-tp-x.json`: the variants of a family
    layout the pruning dropped, counted so the family figures are exact). Extra boards have no card and no rank."""
    by = {b["name"]: b for b in art["boards"]}
    for b in art.get("xboards", []):
        by[b["name"]] = b
    return by


def load_prose(path=PROSE_PATH):
    return OP.load_prose(path)


def load_pcx(repo=REPO, tag=""):
    """The worked PCs of this page (`emit-tst-pc-examples.py --tp`), keyed by `rows|left`; refuses an artefact built from
    another analysis/tst-openers-tp.json."""
    with open(os.path.join(repo, "analysis", f"tst-openers-tp-pc-examples{tag}.json"), encoding="utf-8") as f:
        ex = json.load(f)
    _need(ex.get("report_eligible") is False and ex.get("constructed") is True,
          "the PC examples artefact is not marked report_eligible: false / constructed: true")
    _need(ex.get("schema") == "tst-openers-pc-examples/3" and ex.get("solver", {}).get("no180") is True,
          "the PC examples artefact is not the no-180, least-cost schema /3: re-run emit-tst-pc-examples.py --tp")
    with open(os.path.join(repo, "analysis", f"tst-openers-tp{tag}.json"), "rb") as f:
        _need(ex["md5"]["tst_openers_tp"] == hashlib.md5(f.read()).hexdigest(),
              "the PC examples artefact was built from another analysis/tst-openers-tp.json: re-run emit-tst-pc-examples.py --tp")
    return {e["line"]: e for e in ex["examples"]}


def load_builds(repo=REPO, tag=""):
    """The engine-checked placement order of every live class (`emit-tst-builds.py`), keyed `<card>#<class index>`;
    refuses an artefact built from another analysis/tst-openers-tp.json."""
    with open(os.path.join(repo, "analysis", f"tst-openers-tp-builds{tag}.json"), encoding="utf-8") as f:
        bd = json.load(f)
    _need(bd.get("report_eligible") is False and bd.get("constructed") is True,
          "the builds artefact is not marked report_eligible: false / constructed: true")
    _need(bd.get("no180") is True, "the builds artefact was not searched without 180: re-run emit-tst-builds.py")
    with open(os.path.join(repo, "analysis", f"tst-openers-tp{tag}.json"), "rb") as f:
        _need(bd["md5"]["tst_openers_tp"] == hashlib.md5(f.read()).hexdigest(),
              "the builds artefact was built from another analysis/tst-openers-tp.json: re-run emit-tst-builds.py")
    _need(bd.get("tag", "") == tag, "the builds artefact is the other spin mode's")
    bad = builds_bad(bd["builds"], no180=bool(tag))
    _need(not bad, "; ".join(bad[:3]))
    return bd["builds"]


def builds_bad(builds, no180=False):
    """Every build has an order, and the engine confirmed its T reaches the TST slot with a full spin: without 180
    (`tst`), or, where not, with one (`tst180`, recorded exactly then; the page says so beside that build). An order
    the engine found only with 180 is marked `order180: true` (never another value), its T then reaching the slot; the
    no-180 ranking (`no180`) carries neither fallback."""
    bad = []
    for key, v in builds.items():
        if v.get("order") is None:
            bad.append(f"build {key}: the engine found no placement order")
        if not (v.get("tst") is True or v.get("tst180") is True):
            bad.append(f"build {key}: the engine did not confirm the T reaches the TST slot with a full spin, with or without 180")
        if ("tst180" in v) != (v.get("tst") is False):
            bad.append(f"build {key}: tst180 is recorded exactly when tst is false")
        if ("order180" in v and v["order180"] is not True) or (v.get("order180") is True and v.get("tst") is not True):
            bad.append(f"build {key}: an order found with 180 must be marked order180: true and its T must reach the slot")
        if no180 and ("order180" in v or "tst180" in v or v.get("tst") is not True):
            bad.append(f"build {key}: the no-180 ranking carries a 180 fallback")
    return bad


def load_orders(repo=REPO, tag=""):
    """Which dealt orders of bag 2 build each live class (`emit-tst-orders.py`), keyed `<card>#<class index>`; refuses an
    artefact built from another analysis/tst-openers-tp.json."""
    with open(os.path.join(repo, "analysis", f"tst-openers-tp-orders{tag}.json"), encoding="utf-8") as f:
        od = json.load(f)
    _need(od.get("report_eligible") is False and od.get("constructed") is True,
          "the orders artefact is not marked report_eligible: false / constructed: true")
    with open(os.path.join(repo, "analysis", f"tst-openers-tp{tag}.json"), "rb") as f:
        _need(od["md5"]["tst_openers_tp"] == hashlib.md5(f.read()).hexdigest(),
              "the orders artefact was built from another analysis/tst-openers-tp.json: re-run emit-tst-orders.py")
    _need(od["pairs"] == ["".join(p) for p in itertools.combinations("IJLOSTZ", 2)], "the orders artefact's pair list")
    _need(od.get("schema") == "tst-openers-tp-orders/8", "the orders artefact's schema: re-run emit-tst-orders.py")
    _need(set(od.get("no180") or {}) == {"orders", "plans", "easy", "simple"}, "the orders artefact has no no180 section")
    for tag, sec, pairs in (("", od, True), ("no180 ", od["no180"], False)):
        if not pairs:
            _need(set(sec["orders"]) == set(od["orders"]) and set(sec["plans"]) == set(od["plans"]) == set(sec["easy"]),
                  "the no180 section's keys are not the 180 section's")
        _need(set(sec["easy"]) == set(sec["plans"]), f"{tag}the easiest-first plans are not one per card")
        _need(set(sec["simple"]) == set(sec["plans"]), f"{tag}the simple plans are not one per card")
        for card, sp in sec["simple"].items():
            _need(set(sp) == {"pair", "halves", "none"} and sp["pair"] in od["pairs"] and len(sp["halves"]) == 2,
                  f"{tag}simple plan {card}: keys")
            for h in sp["halves"]:
                _need(set(h) == {"chain", "open"} and 1 <= len(h["chain"]) <= 3
                      and all(f"{card}#{i}" in sec["orders"] for i, _n in h["chain"]), f"{tag}simple plan {card}: a half")
        for key, v in sec["orders"].items():
            n = v["n"]
            _need(len(n) == 4 and 0 <= n[0] <= n[1] <= n[2] <= n[3] <= BAG, f"{tag}orders {key}: n must be non-decreasing in 0..5040")
            if pairs:
                _need(n[3] > 0, f"orders {key}: a live class no order builds")
                _need(len(v["pairs"]) == 21 and all(0 <= a <= n[3] for a in v["pairs"]), f"orders {key}: a pair count out of 0..n_inf")
            else:
                _need("pairs" not in v, f"{tag}orders {key}: pairs")
        for card, pl in [*sec["plans"].items(), *sec["easy"].items()]:
            _need(set(pl) == {"nr", "steps", "else", "open", "none", "none_open"}, f"{tag}plan {card}: keys")
            _need(all(c and n > 0 for c, n in pl["nr"]), f"{tag}plan {card}: a never-built rule")
            for i, rs, tot in pl["steps"]:
                _need(f"{card}#{i}" in sec["orders"] and rs and tot == sum(n for _c, n in rs), f"{tag}plan {card}: step {i}")
            _need(pl["else"] is None or f'{card}#{pl["else"][0]}' in sec["orders"], f"{tag}plan {card}: the else class")
    return od


def card_plan(od, r, key="plans"):
    """The card's decision list for the island: {r: never-built rules, s: [[tile j, rules, total], ...], e: [tile j, n]
    or None, o: open, z: none, y: never-built orders no rule decides}, a class index read as its tile's position among
    the live classes. `od` is a section of the orders artefact:
    the artefact itself (180 allowed) or its `no180` part; `key` is "plans" (best PC rate first) or "easy" (the class
    most dealt orders build first)."""
    lv = live(r)
    pl = od[key][r["name"]]
    return dict(r=pl["nr"], s=[[lv.index(i), rs, tot] for i, rs, tot in pl["steps"]],
                e=[lv.index(pl["else"][0]), pl["else"][1]] if pl["else"] else None, o=pl["open"], z=pl["none"],
                y=pl["none_open"])


def card_simple(od, r):
    """The card's simple plan for the island (yachi 2026-11-29: 「s 黎先砌呢個形, o 黎先就砌另一個形」): {p: the pair "AB",
    h: [[[tile j, orders], ...], open] for "A before B" then "B before A", z: orders no class builds, c: the PC-rate line
    [this plan's, the best-first list's] or None}. `od` is a section of the orders artefact."""
    lv = live(r)
    sp = od["simple"][r["name"]]
    a, b = simple_pc(od, r), plan_pc(od, r, "plans")
    return dict(p=sp["pair"], h=[[[[lv.index(i), n] for i, n in h["chain"]], h["open"]] for h in sp["halves"]],
                z=sp["none"], c=[pct(a), pct(b)] if a is not None and b is not None else None)


def simple_pc(sec, r):
    """Bag-3 PC given built when bag 2 follows the card's simple plan: each half's orders go to the first class of its
    chain that builds them. Exact: sum(n * p5) / (decided * 5040), from the artefact's recorded per-class counts."""
    sp = sec["simple"].get(r["name"])
    if sp is None:
        return None
    num = den = 0
    for h in sp["halves"]:
        for i, n in h["chain"]:
            num += n * r["classes"][i][2]
            den += n
    return Fraction(num, den * BAG) if den else None


_PERMS = None


def order_perms():
    """IOTSZJL's permutations in the counter's order (remove the i-th of the rest, recurse): order i of `w`."""
    global _PERMS
    if _PERMS is None:
        out = []

        def r(pre, rest):
            if not rest:
                out.append(pre)
                return
            for i in range(len(rest)):
                r(pre + rest[i], rest[:i] + rest[i + 1:])
        r("", "IOTSZJL")
        _PERMS = out
    return _PERMS


# ------------------------------------------------------------------ figures

@_idmemo
def deltas(b, k):
    c = b["cum"][k]
    return [c[i] - (c[i - 1] if i else 0) for i in range(len(c))]


@_idmemo
def _pc3n(b, k):
    """The joint's numerator over 5040^3: sum(delta * p5) over the classes."""
    d = deltas(b, k)
    return sum(d[i] * p5 for i, (_s, _l, p5) in enumerate(b["classes"]))


@_idmemo
def figs(b, k):
    """(built, pc3n, joint) of board `b` at budget `k`, exact: built = cum[-1] / 5040^2, joint = sum(delta * p5) / 5040^3
    (the chance that bag 1 as drawn and a random bag 2 build a shape AND bag 3 clears), pc3 = joint / built."""
    n = _pc3n(b, k)
    return Fraction(b["cum"][k][-1], N2), n, Fraction(n, N2 * BAG)


@_idmemo
def strings(b):
    """budget -> (two-bag built, bag-3 PC given built, joint) display strings; 未計 where nothing is built."""
    out = {}
    for k in BK:
        built, n, joint = figs(b, k)
        out[k] = [pct(built), pct(Fraction(n, b["cum"][k][-1] * BAG)) if built else "未計", pct(joint)]
    return out


@_idmemo
def tstrings(b, pt):
    """budget -> [TST->TSD->PC given built, TST->TSD->PC joint] display strings, `pt` the per-class count of the 5040 bag-3
    orders whose PC plan holds a full T-spin Double (analysis/tst-openers-tp-tsd.json); 未計 where nothing is built."""
    out = {}
    for k in BK:
        d = deltas(b, k)
        n = sum(x * p for x, p in zip(d, pt))
        out[k] = [pct(Fraction(n, b["cum"][k][-1] * BAG)) if b["cum"][k][-1] else "未計", pct(Fraction(n, N2 * BAG))]
    return out


def lines1(v):
    """Lines of attack, FLOORED to one decimal (a lower bound must not read higher than it is)."""
    n = math.floor(Fraction(v) * 10)
    return f"{n // 10}.{n % 10}"


@_idmemo
def attack_lb(b, pt):
    """budget -> the first-three-bags expected attack lower bound in lines, 6 per TST (built) + 4 per TSD (the TST->TSD->PC
    joint) + 10 per PC (the joint); no B2B, no combo, nothing after bag 3 and nothing in a bag 3 with no PC."""
    out = {}
    for k in BK:
        built, _n, joint = figs(b, k)
        tsdj = Fraction(sum(x * p for x, p in zip(deltas(b, k), pt)), N2 * BAG)
        out[k] = lines1(6 * built + 4 * tsdj + 10 * joint)
    return out


def load_atk(repo=REPO, tag="", art=None, cat=None):
    """The first-three-bag attack artefact of this spin mode (analysis/tst-openers-tp-atk{tag}.json, schema
    tst-openers-tp-atk/1): `{"meta": the artefact less its lines, "rows": {board name: [(pc_sum, fail_sum, free_sum) per class]}}`
    where a class that is not live carries zeros. Refuses an artefact of the other spin mode, one built from another
    tst-openers-tp.json, one whose p5 is not the board's class p5, or one with a plan its own replay refused."""
    with open(os.path.join(repo, "analysis", f"tst-openers-tp-atk{tag}.json"), encoding="utf-8") as f:
        T = json.load(f)
    _need(T["schema"] == "tst-openers-tp-atk/1" and T["report_eligible"] is False and T["constructed"] is True,
          "the atk artefact is not tst-openers-tp-atk/1 marked report_eligible: false / constructed: true")
    _need(bool(T.get("no180")) == (tag == "-no180"), f"the atk artefact is not the {tag or '180'} spin mode's")
    _need(T["bad_plans"] == 0 and T["den"] == BAG, "the atk artefact carries refused plans or another denominator")
    if art is None or cat is None:
        art, cat = load_inputs(repo, tag)
    # `art` carries the loader's additions (xboards), so the md5 is of the file as committed, as the sets artefact's is.
    with open(os.path.join(repo, "analysis", f"tst-openers-tp{tag}.json"), encoding="utf-8") as f:
        _need(T["md5"]["tst_openers_tp"] == _canon_md5(json.load(f)), "the atk artefact was built from another tst-openers-tp.json")
    rows = {}
    for b in art["boards"] + art["xboards"]:
        lv = set(live(b))
        vec = []
        for i, (_s, _l, p5) in enumerate(b["classes"]):
            if i in lv:
                r = T["lines"][class_line(cat, b, i)]
                _need(r["p5"] == p5 and r["pc_sum"] >= 0 and r["fail_sum"] >= 0 and r["free_sum"] >= r["pc_sum"] + r["fail_sum"],
                      f"the atk line of {b['name']} class {i} disagrees with the artefact")
                vec.append((r["pc_sum"], r["fail_sum"], r["free_sum"]))
            else:
                vec.append((0, 0, 0))
        rows[b["name"]] = vec
    meta = {k: v for k, v in T.items() if k not in ("lines", "md5", "means")}
    meta["nlines"] = len(T["lines"])
    meta["u_pc"] = sum(r["u_pc"] for r in T["lines"].values())
    meta["u_clean"] = sum(r["u_clean"] for r in T["lines"].values())
    return {"meta": meta, "rows": rows}


@_idmemo
def atk_nums(b, k, at):
    """(built, sum d*(pc+fail), sum d*pc, sum d*fail, sum d*(5040-p5), sum d*free) over the classes of `b` at budget `k`.
    WEIGHTS: each class counts with d = its cum difference, the number of two-bag deals that build it, which is exactly how
    `figs` weights p5 for the pc3 and joint figures. Each line's sums run over the 5040 bag-3 orders, so every ratio below is
    a build-weighted mix of lines; a board is judged given that it is built."""
    d = deltas(b, k)
    p5 = [c[2] for c in b["classes"]]
    return (b["cum"][k][-1], sum(x * (u[0] + u[1]) for x, u in zip(d, at)), sum(x * u[0] for x, u in zip(d, at)),
            sum(x * u[1] for x, u in zip(d, at)), sum(x * (BAG - q) for x, q in zip(d, p5)), sum(x * u[2] for x, u in zip(d, at)))


@_idmemo
def atk_figs(b, k, at):
    """(expected attack, PC share of attack, average attack when the PC fails, unrestricted) as Fractions, None where undefined:
    expected = 6 + mix(pc+fail)/5040 given the shape is built; share = mix(pc) / mix(6*5040 + pc + fail); fail average =
    mix(fail) / mix(5040 - p5); unrestricted = 6 + mix(free)/5040. The 6 is the TST."""
    tot, a, pc, fl, nf, fr = atk_nums(b, k, at)
    if not tot:
        return (None, None, None, None)
    return (6 + Fraction(a, tot * BAG), Fraction(pc, 6 * tot * BAG + a),
            Fraction(fl, nf) if nf else None, 6 + Fraction(fr, tot * BAG))


@_idmemo
def atk_strings(b, at):
    """budget -> [expected, PC share, fail average, unrestricted] display strings (lines floored to one decimal, the share
    floored as every percentage here); 未計 where nothing is built, – where the figure has no orders to average."""
    out = {}
    for k in BK:
        e, sh, fa, fr = atk_figs(b, k, at)
        if e is None:
            out[k] = ["未計"] * 4
        else:
            out[k] = [lines1(e), pct(sh), lines1(fa) if fa is not None else "–", lines1(fr)]
    return out


def atk_rank(R, ats, k):
    """(rank strings, card orders) over the cards `R` at budget `k`, by expected attack over ALL deals (built rate x the expected
    attack given built, the shape unbuilt counting 0): competition rank (1 + the number of strictly larger), order a stable
    sort by (-value, position); a card with nothing built is unranked and last."""
    v = [None if not r["cum"][k][-1] else atk_figs(r, k, ats[r["name"]])[0] * Fraction(r["cum"][k][-1], BAG * BAG) for r, _p in R]
    key = [x if x is not None else Fraction(-1) for x in v]
    rk = ["#" + str(1 + sum(1 for y in key if y > key[i])) if v[i] is not None else "–" for i in range(len(R))]
    pos = sorted(range(len(R)), key=lambda i: (-key[i], i))
    od = [0] * len(R)
    for at_, i in enumerate(pos):
        od[i] = at_
    return rk, od


def plan_mem(pl):
    """(steps, rules) of a decision list: a step per listed class plus the else, a rule per never-built rule and per step rule."""
    if pl is None:
        return None
    return (len(pl["steps"]) + (1 if pl["else"] else 0), len(pl["nr"]) + sum(len(rs) for _i, rs, _t in pl["steps"]))


_PRE = None


def _pre_masks():
    """{"AB": the set of dealt orders (bits over `order_perms`) in which A comes before B}."""
    global _PRE
    if _PRE is None:
        pos = [{c: i for i, c in enumerate(o)} for o in order_perms()]
        _PRE = {a + b: sum(1 << k for k in range(BAG) if pos[k][a] < pos[k][b])
                for a in "IJLOSTZ" for b in "IJLOSTZ" if a != b}
    return _PRE


def plan_pc(sec, r, key):
    """Bag-3 PC given built when bag 2 follows the decision list `sec[key]` of card `r` (yachi 2026-11-29: 「定係由最易砌嘅
    形開始先？」): each dealt order goes to the class of the first rule it matches, or to the else class; an order no rule
    decides is not built. Exact: sum(p5 of its class) / (decided orders * 5040); None when nothing is decided."""
    pl = sec[key].get(r["name"])
    if pl is None:
        return None
    pre, full = _pre_masks(), (1 << BAG) - 1
    U, num, den = full, 0, 0
    for cj, _n in pl["nr"]:
        m = full
        for q in cj:
            m &= pre[q]
        U &= ~m
    for i, rs, _t in pl["steps"]:
        for cj, _n in rs:
            m = full
            for q in cj:
                m &= pre[q]
            k = (m & U).bit_count()
            num += k * r["classes"][i][2]
            den += k
            U &= ~m
    if pl["else"]:
        k = U.bit_count()
        num += k * r["classes"][pl["else"][0]][2]
        den += k
    return Fraction(num, den * BAG) if den else None


def pp_diff(d):
    """A signed difference of two rates in percentage points, its size FLOORED like `pct` (so it never reads larger)."""
    if d == 0:
        return None
    return ("+" if d > 0 else "−") + pct(abs(d))[:-1]


def easy_text(C, orders, r):
    """The card's easiest-first line: the list's size, and the PC rate following it against following the best-first
    list, both without 180 (the default the panel opens on)."""
    sec = orders["no180"]
    best, easy = sec["plans"].get(r["name"]), sec["easy"].get(r["name"])
    if best is None or easy is None:
        return C["mem_none"]
    if best == easy:
        return C["easy_same"]
    a, b = plan_pc(sec, r, "plans"), plan_pc(sec, r, "easy")
    if a is None or b is None:
        return C["mem_none"]
    d = pp_diff(b - a)
    m = plan_mem(easy)
    return C["easy_fmt"].format(s=m[0], r=m[1], a=pct(a), b=pct(b), d=C["easy_eq"] if d is None else C["easy_d"].format(d=d))


def mem_text(C, mem):
    return C["mem_none"] if mem is None else C["mem_fmt"].format(s=mem[0], r=mem[1])


@_idmemo
def live(b):
    """The classes some budget ends a deal on (a nonzero delta): the artefact lists every leftover class of every shape
    the board is listed by, and a class no tiling holding the board has gets no deal."""
    ds = [deltas(b, k) for k in BK]
    return [i for i in range(len(b["classes"])) if any(d[i] for d in ds)]


@_idmemo
def holders(cat, b):
    """class index -> the first tiling (of the class's shape) that holds the board, has that leftover and a nonzero count;
    only for the live classes."""
    bs = piece_set(b["pieces"])
    out = {}
    for i in live(b):
        si, left, p5 = b["classes"][i]
        for t in cat[b["shapes"][si]]["til"]:
            if t["B"] > 0 and t["left"] == left and t["p5"] == p5 and bs <= t["set"]:
                out[i] = t
                break
    return out


@_idmemo
def shown_class(b):
    """The class a card draws: the largest share of the joint (delta_inf * p5), the earliest on a tie."""
    d = deltas(b, BK_SET)
    return max(range(len(d)), key=lambda i: (d[i] * b["classes"][i][2], -i))


@_idmemo
def mirror_index(art):
    by = {b["name"]: b for b in art["boards"]}
    for b in art["boards"]:
        m = by[b["mirror"]]
        _need(m["mirror"] == b["name"] and m is not b and mirror_board_key(b) == board_key(m["pieces"]),
              f"board {b['name']}: the mirror is not an involution onto the mirrored pieces")
    return by


def board_key(ps):
    return tuple(sorted((k, tuple(sorted(cs))) for k, cs in ps))


def mirror_board_key(b):
    return board_key(mirror_pieces(b["pieces"]))


ROUTE = {"meisou": "迷走砲", "honeycup": "はちみつ砲", "mountainous2": "山岳積み2号", "stickspin": "stick spin",
         "gamushiro": "ガムシロ積み", "hdgamushiro": "ガムシロ積み（harddrop）", "sdpcspin": "SDPC Spin"}


def route_of(name):
    """The route-page key a shape name starts with (`meisou 2.ideal` -> meisou), else None."""
    w = name.split(" ", 1)[0]
    return w if w in ROUTE else None


# --- bag 1: which named opener's first bag the board is -------------------------------------------------------------
B1_SW = {"J": "L", "L": "J", "S": "Z", "Z": "S"}
B1_WIKI = {"山岳積み2": "山岳積み2号", "山岳積み3": "山岳積み3号"}


def _b1_cells(rows):
    """{(x, y): LETTER} of a drawing, y counted from its bottom row."""
    out = {}
    for i, r in enumerate(rows):
        for x, c in enumerate(r):
            if c not in "-._ ":
                out[(x, len(rows) - 1 - i)] = c.upper()
    return out


def _b1_norm(cells):
    my = min(y for _, y in cells)
    return frozenset(((x, y - my), c) for (x, y), c in cells.items())


def _b1_mirror(cells, swap=True):
    return {(9 - x, y): (B1_SW.get(c, c) if swap else c) for (x, y), c in cells.items()}


def _b1_cat_name(n):
    """`ITO Cannon {JP: 糸砲} / Mountainous Stacking {…}` -> `ITO Cannon / Mountainous Stacking`."""
    return " / ".join(re.sub(r"\s*\{.*?\}", "", part).strip() for part in n.split(" / "))


_B1LIB = {}


def bag1_library(repo=REPO):
    """The library is read from committed files only, so it is built once per process and the SAME list is returned to every
    caller (which is also what lets `bag1_names`' identity memo hit across audits). Callers only iterate it."""
    hit = _B1LIB.get(repo)
    if hit is None:
        hit = _B1LIB[repo] = _bag1_library(repo)
    return hit


def _bag1_library(repo):
    """[(name, source, by_letter, normalised drawing, kind)] of every named opener's bag-1 board, as drawn and mirrored:
    route pages, harddrop's fields, the six harddrop pages in `bag1-harddrop-names.json` and the project's own names in
    `bag1-local-names.json` by letter, Ivan's catalogue by occupancy only. A 24-cell drawing holding a T is a
    `placed` board (the T is one of the six pieces); a 24-cell drawing with NO T, and a 28-cell drawing less its T cells,
    is a `held` board (the six pieces IJLOSZ, the T in hold). A held entry is matched only to held boards."""
    lib = []

    def add(nm, src, by_letter, c, cc_swap=True):
        n = len(c)
        has_t = "T" in c.values()
        if n == 24 and has_t:
            kinds = [("placed", c)]
        elif n == 24:
            kinds = [("held", c)]
        elif n == 28 and has_t:
            kinds = [("held", {p: v for p, v in c.items() if v != "T"})]
        else:
            return None
        for kind, cc0 in kinds:
            if len(cc0) != 24:
                continue
            for cc in (cc0, _b1_mirror(cc0, cc_swap)):
                lib.append((nm, src, by_letter, _b1_norm(cc), kind))
        return True

    for fn in sorted(glob.glob(os.path.join(repo, "pipeline", "openers", "*-routes.json"))):
        key = os.path.basename(fn)[:-len("-routes.json")]
        if key not in ROUTE:
            continue
        with open(fn, encoding="utf-8") as f:
            r = json.load(f)
        for n in r["nodes"]:
            if n.get("bag") != 1 or "rows" not in n:
                continue
            c = _b1_cells(n["rows"])
            add(ROUTE[key].replace("（harddrop）", ""), "route", True, c)
    with open(os.path.join(repo, "pipeline", "openers", "wiki-openers.json"), encoding="utf-8") as f:
        w = json.load(f)
    for op in w["openers"]:
        for fd in op["fields"]:
            add(B1_WIKI.get(op["jp"], op["jp"]), "harddrop", True, _b1_cells(fd["rows"]))
    with open(os.path.join(repo, "pipeline", "openers", "bag1-harddrop-names.json"), encoding="utf-8") as f:
        hb = json.load(f)
    for bd in hb["boards"]:
        # harddrop pages no other source transcribes, each a pinned revision (see the file's `read`)
        if not add(bd["name"], "harddrop", True, _b1_cells(bd["rows"])):
            raise ValueError(f"bag1-harddrop-names.json: {bd['name']} is not a 24- or 28-cell bag-1 board")
    with open(os.path.join(repo, "pipeline", "openers", "bag1-local-names.json"), encoding="utf-8") as f:
        ln = json.load(f)
    for bd in ln["boards"]:
        # names this project chose for first bags no outside source names (see the file's `why`)
        if not add(bd["name"], "local", True, _b1_cells(bd["rows"])):
            raise ValueError(f"bag1-local-names.json: {bd['name']} is not a 24- or 28-cell bag-1 board")
    with open(os.path.join(repo, "pipeline", "openers", "opener-fields.json"), encoding="utf-8") as f:
        o = json.load(f)
    for pg in o["pages"]:
        c = _b1_cells(pg["rows"])
        if len(c) != 24 or any(v == 10 for v in collections.Counter(y for _, y in c).values()):
            continue
        # the catalogue draws occupancy only (no letters), so a 24-cell page is the same shape for either kind
        for kd in KINDS:
            for cc in (c, _b1_mirror(c, False)):
                lib.append((_b1_cat_name(pg["name"]), "catalogue", False, _b1_norm(cc), kd))
    return lib


def _b1_board(b):
    c = {}
    for k, cs in b["pieces"]:
        for i in cs:
            c[(i % 10, i // 10)] = k
    f = _b1_norm(c)
    return f, frozenset(p for p, _ in f)


def bag1_names_ref(b, lib):
    """The reference scan `bag1_names` answers from an index: every library entry compared with the board in turn."""
    f, occ = _b1_board(b)
    ex, same = [], []
    for nm, _src, by_letter, d, kd in lib:
        if kd != b["kind"]:
            continue
        if by_letter and d == f and nm not in ex:
            ex.append(nm)
        elif not by_letter and frozenset(p for p, _ in d) == occ and nm not in same:
            same.append(nm)
    return ex, same


@_idmemo
def _bag1_index(lib):
    """{(kind, drawing): names} of the by-letter entries and {(kind, occupancy): names} of the catalogue ones, each list
    deduplicated in library order, which is the order the reference scan appends in."""
    ex, same = {}, {}
    for nm, _src, by_letter, d, kd in lib:
        if by_letter:
            lst = ex.setdefault((kd, d), [])
        else:
            lst = same.setdefault((kd, frozenset(p for p, _ in d)), [])
        if nm not in lst:
            lst.append(nm)
    return ex, same


@_idmemo
def bag1_names(b, lib):
    """(names whose bag 1 equals the board letter for letter, catalogue names equal by occupancy only), each deduplicated.
    Answered from `_bag1_index`; the selftest holds it equal to `bag1_names_ref` on every board."""
    f, occ = _b1_board(b)
    ix, iy = _bag1_index(lib)
    return list(ix.get((b["kind"], f), ())), list(iy.get((b["kind"], occ), ()))


def routed(cat, b):
    """How many of the board's source (non-mirror) shapes carry a route-page name."""
    return sum(1 for s in b["shapes"] if s < ID_OFFSET and any(route_of(n) for n in cat[s]["names"]))


def rep_key(b, cat):
    return (-routed(cat, b), sum(1 for s in b["shapes"] if s >= ID_OFFSET), -figs(b, BK_SET)[2], b["name"])


@_idmemo
def pairs(art, cat):
    """One entry per mirror pair: (representative, partner). The representative is the board with more source shapes that
    have a route-page name (so the card carries the opener's name), then the one listed by fewer mirror shapes (so the
    drawn source diagram is the one a person recognises), then the higher unlimited joint, then the name."""
    by = mirror_index(art)
    seen, out = set(), []
    for b in art["boards"]:
        if b["name"] in seen:
            continue
        m = by[b["mirror"]]
        seen |= {b["name"], m["name"]}
        r, p = sorted([b, m], key=lambda x: rep_key(x, cat))
        out.append((r, p))
    return out


def swap_keys(b):
    """The board's hold-swap keys: for each placed non-T piece X, (the other pieces with their cells, {X, held}). Two boards
    sharing a key are the same board but one piece, which one board places and the other holds: a hold swap."""
    ps = {k: tuple(sorted(c)) for k, c in b["pieces"]}
    out = set()
    for x in ps:
        if x == "T":
            continue
        out.add((tuple(sorted((k, c) for k, c in ps.items() if k != x)), frozenset({x, b["held"]})))
    return out


def fam_figs(L, k):
    """(built, pc3n, joint) of family layout `L` at budget `k`, exact: built = built_n / 5040^2, joint = pc3_n / 5040^3.
    The artefact's own counts under the joint-maximising policy; the policy is the artefact's `families.policy`."""
    bn, pn = L["num"][k]
    return Fraction(bn, N2), pn, Fraction(pn, N2 * BAG)


def fam_strings(L, k):
    """(built, PC given built, joint) display strings of a family at budget `k`, floored; 未計 where nothing is built."""
    built, n, joint = fam_figs(L, k)
    bn = L["num"][k][0]
    return [pct(built), pct(Fraction(n, bn * BAG)) if bn else "未計", pct(joint)]


@_idmemo
def _pair_index(art):
    """frozenset of a pair's two board names -> its first `families.pairs` entry, once per artefact object."""
    idx = {}
    for P in art["families"]["pairs"]:
        idx.setdefault(frozenset(P["boards"]), P)
    return idx


def pair_of(art, a, b):
    """The artefact's `families.pairs` entry of the mirror pair {a, b}: the policy over the two hands."""
    P = _pair_index(art).get(frozenset((a, b)))
    if P is None:
        raise KeyError((a, b))
    return P


def fl_spans(fmt, L):
    """One span per budget (`data-fl`, the budget bar switches them) of a `fam_line`-shaped sentence over policy counts `L`."""
    return "".join(f'<span data-fl="{k}"{"" if k == BK_SHOWN else " hidden"}>'
                   f'{_esc(fmt.format(a=fam_strings(L, k)[0], b=fam_strings(L, k)[1], c=fam_strings(L, k)[2]))}</span>' for k in BK)


@_idmemo
def families(art, cat):
    """Hold-swap families are the artefact's layouts (`families.list`). Returns (name -> indices of the layouts listing the
    board, name -> its pair's representative board). The artefact is read, never recomputed here: the family counts need the
    bag-1 vectors (`analysis/tst-openers-tp-b1.json`), which the emitter's `--validate` and the test recompute."""
    by_name = {}
    for i, L in enumerate(art["families"]["list"]):
        for n in L["variants"]:
            by_name.setdefault(n, []).append(i)
    rep_of = {}
    for r, p in pairs(art, cat):
        rep_of[r["name"]] = r
        rep_of[p["name"]] = r
    return by_name, rep_of


@_idmemo
def card_layouts(r, m, art, by_name):
    """The layouts of a card's mirror pair, one per mirror class, the best first (larger joint at the opening budget,
    then the lower index)."""
    lst = art["families"]["list"]
    seen = {}
    for i in sorted(set(by_name.get(r["name"], [])) | set(by_name.get(m["name"], []))):
        seen.setdefault(min(i, lst[i]["mirror"]), i)
    return sorted(seen.values(), key=lambda i: (-lst[i]["num"][BK_SET][1], i))


def fam_block(r, m, fam, rkmap, cat, art, PR):
    """The card's best family: each variant's own joint per budget, its rank and the orders the policy gives it, then the
    family's own line. A variant the pruning dropped (an extra board) prints its own joint, no rank and no link."""
    C = PR["card"]
    by_name, rep_of = fam
    idx = card_layouts(r, m, art, by_name)
    if not idx:
        return ""
    lst = art["families"]["list"]
    L = lst[idx[0]]
    byn = all_boards(art)
    sfx = art["mirror"]["suffix"]
    head = "".join(f"<th>{_esc(h)}</th>" for h in C["fam_cols"])

    def spans(vals):
        return "".join(f'<span data-fl="{k}"{"" if k == BK_SHOWN else " hidden"}>{v}</span>' for k, v in zip(BK, vals))
    rows = []
    for j, vn in enumerate(L["variants"]):
        v = byn[vn]
        rep = rep_of.get(vn, v)
        rk = rkmap.get(rep["name"], "–")
        if v is not rep:
            rk = C["fam_mirror"].format(rk=rk)
        nm = _esc(board_title(cat, v, sfx, PR))
        if rep["name"] in rkmap and rep is not r:
            nm = f'<a href="#c{rep["name"]}">{nm}</a>'
        rows.append(f'<tr data-fv="{vn}"><td>{nm}</td>'
                    + "".join(f'<td class="num" data-fg="{k}">{pct(figs(v, k)[2])}</td>' for k in BK)
                    + f'<td class="num" data-fr="1">{rk}</td>'
                    + f'<td class="num" data-fp="1">{spans([L["pick"][k][j] for k in BK])}</td></tr>')
    rows.append(f'<tr data-ffam="1"><td><b>{_esc(C["fam_row"])}</b></td>'
                + "".join(f'<td class="num" data-ff="{k}">{fam_strings(L, k)[2]}</td>' for k in BK)
                + '<td class="num"></td>'
                + f'<td class="num" data-fs="1">{spans([sum(L["pick"][k]) for k in BK])}</td></tr>')
    line = "".join(f'<span data-fl="{k}"{"" if k == BK_SHOWN else " hidden"}>{_esc(C["fam_line"].format(a=fam_strings(L, k)[0], b=fam_strings(L, k)[1], c=fam_strings(L, k)[2]))}</span>'
                   for k in BK)
    both = f'<p class="sm fboth" data-fboth="1">{fl_spans(C["fam_both"], L["both"])}</p>'
    other = f'<p class="muted sm" data-fother="1">{_esc(C["fam_other"].format(n=len(idx) - 1))}</p>' if len(idx) > 1 else ""
    return (f'<details class="fam" data-fam="{idx[0]}"><summary>{_esc(C["fam_summary"].format(n=len(L["variants"])))}</summary>'
            f'<p class="muted sm">{_esc(C["fam_note"])}</p>'
            f'<div class="p3w"><table class="p3"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
            f'<p class="muted sm" data-fline="1">{line}</p>{both}{other}</details>')


def threshold(art):
    return Fraction(*art["prune"]["threshold"])


CARD_MIN = Fraction(3, 5)      # a pair gets a card above this two-hand joint (unlimited soft drop)
MODES = ("both", "one")        # both = the policy over the board and its mirror; one = the representative board alone


def rank_floor(art):
    """The joint above which a TWO-HAND rank is certified complete. The artefact prunes per board; a pair whose boards were
    both pruned is uncounted yet can reach twice the threshold (its two hands each at the bound), so until the counter prunes
    by pair (`prune.by == "pair"`) the floor is min(1, 2 x threshold); then it is the threshold itself."""
    th = threshold(art)
    return th if art["prune"].get("by") == "pair" else min(Fraction(1), 2 * th)


def pair_figs(art, r, p, k):
    """(built, pc3n, joint) of the pair {r, p} at budget `k` under the two-hand policy (the artefact's `families.pairs`):
    built = built_n / 5040^2, joint = pc3_n / 5040^3."""
    bn, pn = pair_of(art, r["name"], p["name"])["num"][k]
    return Fraction(bn, N2), pn, Fraction(pn, N2 * BAG)


def pair_joint(art, r, p, k):
    return pair_figs(art, r, p, k)[2]


@_idmemo
def ranked_all(art, cat):
    """Every pair whose two-hand joint (unlimited soft drop) is above the pruning threshold, best first, ties by the
    representative's name. Above the threshold every board of the pair that could matter was counted."""
    th = threshold(art)
    rows = [(r, p) for r, p in pairs(art, cat) if pair_joint(art, r, p, BK_SET) > th]
    rows.sort(key=lambda x: (-pair_joint(art, x[0], x[1], BK_SET), x[0]["name"]))
    return rows


def learn_names(Ss):
    """Every board name a learn-these-boards set lists: the exact and greedy ladders of 1-5 boards at every budget and the
    fixed set, over each sets dict in `Ss` (each with `budgets` and `fixed`). A ranked pair holding one gets a card even at or
    below CARD_MIN, so every board the sets and the learn page tell a player to learn has its build, rule and worked PCs
    (yachi 2026-12-04, on boards drawn 「排行冇卡」 in the ladders: 「都冇卡，點學呢？」)."""
    out = set()
    for S in Ss:
        for bk in BK:
            for k in (1, 2, 3, 4, 5):
                out.update(x["name"] for x in _members(S, bk, k)["boards"])
        out.update(x["name"] for x in S["fixed"]["boards"])
    return out


def is_card(art, r, p):
    """A ranked pair gets a card above CARD_MIN, or when a learn set lists either of its boards (`art["learn"]`)."""
    ln = art.get("learn", ())
    return pair_joint(art, r, p, BK_SET) > CARD_MIN or r["name"] in ln or p["name"] in ln


@_idmemo
def ranked(art, cat):
    """The CARDS: the ranked pairs whose two-hand joint (unlimited soft drop) is above CARD_MIN, and the learn-set pairs
    below it (`is_card`), in `ranked_all`'s order."""
    return [(r, p) for r, p in ranked_all(art, cat) if is_card(art, r, p)]


@_idmemo
def mid(art, cat):
    """The ranked pairs with no card: above the threshold, at or below CARD_MIN and in no learn set. Listed in a folded table."""
    return [(r, p) for r, p in ranked_all(art, cat) if not is_card(art, r, p)]


@_idmemo
def card_ra(art, cat):
    """Every ranked pair, the cards first (`ranked`, then `mid`): the order `rank_data` reads, whose ranks do not depend on
    it and whose card orders are by position among the first len(ranked) entries."""
    return ranked(art, cat) + mid(art, cat)


@_idmemo
def unranked(art, cat):
    th = threshold(art)
    return [(r, p) for r, p in pairs(art, cat) if pair_joint(art, r, p, BK_SET) <= th]


@_idmemo
def rank_data(art, RA, nc=None):
    """mode -> (rank strings, card orders), each budget -> a list. The ranks are by position in `RA` (every ranked pair): 1 + the
    number of pairs with a strictly larger joint at that budget, printed only above the floor (both: the two-hand joint above
    `rank_floor`; one: the representative's own joint above the threshold). The orders are by position among the first `nc`
    entries (the cards): a stable sort by (-joint, position)."""
    nc = len(RA) if nc is None else nc
    th, fl = threshold(art), rank_floor(art)
    out = {}
    for mode in MODES:
        rk, od = {}, {}
        for k in BK:
            j = [pair_joint(art, r, p, k) if mode == "both" else figs(r, k)[2] for r, p in RA]
            lim = fl if mode == "both" else th
            neg = sorted(-x for x in j)  # bisect_left(neg, -v) = how many joints are strictly larger than v
            rk[k] = [("#" + str(1 + bisect.bisect_left(neg, -j[i]))) if j[i] > lim else "–" for i in range(len(RA))]
            pos = sorted(range(nc), key=lambda i: (-j[i], i))
            inv = [0] * nc
            for at, i in enumerate(pos):
                inv[i] = at
            od[k] = inv
        out[mode] = (rk, od)
    return out


def card_rows(cat, b):
    """The detail rows of a card: per class its drawn tiling (bag-1 pieces solid, bag-2 lowercase), the shape's first name,
    the leftover, p5 and the share of all N2 deals that END on the class per budget (floored)."""
    bs = piece_set(b["pieces"])
    hd = holders(cat, b)
    ds = {k: deltas(b, k) for k in BK}
    rows = []
    for i in live(b):
        si, left, p5 = b["classes"][i]
        if i not in hd:
            raise ValueError(f"{b['name']}: live class {i} has no tiling holding the board")
        t = hd[i]
        rows.append([grid(t, bs), cat[b["shapes"][si]]["names"][0], left or "–", pct(Fraction(p5, BAG)),
                     *[pct(Fraction(ds[k][i], N2)) for k in BK]])
    return rows


def grid(t, bs):
    g = {}
    for k, cs in t["pieces"]:
        mine = (k, tuple(sorted(cs))) in bs
        for c in cs:
            g[c] = k if mine else k.lower()
    H = max(g) // 10 + 1
    return "".join("".join(g.get(y * 10 + x, ".") for x in range(10)) for y in range(H - 1, -1, -1))


def counts_line(b, k, C):
    """The counts under a card's figures at budget `k`: deals that build a shape, and the bag-3 PC fraction (exact ints)."""
    cum = b["cum"][k][-1]
    n = sum(d * p5 for d, (_s, _l, p5) in zip(deltas(b, k), b["classes"]))
    return C["counts"].format(bk=C["bk_" + k], cum=f"{cum:,}", n2=f"{N2:,}", p3n=f"{n:,}", p3d=f"{cum * BAG:,}")


CL_KEYS = ("od_title", "od_n", "od_n0", "od_held", "od_how", "od_before", "od_and", "od_count", "od_rmore", "od_note", "pl_title", "pl_if", "pl_or", "pl_then", "pl_else", "pl_always", "pl_open", "pl_none", "pl_nr", "pl_none_open", "pl_here", "pl_tile", "pl_r180", "pl_n180", "pl_best", "pl_easy", "pl_easy_note", "pl_simple", "pl_simple_note", "sp_if", "sp_any", "sp_else", "sp_open", "sp_none", "sp_pc", "pl_full", "pl_n180_note", "pl_n180_none", "pcx_b3", "pcx_left", "pcx_deal3", "pcx_hold", "pcx_none3",
           "cl_hint", "bo_title", "bo_note", "bo_b1", "bo_rest", "bo_tst", "bo_t180", "bo_o180", "bo_sd", "bo_step", "bo_first", "bo_prev", "bo_next",
           "bo_last", "bo_pc", "bo_pc_note", "bo_none", "bo_nobuild", "an_v3", "an_play", "an_pause", "an_speed",
           "an_slow", "an_mid", "an_fast", "an_seek", "an_clear", "an_left", "an_pcg", "an_pc_step", "an_pc_done", "an_static")


def tst_cells(s):
    """The T's cells of shape `s` (y*10+x, y=0 the floor), sorted."""
    return sorted(y * 10 + x for x, y in s["tst"])


def px_entry(rows, left, ex):
    """The island's worked PC of one line: residue rows, leftover, and per example its deal, height, the placed cells in the
    original frame ([x, y, piece, step]) and the plan's steps."""
    def one(deal, d, h, plan):
        placed, _ = OP.replay(rows, left, deal, h, plan)
        return [d, h, sorted([x, y, p, n] for (x, y), (p, n) in placed.items()), [[st[0], list(st[1]), int(st[2])] + list(st[3:5]) for st in plan]]
    b3 = ex and ex["b3"]
    return dict(r=list(rows), l=left,
                b3=one(b3["deal"], [b3["deal"]], b3["h"], b3["plan"]) if b3 else None)


@_idmemo
def build_data(art, cat, R, PR, builds, pcxd, orders, pt=None, spin=None, atk=None):
    RD = rank_data(art, card_ra(art, cat), len(R))
    AR = {k: atk_rank(R, atk["rows"], k) for k in BK} if atk is not None else None
    cards, px = {}, {}
    for n, (r, _p) in enumerate(R):
        s = cat[r["shapes"][r["classes"][shown_class(r)][0]]]
        lv = live(r)
        bb, xx, oo, o1 = [], [], [], []
        for i in lv:
            si, left, p5 = r["classes"][i]
            b = builds.get(f'{r["name"]}#{i}')
            bb.append(([[[k, list(c), sd] for k, c, sd in b["order"]], b["sd"]]
                       + ([2] if b.get("order180") else [1] if b.get("tst") is False else []))
                      if b else None)
            ln = class_line(cat, r, i)
            xx.append([tst_cells(cat[r["shapes"][si]]), ln, int(p5 >= BAG)])
            ky = f'{r["name"]}#{i}'
            nv = orders["orders"].get(ky, {}).get("n")
            if nv:
                oo.append([nv[0], nv[3], r["held"]])
            else:
                oo.append(None)
            n1 = orders["no180"]["orders"].get(ky, {}).get("n")
            o1.append([n1[0], n1[3], r["held"]] if n1 else None)
            if ln not in px:
                px[ln] = px_entry(cat[r["shapes"][si]]["rows"], left, pcxd.get(ln))
        cards[r["name"]] = dict(tst=s["tst"], f=strings(r), rk={m: {k: RD[m][0][k][n] for k in BK} for m in MODES}, o={m: {k: RD[m][1][k][n] for k in BK} for m in MODES},
                                t=card_rows(cat, r), n1=len(r["pieces"]), b=bb, x=xx, d=oo, pl=card_plan(orders, r),
                                ple=card_plan(orders, r, "easy"), d1=o1, pl1=card_plan(orders["no180"], r),
                                pl1e=card_plan(orders["no180"], r, "easy"), sp=card_simple(orders, r),
                                sp1=card_simple(orders["no180"], r), kind=r["kind"],
                                cnt={k: counts_line(r, k, PR["card"]) for k in BK})
        if pt is not None:
            cards[r["name"]]["ft"] = tstrings(r, pt[r["name"]])
        if atk is not None:
            cards[r["name"]]["ak"] = atk_strings(r, atk["rows"][r["name"]])
            cards[r["name"]]["ar"] = {k: AR[k][0][n] for k in BK}
            cards[r["name"]]["ao"] = {k: AR[k][1][n] for k in BK}
    return dict(labels=PR["labels"], bk=BK, filter_default=PR["pos_centre"], kind_default=KIND_DEFAULT, sd_default=BK_SHOWN, hand_default=HAND_DEFAULT, sort_default=SORT_DEFAULT, cards=cards, px=px,
                cl={k: PR["card"][k + "_no180" if spin == "no180" and k + "_no180" in PR["card"] else k] for k in CL_KEYS})


# ------------------------------------------------------------------ pcx lines

def shown_line(cat, b):
    """`rows|left` of the card's drawn class: the shape's residue rows and the leftover."""
    i = shown_class(b)
    s = cat[b["shapes"][b["classes"][i][0]]]
    return ",".join(map(str, s["rows"])) + "|" + b["classes"][i][1]


def class_line(cat, b, i):
    """`rows|left` of class `i` of board `b`: its shape's residue rows and the leftover."""
    s = cat[b["shapes"][b["classes"][i][0]]]
    return ",".join(map(str, s["rows"])) + "|" + b["classes"][i][1]


EDGE_COLS = (1, 8)
EDGE_RULE = ("a board is left out of the learn-these-boards search when any of its live classes ends on a TST whose stem stands in "
             "column 1 or 8 (0-based, the C-Spin hard against the wall)")


def tst_stem(s):
    """The column holding three of the stood T's four cells."""
    xs = [x for x, _ in s["tst"]]
    return max(set(xs), key=xs.count)


def edge_cspin(cat, b):
    """True when some live class of `b` ends on a TST against the wall (stem column in EDGE_COLS)."""
    return any(tst_stem(cat[b["shapes"][b["classes"][i][0]]]) in EDGE_COLS for i in live(b))


def pcx_lines(art=None, repo=REPO, tag=""):
    """The worked-PC line of every live class of every ranked card (the shown one first), unique, in card order
    (`emit-tst-pc-examples.py --tp` solves these)."""
    a, cat = load_inputs(repo, tag)
    seen, out = set(), []
    for r, _ in ranked(art or a, cat):
        for ln in [shown_line(cat, r)] + [class_line(cat, r, i) for i in live(r)]:
            if ln not in seen:
                seen.add(ln)
                out.append(ln)
    return out


# ------------------------------------------------------------------ drawing

def svg2(cells, H, cs=15, tst=()):
    """`tst_openers_page.svg` with lower-case letters (bag-2 pieces) drawn lighter than the upper-case bag-1 ones."""
    W = 10
    r = [f'<svg class="board" width="{W * cs}" height="{H * cs}" viewBox="0 0 {W * cs} {H * cs}" role="img">',
         f'<rect width="{W * cs}" height="{H * cs}" fill="var(--well)"/>']
    for x in range(W):
        for y in range(H):
            r.append(f'<rect x="{x * cs + .5}" y="{(H - 1 - y) * cs + .5}" width="{cs - 1}" height="{cs - 1}" fill="var(--grid)"/>')
    for (x, y), k in cells.items():
        op = "" if k.isupper() else ' opacity=".55"'
        r.append(f'<rect x="{x * cs + .5}" y="{(H - 1 - y) * cs + .5}" width="{cs - 1}" height="{cs - 1}" '
                 f'fill="{OP.COL.get(k.upper(), "#8a8f9c")}"{op}/>')
    for (x, y) in tst:
        r.append(f'<rect x="{x * cs + 2}" y="{(H - 1 - y) * cs + 2}" width="{cs - 4}" height="{cs - 4}" fill="none" '
                 f'stroke="#c77dff" stroke-width="2" stroke-dasharray="3 2"/>')
    r.append("</svg>")
    return "".join(r)


def mirror_line(b, m, C):
    """The mirror board's line: `same` when its four-budget figures equal the card's, else its own figures per budget."""
    fb, fm = strings(b), strings(m)
    if fb == fm:
        return f'<div class="muted sm mir" data-same="1">{_esc(C["mirror_same"].format(name=m["name"]))}</div>'
    parts = "".join(f'{_esc(C["bk_" + k])} <b data-m="{k}">{_esc(" · ".join(fm[k]))}</b>　' for k in BK)
    return (f'<div class="muted sm mir" data-same="0">{_esc(C["mirror_diff"].format(name=m["name"]))} {parts}</div>')


def pcx3(rows, left, ex, C):
    """The folded worked-PC section of one card: the bag-3 example only (this page counts no 4th bag). The figure and its
    parts are the shared `OP.pcx_block`, so the held page's and this page's audit read one markup."""
    lf = C["pcx_left"].format(left=left) if left else ""
    if ex["b3"] is None:
        part = f'<p class="muted sm">{_esc(C["pcx_none3"])}</p>'
    else:
        d = ex["b3"]["deal"]
        part = OP.pcx_block(rows, left, d, ex["b3"], C["pcx_b3"], lf + C["pcx_deal3"].format(d=d), C)
    return (f'<details class="pcx" data-line="{_esc(ex["line"])}"><summary>{_esc(C["pcx"])}</summary>'
            f'<p class="muted sm">{_esc(C["pcx_note"])}</p><div class="pcxb">{part}</div></details>')


def card(rkt, r, m, cat, art, PR, pcxd, famh="", pt=None, orders=None, vecs=None, at=None):
    C = PR["card"]
    ci = shown_class(r)
    si, left, p5 = r["classes"][ci]
    s = cat[r["shapes"][si]]
    t = holders(cat, r)[ci]
    bs = piece_set(r["pieces"])
    cells = {}
    for k, cs in t["pieces"]:
        for c in cs:
            cells[(c % 10, c // 10)] = k if (k, tuple(sorted(cs))) in bs else k.lower()
    H = max(y for x, y in cells) + 1
    tst = [tuple(x) for x in s["tst"]]
    b1 = {}
    for k, cs in r["pieces"]:
        for c in cs:
            b1[(c % 10, c // 10)] = k
    res = {(x, y): "G" for y, row in enumerate(s["rows"]) for x in range(10) if row >> x & 1}
    d = OP.dist(s)
    pos = PR["pos_centre"] if d >= WALL else PR["pos_wall"]
    fs = strings(r)[BK_SHOWN]
    sd = strings(r)
    built, pc3n, _j = figs(r, BK_SHOWN)
    cnt = counts_line(r, BK_SHOWN, C)
    shown = _esc(board_title(cat, r, art["mirror"]["suffix"], PR))
    me = title_parts(cat, r, art["mirror"]["suffix"])[2]
    line = C["pos_line"].format(pos=pos, d=d, cells=len(s["cells"]), left=left or C["no_left"], nc=len(live(r)),
                                ns=len(r["shapes"]))
    rows = s["rows"]
    sline = ",".join(map(str, rows)) + "|" + left
    pcx = ""
    if sline in pcxd:
        pcx = pcx3(rows, left, pcxd[sline], C)
    ft = tstrings(r, pt)[BK_SHOWN]
    eas = "".join(f'<b class="num" data-fl="{k}" data-ea="{k}"{"" if k == BK_SHOWN else " hidden"}>{v}</b>' for k, v in attack_lb(r, pt).items())
    mem = mem_text(C, plan_mem(orders["no180"]["plans"].get(r["name"])))
    A = PR["atk"]
    ak = atk_strings(r, at)[BK_SHOWN]
    atkrow = (f'<span class="j atk">{_esc(A["row_ex"])} <b class="num" data-f="aex">{_esc(ak[0])}</b> {_esc(A["unit"])}</span>'
              f'<span class="atk">{_esc(A["row_sh"])} <b class="num" data-f="ash">{_esc(ak[1])}</b></span>'
              f'<span class="atk">{_esc(A["row_fail"])} <b class="num" data-f="afl">{_esc(ak[2])}</b> {_esc(A["unit"])}</span>'
              f'<span class="atk">{_esc(A["row_free"])} <b class="num" data-f="afr">{_esc(ak[3])}</b> {_esc(A["unit"])}</span>')
    one = C["one_row_held"] if r["kind"] == "held" else C["one_row"].format(held=r["held"])
    stats = (f'<span class="onel">{_esc(one)}</span>'
             f'<span>{C["two"]} <b class="num" data-f="two">{fs[0]}</b></span>'
             f'<span>{C["pc3"]} <b class="num" data-f="pc3">{_esc(fs[1])}</b></span>'
             f'<span class="j">{C["joint"]} <b class="num" data-f="joint">{fs[2]}</b></span>'
             f'<span>{C["tsd"]} <b class="num" data-f="tsd">{_esc(ft[0])}</b></span>'
             f'<span class="j">{C["tsdj"]} <b class="num" data-f="tsdj">{ft[1]}</b></span>'
             f'<span>{C["ea"]} {eas} {C["ea_unit"]}</span>'
             f'{atkrow}'
             f'<span>{C["mem"]} <b data-mem="1">{_esc(mem)}</b></span>'
             f'<span>{C["easy"]} <b data-easy="1">{_esc(easy_text(C, orders, r))}</b></span>')
    sdl = " · ".join(f'{_esc(C["bk_" + k])} <b class="num" data-f="sd{k}">{sd[k][2]}</b>' for k in ("0", "1", "2"))
    b1t = C["b1_title_held"] if r["kind"] == "held" else C["b1_title"].format(held=r["held"])
    return (f'<article class="card{" me" if me else ""}" data-pos="{pos}" data-card="{r["name"]}" data-rk="{rkt}" data-kind="{r["kind"]}" id="c{r["name"]}">'
            f'<div class="rk num">{rkt}</div>\n'
            f'<div class="bd">{svg2(cells, max(H, 8), 15, tst)}<div class="smalls">'
            f'<div class="small"><div class="lab">{_esc(b1t)}</div>{OP.svg(b1, max(4, max(y for x, y in b1) + 1), 9)}</div>'
            f'<div class="small"><div class="lab">{_esc(C["left_title"])}</div>{OP.svg(res, max(4, len(rows)), 9)}</div></div></div>\n'
            f'<div class="meta"><span class="kc kc-{r["kind"]}" data-kc="1">{_esc(C["kind_" + r["kind"]])}</span><div class="src">{shown}</div>\n'
            f'<div class="pairl"><div class="ph">{_esc(C["both_row"])}</div><div data-pair="1">{fl_spans(C["pair_line"], pair_of(art, r["name"], m["name"]))}</div></div>\n'
            f'<div class="stats sm">{stats}</div>\n'
            f'<div class="muted sm sdl">{_esc(C["sd_line"])} {sdl}</div>\n'
            f'<div class="muted sm cnt" data-cnt="1">{_esc(cnt)}</div>\n'
            f'<div class="muted sm">{_esc(line)}</div>\n{b1_line(r, C)}{b1r_line(r, m, vecs, C)}{mirror_line(r, m, C)}\n{famh}{pcx}'
            f'<details data-s="{r["name"]}"><summary>{_esc(C["details"].format(nc=len(live(r))))}</summary><div class="tl"></div></details>'
            f'</div></article>')


def b1_line(b, C):
    """The card's bag-1 sentence: the openers whose bag 1 this board is, else the catalogue pages of the same shape."""
    ex, same = b["b1"]
    if ex:
        t = C["b1_exact"].format(n="、".join(ex))
        if same:
            t += C["b1_also"].format(n="；".join(same))
    elif same:
        t = C["b1_same"].format(n="；".join(same))
    else:
        t = C["b1_none"]
    return f'<div class="muted sm b1" data-b1="{_esc("|".join(ex))}" data-b1s="{_esc("|".join(same))}">{_esc(t)}</div>\n'
def b1_masks(v, k):
    """The dealt bag-1 orders (bits over `order_perms`) whose bag 1 builds the board with at most `k` soft drops, read off
    the board's first-bag cost vector (one char per order: the least soft-drop cost capped at 9, or '.' for no build)."""
    lim = 9 if k == "inf" else int(k)
    return sum(1 << i for i, c in enumerate(v) if c != "." and int(c) <= lim)


def b1_rule(va, vb, k):
    """Which hand to build bag 1 in (yachi 2026-11-30: 「Opening 講咩條件先砌到」): with the board's and its mirror's
    first-bag vectors, the ONE precedence 「x dealt before y」 that sends each order to the board when it holds and to the
    mirror when not, chosen to cover the most orders (ties: the first pair in IJLOSTZ order). When one hand alone covers
    every order either hand builds, no rule: ("this" or "mirror"). Returns (kind, x, y, cov, either)."""
    a, b = b1_masks(va, k), b1_masks(vb, k)
    e = (a | b).bit_count()
    if a.bit_count() == e:
        return ("this", "", "", e, e)
    if b.bit_count() == e:
        return ("mirror", "", "", e, e)
    pre = _pre_masks()
    best = None
    for x in "IJLOSTZ":
        for y in "IJLOSTZ":
            if x != y:
                c = ((pre[x + y] & a) | (pre[y + x] & b)).bit_count()
                if best is None or c > best[0]:
                    best = (c, x, y)
    return ("rule", best[1], best[2], best[0], e)


def b1r_text(C, rule, h, hm):
    kind, x, y, cov, e = rule
    if kind == "this":
        t = C["b1r_this"].format(h=h)
    elif kind == "mirror":
        t = C["b1r_mirror"].format(hm=hm)
    else:
        t = C["b1r_rule"].format(x=x, y=y, h=h, hm=hm)
    t += C["b1r_cov"].format(c=cov, n=BAG)
    if cov < e:
        t += C["b1r_gap"].format(e=e)
    if e < BAG:
        t += C["b1r_none"].format(n=BAG - e)
    return t + C["b1r_end"]


def b1r_line(r, m, vecs, C):
    """The card's bag-1 hand line, one span per soft-drop budget (the budget bar shows one)."""
    va, vb = vecs[r["name"]], vecs[m["name"]]
    out = []
    for k in BK:
        rule = b1_rule(va, vb, k)
        t = C["b1r_lead"] + b1r_text(C, rule, r["held"], m["held"])
        out.append(f'<span data-fl="{k}" data-b1r="{rule[0]},{rule[1]},{rule[2]},{rule[3]},{rule[4]}"'
                   f'{"" if k == BK_SHOWN else " hidden"}>{_esc(t)}</span>')
    return f'<div class="sm b1r">{"".join(out)}</div>\n'


ROUTE_FAMILY = {"hdgamushiro": "gamushiro"}   # one opener drawn by two sites: counted once, ガムシロ積み named first


def title_parts(cat, b, sfx):
    """(route openers' Japanese names, other names, has yachi's own shape) over ALL the board's shapes; a mirror shape's name
    loses the mirror suffix so it counts as its original. Routes are ordered: an opener whose bag 1 this board IS first, then
    by how many of the board's shapes carry that opener (so one stray shape of another route does not name the board), then
    ROUTE order."""
    routes, others, me, cnt = [], [], False, {}
    for sid in b["shapes"]:
        seen = set()
        for n in (cat[sid]["names"] if sid in cat else []):
            n = n[:-len(sfx)] if sfx and n.endswith(sfx) else n
            if n.strip() == "yachi":
                me = True
                continue
            k = route_of(n)
            if k:
                f = ROUTE_FAMILY.get(k, k)
                if f not in seen:
                    seen.add(f)
                    cnt[f] = cnt.get(f, 0) + 1
                if k not in routes:
                    routes.append(k)
            elif n not in others:
                others.append(n)
    b1 = set(b["b1"][0])
    routes.sort(key=lambda k: (ROUTE[k] not in b1, -cnt[ROUTE_FAMILY.get(k, k)], list(ROUTE).index(k)))
    return [ROUTE[k] for k in routes], others, me


def b1_tag(b, PR):
    """The bag-1 tag every drawn board carries (yachi 2026-12-04: 「有1巡地方都show 返opening 名」): the openers whose bag 1
    this board is, letter for letter, else the catalogue pages of the same shape, else that no catalogued opener has it.
    Reads the board's `b1` (set by `load_inputs` on every kept and extra board); a board without one is a build error."""
    ex, same = b["b1"]
    if ex:
        return PR["b1_prefix"].format(n="、".join(ex))
    return PR["b1_prefix_same"].format(n="、".join(same)) if same else PR["b1_prefix_none"]


def b1_tags(by, ms, PR):
    """[(board, tag)] for a drawn pair: ONE entry, the first hand's. A board and its mirror always carry the same names (the
    library holds every opener in both hands), which `b1_tags_bad` re-checks from the library rather than assuming."""
    return [(ms[0], b1_tag(by[ms[0]], PR))]


def b1_tags_html(by, ms, PR):
    out = []
    for x, t in b1_tags(by, ms, PR):
        cls = "muted sm b1t" if t == PR["b1_prefix_none"] else "sm b1t"
        out.append(f'<div class="{cls}" data-b1t="{x}">{_esc(t)}</div>')
    return "".join(out)


_B1T = re.compile(r'<div class="((?:muted )?sm b1t)" data-b1t="(\w+)">([^<]*)</div>')


def b1_tags_bad(fb, by, ms, PR):
    """Empty when the drawn pair's bag-1 tag is the one recomputed from the bag-1 library (not from the cached `b1`), both
    hands of the pair recompute to the same names, and a nameless tag is muted and a named one is not."""
    lib = bag1_library()
    recs = [bag1_names(by[x], lib) for x in ms]
    bad = []
    if any(r != recs[0] for r in recs):
        bad.append(f"the two hands {ms} carry different bag-1 names {recs}")
    want = [(ms[0], b1_tag({"b1": recs[0]}, PR))]
    got = [(x, html.unescape(t)) for _c, x, t in _B1T.findall(fb)]
    if got != want:
        bad.append(f"bag-1 tags {got}, expected {want}")
    for c, _x, t in _B1T.findall(fb):
        if (c == "muted sm b1t") != (html.unescape(t) == PR["b1_prefix_none"]):
            bad.append(f"bag-1 tag {t} styled {c}")
    return bad


def board_title(cat, b, sfx, PR):
    """The card's title: named route openers first, then the other names (two at most), then `等 N 個圖`, then the hold."""
    rt, ot, me = title_parts(cat, b, sfx)
    names = rt + ot
    shown = names[:4]
    more = PR["names_more"].format(c=len(names)) if len(names) > len(shown) else ""
    if me:
        shown = shown[:3] + [PR["me_name"]]
    ex, same = b["b1"]
    pre = PR["b1_prefix"].format(n="、".join(ex)) if ex else (PR["b1_prefix_same"].format(n="、".join(same)) if same else "")
    body = ", ".join(shown) + more
    # The names are of the two-bag FINISH shapes the board's tilings match, never of its bag 1 (that is `pre`), so they say so:
    # a route opener's name alone read as "this board is that opener" (yachi on t994, 2026-11-29: 「呢個opening唔係はちみつ砲」).
    body = PR["finish_prefix"].format(n=body) if body else body
    return pre + body + PR["card"]["hold_tag"].format(held=b["held"])


def top_table(art, cat, R, PR):
    T = PR["sd_table"]
    RD = rank_data(art, card_ra(art, cat), len(R))
    rk = RD["both"][0]
    order = sorted(range(len(R)), key=lambda i: (-pair_joint(art, R[i][0], R[i][1], TABLE_BK), i))[:TABLE_SHOWN]
    head = "".join(f"<th>{_esc(h)}</th>" for h in T["cols"])
    body = []
    for n, i in enumerate(order, 1):
        r, p = R[i]
        sh = board_title(cat, r, art["mirror"]["suffix"], PR)
        body.append(f'<tr data-p3="{r["name"]}"><td class="num">{n}</td><td><a href="#c{r["name"]}">{_esc(sh)}</a></td>'
                    + "".join(f'<td class="num{" j3" if k == TABLE_BK else ""}" data-g="{k}">{pct(pair_joint(art, r, p, k))}</td>' for k in BK)
                    + f'<td class="num" data-g="main">{rk[BK_SHOWN][i]}</td>'
                    + f'<td class="num" data-g="one">{pct(figs(r, TABLE_BK)[2])}</td></tr>')
    return [f'<h2>{_esc(T["h2"])}</h2>', f'<p class="muted">{T["note"].format(shown=TABLE_SHOWN, floor=floor_text(art))}</p>',
            f'<div class="p3w"><table class="p3"><thead><tr>{head}</tr></thead><tbody>', *body, "</tbody></table></div>"]


def mid_table(art, cat, M, PR, base):
    """The folded table of the ranked pairs below the cards' line (`base` = how many cards precede them in `ranked_all`)."""
    T = PR["mid_table"]
    rk = rank_data(art, card_ra(art, cat), base)["both"][0]
    head = "".join(f"<th>{_esc(h)}</th>" for h in T["cols"])
    body = []
    for j, (r, p) in enumerate(M):
        sh = board_title(cat, r, art["mirror"]["suffix"], PR)
        body.append(f'<tr data-mid="{r["name"]}"><td>{_esc(sh)}</td>'
                    + "".join(f'<td class="num" data-g="{k}">{pct(pair_joint(art, r, p, k))}</td>' for k in BK)
                    + f'<td class="num" data-g="main">{rk[BK_SHOWN][base + j]}</td>'
                    + f'<td class="num" data-g="one">{pct(figs(r, BK_SET)[2])}</td></tr>')
    return [f'<details class="inc mid"><summary><b>{_esc(T["summary"].format(n=len(M), cmin=card_min_text(), thr=thr_text(art)))}</b></summary>',
            f'<p class="muted sm">{T["note"].format(floor=floor_text(art), thr=thr_text(art), cmin=card_min_text())}</p>',
            f'<div class="p3w"><table class="p3"><thead><tr>{head}</tr></thead><tbody>', *body, "</tbody></table></div></details>"]


def inc_table(art, cat, U, PR):
    T = PR["inc_table"]
    head = "".join(f"<th>{_esc(h)}</th>" for h in T["cols"])
    body = []
    for r, p in U:
        sh = board_title(cat, r, art["mirror"]["suffix"], PR)
        body.append(f'<tr data-inc="{r["name"]}"><td>{_esc(sh)}</td>'
                    + "".join(f'<td class="num" data-g="{k}">{pct(pair_joint(art, r, p, k))}</td>' for k in BK) + "</tr>")
    return [f'<details class="inc"><summary><b>{_esc(T["summary"].format(n=len(U)))}</b></summary>',
            f'<p class="muted sm">{T["note"].format(thr=thr_text(art), floor=floor_text(art))}</p>',
            f'<div class="p3w"><table class="p3"><thead><tr>{head}</tr></thead><tbody>', *body, "</tbody></table></div></details>"]


def thr_text(art):
    return f"{float(threshold(art)) * 100:g}%"


def floor_text(art):
    return f"{float(rank_floor(art)) * 100:g}%"


def card_min_text():
    return f"{float(CARD_MIN) * 100:g}%"


def kind_counts(R):
    """kind -> how many ranked cards (mirror pairs) are of it."""
    return {k: sum(1 for r, _ in R if r["kind"] == k) for k in KINDS}


def pr_figs(art):
    """The printed pruning figures by `data-pr` key, from the artefact: the totals and each kind's boards and kept."""
    pr = art["prune"]
    kd = pr["kinds"]
    return {"boards_total": pr["boards_total"], "kept": pr["kept"],
            "boards_placed": kd["placed"][0], "kept_placed": kd["placed"][1],
            "boards_held": kd["held"][0], "kept_held": kd["held"][1]}


def fmt_for(art, cat, R, U, M=()):
    pr = art["prune"]
    nsrc = sum(1 for k in cat if k < ID_OFFSET)
    pf = pr_figs(art)
    kc = kind_counts(R)
    return dict(boards=f'<b data-pr="boards_total">{pr["boards_total"]}</b>', kept=f'<b data-pr="kept">{pr["kept"]}</b>',
                boards_placed=f'<b data-pr="boards_placed">{pf["boards_placed"]}</b>',
                kept_placed=f'<b data-pr="kept_placed">{pf["kept_placed"]}</b>',
                boards_held=f'<b data-pr="boards_held">{pf["boards_held"]}</b>',
                kept_held=f'<b data-pr="kept_held">{pf["kept_held"]}</b>',
                dropped=pr["boards_total"] - pr["kept"], thr=thr_text(art), floor=floor_text(art), cmin=card_min_text(), nmid=len(M), nshapes=len(cat), nsrc=nsrc, nmir=len(cat) - nsrc,
                nr=len(R), nu=len(U), npairs=len(R) + len(M) + len(U), nc=sum(1 for r, _ in R if OP.dist(cat[r["shapes"][r["classes"][shown_class(r)][0]]]) >= WALL),
                nr_placed=kc["placed"], nr_held=kc["held"],
                wall=WALL, mirror_state=None)


KIND_DEFAULT = "all"
HAND_DEFAULT = "both"
SORT_DEFAULT = "pc"            # the ranking the page opens on; "atk" re-sorts by the first-three-bag expected attack
SORTS = ("pc", "atk")


def kind_labels(R, PR):
    """The kind bar's button texts by key: all, placed, held (the counts are the ranked cards of each kind)."""
    kc = kind_counts(R)
    return {"all": PR["kind_all"].format(n=len(R)), "placed": PR["kind_placed"].format(n=kc["placed"]),
            "held": PR["kind_held"].format(n=kc["held"])}


def hand_bar(PR):
    btn = "".join(f'<button aria-pressed="{"true" if k == HAND_DEFAULT else "false"}" data-h="{k}">{_esc(PR["hand_" + k])}</button>'
                  for k in MODES)
    return f'<div class="bar" data-bar="hand"><span class="muted sm">{_esc(PR["hand_bar"])}</span>{btn}</div>'


def sort_bar(PR):
    btn = "".join(f'<button aria-pressed="{"true" if k == SORT_DEFAULT else "false"}" data-s="{k}">{_esc(PR["atk"]["sort_" + k])}</button>'
                  for k in SORTS)
    return f'<div class="bar" data-bar="sort"><span class="muted sm">{_esc(PR["atk"]["sort_bar"])}</span>{btn}</div>'


def atk_note(PR, atk):
    """The attack ranking's caveat block: the prose sentences with the artefact's own settings and counts in `data-atk` spans,
    and the artefact's rules text quoted verbatim in a folded block."""
    m = atk["meta"]
    fm = {"beam": f'<b data-atk="beam">{m["beam"]}</b>', "pcnodes": f'<b data-atk="pcnodes">{m["pcnodes"]}</b>',
          "upc": f'<b data-atk="u_pc">{m["u_pc"]}</b>', "uclean": f'<b data-atk="u_clean">{m["u_clean"]}</b>',
          "nl": f'<b data-atk="nlines">{m["nlines"]}</b>'}
    A = PR["atk"]
    lis = "".join(f"<li>{t.format(**fm)}</li>" for t in A["caveat"])
    return (f'<details class="sm atkn" open><summary><b>{_esc(A["summary"])}</b></summary><p>{A["sort_note"]}</p><ul>{lis}</ul>'
            f'<details><summary>{_esc(A["rules_summary"])}</summary><p class="muted sm" data-atk="rules">{_esc(m["rules"])}</p></details></details>')


def kind_bar(R, PR):
    lb = kind_labels(R, PR)
    btn = "".join(f'<button aria-pressed="{"true" if k == KIND_DEFAULT else "false"}" data-k="{k}">{_esc(lb[k])}</button>'
                  for k in ("all", "placed", "held"))
    return f'<div class="bar" data-bar="kind">{btn}</div>'


# ------------------------------------------------------------------ 學邊幾個: the learn-these-boards section

SETS_ID = "sdata"
P7 = "IOTSZJL"                       # the counter's first-bag recursion alphabet; an order's index is its rank in this alphabet
INFEAS = 10                          # the cost code of "no build" in the tables below
FIX_IDX = (0, 1, 719, 720, 2519, 5039)
FEATURES7 = [f"{P7[i]}<{P7[j]}" for i in range(7) for j in range(i + 1, 7)] + [f"first={k}" for k in P7]
RULE_WITHIN = Fraction(1, 100)       # the rule is the shallowest (depth 2, else 3) within this much joint of the best set
_SX = re.compile(r'<section class="sx" id="sx">(.*?)</section>', re.S)
_SXBK = re.compile(r'<!--sx:bk (\w+)-->(.*?)<!--/sx:bk-->', re.S)
_SXROW = re.compile(r'<tr data-r="(\w+):(\d)"><td>(.*?)</td><td data-c="j">(.*?)</td><td data-c="b">(.*?)</td>'
                    r'<td data-c="g">(.*?)</td></tr>\s*<tr class="sx-n"><td colspan="4" data-names="([^"]*)">(.*?)</td></tr>', re.S)
_SXFIG = re.compile(r'<figure class="sx-m" data-bd="(\w+)" data-share="(\d+)">(.*?)</figure>', re.S)
_SXLEAD = re.compile(r'<p class="sx-lead" data-lead="1">(.*?)</p>', re.S)
_SXFX = re.compile(r'<p class="sx-fx" data-fx="1">(.*?)</p>', re.S)
_SXRULE = re.compile(r'<div class="sx-r" data-depth="(\d)">(.*?)</div>\s*<p class="sx-loss" data-loss="1">(.*?)</p>', re.S)
_SXQ = re.compile(r'<span data-q="([^"]+)">(.*?)</span>', re.S)
_SXLEAF = re.compile(r'<span data-leaf="(\d)">(.*?)</span>', re.S)
_SXISL = re.compile(r'<script id="sdata" type="application/json">(.*?)</script>', re.S)


def _canon_md5(x):
    return hashlib.md5(json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


@_filememo
def load_sets(repo=REPO, tag=""):
    """The learn-these-boards artefact and the first-bag cost vectors (name -> 5040-char string, '.' = no build); refuses
    either when it was built from another artefact."""
    def rd(n):
        with open(os.path.join(repo, "analysis", n), encoding="utf-8") as f:
            return json.load(f)
    S, A, B1 = rd(f"tst-openers-tp-sets{tag}.json"), rd(f"tst-openers-tp{tag}.json"), rd(f"tst-openers-tp-b1{tag}.json")
    with open(os.path.join(repo, "analysis", f"tst-openers-tp-tsd{tag}.json"), "rb") as f:
        traw = f.read()
    TS = json.loads(traw)
    _need(TS["schema"] == "tst-openers-tp-tsd/1" and TS["report_eligible"] is False and TS["constructed"] is True,
          "the tsd artefact is not tst-openers-tp-tsd/1 marked report_eligible: false / constructed: true")
    _need(S["md5"]["tsd"] == hashlib.md5(traw).hexdigest(),
          "analysis/tst-openers-tp-sets.json was built from another tst-openers-tp-tsd.json: re-run emit-tst-openers-tp.py --sets")
    with open(os.path.join(repo, "analysis", f"tst-openers-tp-x{tag}.json"), "rb") as f:
        xraw = f.read()
    X = json.loads(xraw)
    _need(X["schema"] == "tst-openers-tp-x/1" and X["report_eligible"] is False and X["constructed"] is True,
          "the x artefact is not tst-openers-tp-x/1 marked report_eligible: false / constructed: true")
    _need(S["md5"]["x"] == hashlib.md5(xraw).hexdigest(),
          "analysis/tst-openers-tp-sets.json was built from another tst-openers-tp-x.json: re-run emit-tst-openers-tp.py --sets")
    _need(S["schema"] == "tst-openers-tp-sets/5" and S["report_eligible"] is False and S["constructed"] is True,
          "the sets artefact is not tst-openers-tp-sets/5 marked report_eligible: false / constructed: true")
    _need(S["md5"]["art"] == _canon_md5(A) and S["md5"]["b1"] == _canon_md5(B1),
          "analysis/tst-openers-tp-sets.json was built from another tst-openers-tp.json or -b1.json: re-run emit-tst-openers-tp.py --sets")
    _need(S["features"] == FEATURES7 and S["den"] == {"pc3": BAG ** 3, "built": BAG ** 2}, "the sets artefact's features or denominators moved")
    _need(S["fixed"]["budget"] == "2" and set(S["budgets"]) == set(BK), "the sets artefact's fixed budget or budgets moved")
    vecs = {n: zlib.decompress(base64.b64decode(z)).decode() for n, z in {**B1["vectors"], **X["vectors"]}.items()}
    _need(all(len(v) == BAG for v in vecs.values()), "a first-bag vector is not 5040 long")
    _need(S["x"] == len(X["boards"]) and S["boards"] == len(A["boards"]) + len(X["boards"]),
          "the sets artefact's board counts do not match the kept and x boards")
    _need(S["tsd"]["fixed"]["budget"] == "2" and set(S["tsd"]["budgets"]) == set(BK), "the tsd sets' fixed budget or budgets moved")
    art, cat = load_inputs(repo, tag)
    ex = sorted(b["name"] for b in art["boards"] + art["xboards"] if edge_cspin(cat, b))
    _need(S["exclude"] == {"rule": EDGE_RULE, "count": len(ex), "md5": hashlib.md5(json.dumps(ex, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()},
          "the sets artefact left out another set of boards than the edge C-Spin rule gives: re-run emit-tst-openers-tp.py --sets")
    lines = TS["lines"]
    pt = {}
    for b in art["boards"] + art["xboards"]:
        lv = set(live(b))
        vec = []
        for i in range(len(b["classes"])):
            if i in lv:
                r = lines[class_line(cat, b, i)]
                _need(r["p5"] == b["classes"][i][2] and 0 <= r["pt3"] <= r["p5"] and r["pt3u"] == 0,
                      f"the tsd line of {b['name']} class {i} disagrees with the artefact's p5")
                vec.append(r["pt3"])
            else:
                vec.append(0)
        pt[b["name"]] = vec
    St = {**S, "budgets": S["tsd"]["budgets"], "fixed": S["tsd"]["fixed"], "cands": S["tsd"]["cands"]}
    return {"S": St, "Sref": S, "vecs": vecs, "X": X, "pt": pt, "atk": load_atk(repo, tag, art, cat)}


def _members(S, bk, k):
    bb = S["budgets"][bk]
    d = bb["exact"] if str(k) in bb["exact"] else bb["from_exact3"]
    return d[str(k)]


def _solve_d(cum, v):
    n = [0] * (INFEAS + 1)
    for x in v:
        n[x] += 1
    nf = sum(n[:INFEAS])
    Dinf = []
    for c in cum["inf"]:
        _need(c % nf == 0, "cum_inf is not divisible by the feasible count")
        Dinf.append(c // nf)
    smin = min(s for s in range(INFEAS) if n[s])
    Dfin = {}
    for b in (0, 1, 2):
        if b < smin:
            continue
        row = []
        for k, c in enumerate(cum[str(b)]):
            t = c - sum(n[s] * Dfin[b - s][k] for s in range(smin + 1, b + 1))
            _need(t % n[smin] == 0, "a soft-drop count is not divisible")
            row.append(t // n[smin])
        Dfin[b - smin] = row
    return Dfin, Dinf


def _jt(b, D, p=None):
    Dfin, Dinf = D
    p5 = p if p is not None else [c[2] for c in b["classes"]]

    def jb(row):
        prev = j = 0
        for d, p in zip(row, p5):
            j += (d - prev) * p
            prev = d
        return j, row[-1]
    out = {}
    for bk, bb in (("0", 0), ("1", 1), ("2", 2), ("inf", None)):
        J, Bt = [0] * (INFEAS + 1), [0] * (INFEAS + 1)
        for s in range(INFEAS):
            if bb is None:
                J[s], Bt[s] = jb(Dinf)
            elif bb - s >= 0 and (bb - s) in Dfin:
                J[s], Bt[s] = jb(Dfin[bb - s])
        out[bk] = (J, Bt)
    return out


def set_tables(art_by, L, names):
    """name -> (cost list, {budget: (J[0..10], built[0..10])}) for the boards `names`."""
    T = {}
    for n in names:
        v = [INFEAS if c == "." else int(c) for c in L["vecs"][n]]
        if all(c == INFEAS for c in v):
            z = [0] * (INFEAS + 1)
            T[n] = (v, {bk: (z, z) for bk in BK})
        else:
            T[n] = (v, _jt(art_by[n], _solve_d(art_by[n]["cum"], v), (L.get("pt") or {}).get(n)))
    return T


def _lim(bk):
    return INFEAS - 1 if bk == "inf" else int(bk)


def set_picks(T, names, bk):
    """(picks string, pc3, built): per first-bag order the member with the larger (J, built) within the budget, the earlier on
    a tie, 'x' where none builds."""
    lim, out, pc, bt = _lim(bk), [], 0, 0
    for o in range(BAG):
        best, bi = None, -1
        for i, n in enumerate(names):
            v, tab = T[n]
            s = v[o]
            if s <= lim:
                key = (tab[bk][0][s] << 13 | tab[bk][1][s]) + 1
                if best is None or key > best:
                    best, bi = key, i
        if bi < 0:
            out.append("x")
        else:
            v, tab = T[names[bi]]
            out.append(str(bi))
            pc += tab[bk][0][v[o]]
            bt += tab[bk][1][v[o]]
    return "".join(out), pc, bt


def all_perms():
    return ["".join(p) for p in itertools.permutations(P7)]


def feat_holds(f, o):
    if f.startswith("first="):
        return o[0] == f[6]
    a, b = f.split("<")
    return o.index(a) < o.index(b)


def tree_leaf(t, o):
    while "m" not in t:
        t = t["y"] if feat_holds(t["feature"], o) else t["n"]
    return t["m"]


def sx_names(S):
    """Every board the section names."""
    ns = set()
    for bb in S["budgets"].values():
        for g in (bb["exact"], bb["from_exact3"]):
            for v in g.values():
                ns |= {x["name"] for x in v["boards"]}
    ns |= {x["name"] for x in S["fixed"]["boards"]}
    return sorted(ns)


def short_label(cat, b, sfx):
    rt, ot, _me = title_parts(cat, b, sfx)
    names = rt + ot
    return names[0] if names else b["name"]


def finish_label(cat, b, sfx, PR):
    """`short_label` said as what it is, the name of a FINISH shape (「收尾同 X」), unless the board has no name at all."""
    rt, ot, _me = title_parts(cat, b, sfx)
    return PR["finish_prefix"].format(n=short_label(cat, b, sfx)) if rt or ot else b["name"]


def pair_rep(cat, by, b):
    """The board that names `b`'s mirror pair: the same `rep_key` order the cards use, so a pair has one name everywhere."""
    m = by.get(b["mirror"])
    if m is None or m["name"] == b["name"]:
        return b
    return min((b, m), key=lambda x: rep_key(x, cat))


def sx_label(cat, b, sfx, PR, by):
    """A board's name for people: its pair's first catalogue name (route names first) and its own held piece; the mirror hand
    of a pair is named after the pair's representative with the mirror tag, never by its own catalogue name, so the two hands
    of one shape never read as two openers. The id stays secondary."""
    r = pair_rep(cat, by, b)
    tag = PR["sets"]["mir_tag"] if r is not b else ""
    return finish_label(cat, r, sfx, PR) + tag + PR["card"]["hold_tag"].format(held=b["held"])


def sx_pairs(cat, by, names):
    """The names grouped by mirror pair, in order of first appearance: (representative, members present). The representative
    is the pair's, whether or not it is itself in `names`."""
    out, idx = [], {}
    for n in names:
        r = pair_rep(cat, by, by[n])["name"]
        if r not in idx:
            idx[r] = len(out)
            out.append((r, []))
        out[idx[r]][1].append(n)
    return out


def sx_set_names(cat, by, names, sfx, PR):
    """The display names of a set: a board and its mirror both in the set are one 「X左右手」 under the pair's name, else the
    board's own label."""
    out = []
    for r, ms in sx_pairs(cat, by, names):
        if len(ms) > 1:
            out.append(finish_label(cat, by[r], sfx, PR) + PR["sets"]["lr"])
        else:
            out.append(sx_label(cat, by[ms[0]], sfx, PR, by))
    return out


def lead_parts(cat, by, sfx, PR, S, bk):
    """The names for the lead sentence (the best single pair and the best two pairs) when the best single pair is not among the
    best two; else None. A pair is a board and its mirror."""
    e1, e2 = _members(S, bk, 1), _members(S, bk, 2)
    a, pair = [x["name"] for x in e1["boards"]], [x["name"] for x in e2["boards"]]
    if set(a) <= set(pair):
        return None
    return ("＋".join(sx_set_names(cat, by, a, sfx, PR)), Fraction(e1["pc3"], BAG ** 3),
            "＋".join(sx_set_names(cat, by, pair, sfx, PR)), Fraction(e2["pc3"], BAG ** 3))


def sx_ids(names):
    return f'<span class="sx-id">{_esc(" ".join(names))}</span>'


def sx_pics(cat, b, sfx):
    rt, ot, me = title_parts(cat, b, sfx)
    return len(rt) + len(ot) + (1 if me else 0)


def disp_dec(s):
    """The number in a printed percentage string such as `93.1%`."""
    _need(s.endswith("%") and not s.startswith("<"), f"cannot read the printed figure {s!r}")
    return Decimal(s[:-1])


def gain_text(prev_s, cur_s, SP):
    """The gain between two printed rows, in percentage points, from the printed (floored) figures themselves."""
    if prev_s is None:
        return "–"
    d = disp_dec(cur_s) - disp_dec(prev_s)
    return SP["gain"].format(d=f"{d:f}")


def chip(k):
    return f'<i class="chip c-{k}">{k}</i>'


def q_html(f, SP):
    if f.startswith("first="):
        return SP["q_first"].format(a=chip(f[6]))
    a, b = f.split("<")
    return SP["q_before"].format(a=chip(a), b=chip(b))


def tree_html(t, labels, SP):
    if "m" in t:
        return f'<span data-leaf="{t["m"]}">{SP["leaf"].format(n=_esc(labels[t["m"]]))}</span>'
    return (f'<span data-q="{t["feature"]}">{q_html(t["feature"], SP)}</span><ul>'
            f'<li data-a="y"><b>{_esc(SP["rule_yes"])}</b>{tree_html(t["y"], labels, SP)}</li>'
            f'<li data-a="n"><b>{_esc(SP["rule_no"])}</b>{tree_html(t["n"], labels, SP)}</li></ul>')


def ceil2(points):
    """A number of percentage points (a Fraction), ceiled to two decimals, as text."""
    c = -((-points * 100).numerator // (points * 100).denominator)
    return f"{c // 100}.{c % 100:02d}"


def rule_depth(rules, den):
    """The printed depth: 2 when its joint loss is within RULE_WITHIN of 5040^3, else 3."""
    return "2" if Fraction(rules["2"]["loss_pc3"], den) <= RULE_WITHIN else "3"


def lead_html(SP, a, x, b, y):
    return SP["lead"].format(a=_esc(a), x=pct(x), b=_esc(b), y=pct(y))


def fixed_html(SP, same, names, fx, gap):
    j, bu = pct(Fraction(fx["pc3"], BAG ** 3)), pct(Fraction(fx["built"], BAG ** 2))
    if same:
        return SP["fixed_same"].format(j=j, b=bu)
    return SP["fixed"].format(names=_esc("、".join(names)), j=j, b=bu, g=pct(gap))


def sx_row_html(bk, k, m, prev_s, X):
    """One ladder row: figures floored to the printed percentage, the gain taken from the PRINTED rows, then the set's names."""
    cat, by, sfx, PR = X
    SP = PR["sets"]
    js, bs = pct(Fraction(m["pc3"], BAG ** 3)), pct(Fraction(m["built"], BAG ** 2))
    nm = [x["name"] for x in m["boards"]]
    return (f'<tr data-r="{bk}:{k}"><td>{_esc(SP["k_label"].format(k=k))}</td><td data-c="j">{js}</td>'
            f'<td data-c="b">{bs}</td><td data-c="g">{gain_text(prev_s, js, SP)}</td></tr>\n'
            f'<tr class="sx-n"><td colspan="4" data-names="{" ".join(nm)}">{_esc("、".join(sx_set_names(cat, by, nm, sfx, PR)))} '
            f'{sx_ids(nm)}</td></tr>')


SX_T_KEYS = ("lk_none_yet", "lk_pick", "lk_cost", "lk_fig", "lk_others", "lk_unbuildable", "lk_nopick", "lk_fail", "lk_seq",
             "to_card", "mirror_card", "no_card")
SX_KS = ("1", "2", "3")
SX_K0 = "2"                          # the lookup opens on the best two boards


def sx_members(S, bk, k):
    return [x["name"] for x in _members(S, bk, int(k))["boards"]]


def sets_data(art_by, L):
    """The cost tables of every board the section names, the picks of the best 1, 2 and 3 boards per budget (the same rule
    for each k) and each of the best three's pick counts. The recomputed k=3 picks must equal the artefact's own."""
    S = L["S"]
    T = set_tables(art_by, L, sx_names(S))
    picks, shares = {}, {}
    for bk in BK:
        picks[bk] = {k: set_picks(T, sx_members(S, bk, k), bk)[0] for k in SX_KS}
        _need(picks[bk]["3"] == S["budgets"][bk]["picks"], f"the recomputed picks of the best three at budget {bk} are not the artefact's")
        shares[bk] = [picks[bk]["3"].count(str(i)) for i in range(len(sx_members(S, bk, 3)))]
    return T, picks, shares


def sx_link(n, reps, rep_of):
    if n in reps:
        return ["c", n]
    if n in rep_of:
        return ["m", rep_of[n]]
    return None


def sets_island(PR, L, T, picks, fixtures, X, R, by):
    S, SP = L["S"], PR["sets"]
    cat, _by, sfx, _PR = X
    mem = {bk: {k: sx_members(S, bk, k) for k in SX_KS} for bk in BK}
    names = sorted({n for v in mem.values() for w in v.values() for n in w})
    reps = {r["name"] for r, _ in R}
    rep_of = {p["name"]: r["name"] for r, p in R}
    lk = {n: sx_link(n, reps, rep_of) for n in names}
    lab = {n: sx_label(cat, by[n], sfx, PR, by) for n in names}
    for v in lk.values():
        if v:
            lab.setdefault(v[1], sx_label(cat, by[v[1]], sfx, PR, by))
    return {"ord": P7, "fix": fixtures, "bk": BK, "shown": BK_SHOWN, "ks": list(SX_KS), "k0": SX_K0, "m": mem, "p": picks,
            "col": OP.COL, "lb": lab, "lk": lk,
            "b1": {n: b1_tag(by[n], _PR) for n in names}, "b1n": _PR["b1_prefix_none"],
            "bd": {n: {"v": L["vecs"][n], "c": by[n]["pieces"]} for n in names},
            "f": {bk: {n: [[pct(Fraction(T[n][1][bk][1][s], BAG)), pct(Fraction(T[n][1][bk][0][s], BAG ** 2))]
                           if s <= _lim(bk) else None for s in range(INFEAS)]
                       for n in sorted({n for w in mem[bk].values() for n in w})} for bk in BK},
            "t": {k: SP[k] for k in SX_T_KEYS}}


def S_ref(L):
    return L["Sref"]


def ref_rows(Sr, bk, SP, cat, by, sfx, PR, ex):
    """The reference rows: the best 1, 2 and 3 boards by the any-bag-3-PC count (`ex(names)` -> (picks, pc3, built))."""
    rows = []
    for k in (1, 2, 3):
        m = _members(Sr, bk, k)
        nm = [x["name"] for x in m["boards"]]
        e = ex(nm)
        rows.append(f'<tr data-ref="{bk}:{k}"><td>{html.escape(SP["k_label"].format(k=k), quote=False)}</td>'
                    f'<td class="num">{pct(Fraction(e[1], BAG ** 3))}</td><td class="num">{pct(Fraction(e[2], BAG ** 2))}</td>'
                    f'<td>{html.escape("、".join(sx_set_names(cat, by, nm, sfx, PR)), quote=False)}</td></tr>')
    return rows


def ref_html(Sr, bk, SP, cat, by, sfx, PR, ex=None):
    """The folded reference of the budget: the sets the earlier objective (any bag-3 Perfect Clear) picks."""
    if ex is None:
        def ex(nm):
            return (None, sum_pc(Sr, bk, nm), sum_built(Sr, bk, nm))
    rows = ref_rows(Sr, bk, SP, cat, by, sfx, PR, ex)
    head = "".join(f"<th>{_esc(c)}</th>" for c in SP["ref_cols"])
    return (f'<details class="sx-ref" data-refbk="{bk}"><summary>{_esc(SP["ref_summary"])}</summary><p class="muted sm">{SP["ref_note"]}</p>'
            f'<table class="sx-t"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></details>')


def sum_pc(Sr, bk, nm):
    for k in (1, 2, 3):
        m = _members(Sr, bk, k)
        if [x["name"] for x in m["boards"]] == nm:
            return m["pc3"]
    raise ValueError("a reference set is not the artefact's")


def sum_built(Sr, bk, nm):
    for k in (1, 2, 3):
        m = _members(Sr, bk, k)
        if [x["name"] for x in m["boards"]] == nm:
            return m["built"]
    raise ValueError("a reference set is not the artefact's")


def sets_block(art, cat, PR, L, R):
    """The 學邊幾個 section and its island: per budget the exact ladder for 1-3 boards (4-5 folded, greedy from the exact
    three), the best three drawn with their share of the 5040 first-bag orders, the sentence where the best single board is
    not in the best pair, the fixed set, the shallow rule and the lookup. Returns (section html, island json text)."""
    S, SP, sfx = L["S"], PR["sets"], art["mirror"]["suffix"]
    by = all_boards(art)
    X = (cat, by, sfx, PR)
    T, picks, shares = sets_data(by, L)
    reps = {r["name"] for r, _ in R}
    rep_of = {p["name"]: r["name"] for r, p in R}
    den3, den2 = BAG ** 3, BAG ** 2
    P = all_perms()
    fixtures = [[P[i], i] for i in FIX_IDX]
    fxn = [x["name"] for x in S["fixed"]["boards"]]
    parts = [f'<section class="sx" id="sx"><h2>{_esc(SP["h2"])}</h2><p>{SP["intro"]}</p><p>{SP["figs"]}</p><p>{SP["edge_note"]}</p>',
             f'<p class="muted sm">{SP["lower"].format(thr=thr_text(art))}</p><p class="muted sm">{SP["built_note"]}</p>',
             f'<p class="muted sm">{_esc(SP["sd_hint"])}</p>']
    for bk in BK:
        bb = S["budgets"][bk]
        sh = bk == BK_SHOWN
        parts.append(f'<!--sx:bk {bk}-->\n<div class="sx-bk" data-bk="{bk}"{"" if sh else " hidden"}>')
        head = "".join(f"<th>{_esc(c)}</th>" for c in SP["cols"])
        rows, prev = [], None
        for k in (1, 2, 3):
            m = _members(S, bk, k)
            rows.append(sx_row_html(bk, k, m, prev, X))
            prev = pct(Fraction(m["pc3"], den3))
        ext = []
        for k in (4, 5):
            m = _members(S, bk, k)
            ext.append(sx_row_html(bk, k, m, prev, X))
            prev = pct(Fraction(m["pc3"], den3))
        parts.append(f'<table class="sx-t"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table>')
        parts.append(f'<details class="sx-x"><summary>{_esc(SP["ext_summary"])}</summary><table class="sx-t"><tbody>'
                     f'{"".join(ext)}</tbody></table></details><p class="muted sm">{_esc(SP["best_note"])}</p>')
        lp = lead_parts(cat, by, sfx, PR, S, bk)
        if lp:
            parts.append(f'<p class="sx-lead" data-lead="1">{lead_html(SP, *lp)}</p>')
        mem = [x["name"] for x in _members(S, bk, 3)["boards"]]
        figs_ = []
        for r, ms in sx_pairs(cat, by, mem):
            n = r if r in ms else ms[0]
            b = by[n]
            cells = {}
            for k, cs in b["pieces"]:
                for c in cs:
                    cells[(c % 10, c // 10)] = k
            H = max(4, max(y for _x, y in cells) + 1)
            sh = sum(shares[bk][mem.index(x)] for x in ms)
            if n in reps:
                lnk = f'<a href="#c{n}">{_esc(SP["to_card"])}</a>'
            elif n in rep_of:
                lnk = f'<a href="#c{rep_of[n]}">{_esc(SP["to_card"])}</a>'
            else:
                lnk = _esc(SP["no_card"])
            head = sx_set_names(cat, by, ms, sfx, PR)[0]
            hands = "".join(f'<div class="muted sm" data-hand="{x}">{_esc(SP["hand"].format(l=sx_label(cat, by[x], sfx, PR, by), n=shares[bk][mem.index(x)]))}</div>' for x in ms)
            figs_.append(f'<figure class="sx-m" data-bd="{n}" data-share="{sh}">{svg2(cells, H, 15)}<figcaption>'
                         f'<div class="sx-tt"><b>{_esc(head)}</b> {sx_ids(ms)}</div>'
                         f'{b1_tags_html(by, ms, PR)}'
                         f'<div class="muted sm" data-np="{sx_pics(cat, b, sfx)}">{_esc(SP["n_pics"].format(c=sx_pics(cat, b, sfx)))}</div>'
                         f'<div class="sx-sh">{_esc(SP["share"].format(n=sh, p=pct(Fraction(sh, BAG))))}</div>{hands}'
                         f'<div class="sx-lnk">{lnk}</div></figcaption></figure>')
        parts.append(f'<h3>{_esc(SP["boards_h"])}</h3><div class="sx-g">{"".join(figs_)}</div>')
        fx = S["fixed"]["values"][bk]
        e3 = _members(S, bk, 3)
        parts.append(f'<p class="sx-fx" data-fx="1">{fixed_html(SP, set(mem) == set(fxn), sx_set_names(cat, by, fxn, sfx, PR), fx, Fraction(e3["pc3"] - fx["pc3"], den3))}</p>')
        d = rule_depth(bb["rule"], den3)
        r = bb["rule"][d]
        labels = [sx_label(cat, by[n], sfx, PR, by) for n in mem]
        parts.append(f'<h3>{_esc(SP["rule_h"])}</h3><p>{_esc(SP["rule_intro"].format(d=d))}</p>')
        parts.append(f'<div class="sx-r" data-depth="{d}">{tree_html(r["tree"], labels, SP)}</div>\n'
                     f'<p class="sx-loss" data-loss="1">{rule_loss_html(SP, r, e3, den3, den2)}</p>')
        parts.append(ref_html(S_ref(L), bk, SP, cat, by, sfx, PR))
        parts.append("</div>\n<!--/sx:bk-->")
    pb = "".join(f'<button class="c-{k}" data-p="{k}">{k}</button>' for k in P7)
    kb = "".join(f'<button data-k="{k}" aria-pressed="{"true" if k == SX_K0 else "false"}">{_esc(SP["lk_k"].format(k=k))}</button>' for k in SX_KS)
    parts.append(f'<div class="sx-lk"><h3>{_esc(SP["lk_h"])}</h3><p class="muted sm">{_esc(SP["lk_hint"])}</p>'
                 f'<div class="sx-kb" role="group" aria-label="{_esc(SP["lk_k_h"])}"><span class="muted sm">{_esc(SP["lk_k_h"])}</span>{kb}</div>'
                 f'<div class="sx-pb">{pb}<button class="sx-rs" data-p="reset">{_esc(SP["lk_reset"])}</button></div>'
                 f'<div class="sx-seq" aria-live="polite"></div><div class="sx-out"></div></div></section>')
    isl = sets_island(PR, L, T, picks, fixtures, X, R, by)
    return "\n".join(parts), json.dumps(isl, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")


def rule_loss_html(SP, r, e3, den3, den2):
    return SP["rule_loss"].format(j=pct(Fraction(r["pc3"], den3)), b=pct(Fraction(r["built"], den2)),
                                  l=ceil2(Fraction(e3["pc3"] - r["pc3"], den3) * 100), df=r["differs"], un=r["unbuildable"])




def spin_line(PR, spin):
    """The 有180 / 冇180 switch: which ranking this page is, and a link to the other one."""
    other = "180" if spin == "no180" else "no180"
    return f'<p class="ref">{PR["spin_note_" + spin]} <a href="{SPIN_PAGES[other][0]}">{PR["to_" + other]}</a></p>'


def spin_bad(page, PR, spin):
    """The switch on a page of SPIN_PAGES: present, and naming the other page."""
    return [f"the {spin} page lacks its 180 / no-180 switch"] if spin and spin_line(PR, spin) not in page else []


def render(art, cat, PR, pcxd, builds=None, L=None, orders=None, spin=None):
    builds = builds if builds is not None else load_builds()
    L = L if L is not None else load_sets()
    orders = orders if orders is not None else load_orders()
    R, U, M = ranked(art, cat), unranked(art, cat), mid(art, cat)
    fm = fmt_for(art, cat, R, U, M)
    fm["mirror_state"] = PR["mirror_assumed" if art["mirror"]["assumed"] else "mirror_counted"]
    rk0 = rank_data(art, card_ra(art, cat), len(R))["both"][0][BK_SHOWN]
    fam = families(art, cat)
    rkmap = {r["name"]: rk0[n] for n, (r, _) in enumerate(R)}
    cards = "\n".join(card(rk0[n], r, m, cat, art, PR, pcxd, fam_block(r, m, fam, rkmap, cat, art, PR), L["pt"][r["name"]], orders,
                            L["vecs"], L["atk"]["rows"][r["name"]])
                       for n, (r, m) in enumerate(R))
    title = PR["title"] + (PR["title_" + spin] if spin else "") + RS.TITLE_MARK
    data = json.dumps(build_data(art, cat, R, PR, builds, pcxd, orders, L["pt"], spin, L["atk"]), separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    with open(OP.CSS_PATH, encoding="utf-8") as f:
        css = f.read().strip("\n")
    with open(CSS_PATH, encoding="utf-8") as f:
        css += "\n" + f.read().strip("\n")
    with open(SX_CSS_PATH, encoding="utf-8") as f:
        css += "\n" + f.read().strip("\n")
    with open(JS_PATH, encoding="utf-8") as f:
        js = f.read().strip("\n")
    with open(SX_JS_PATH, encoding="utf-8") as f:
        sxjs = f.read().strip("\n")
    sxhtml, sxisl = sets_block(art, cat, PR, L, R)
    sdb = "".join(f'<button aria-pressed="{"true" if k == BK_SHOWN else "false"}" data-b="{k}">{_esc(PR["card"]["bk_" + k])}</button>'
                  for k in ("inf", "2", "1", "0"))
    out = ['<!doctype html><html lang="zh-HK"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
           f"<title>{_esc(title)}</title>", f'<meta name="description" content="{_esc(PR["desc"])}">',
           "<style>", css, "</style></head><body><main>",
           f'<nav class="sm"><a href="index.html">{_esc(PR["back"])}</a></nav>',
           f'<div class="eyebrow">{RS.EYEBROW}</div>', f"<h1>{_esc(title)}</h1>",
           f'<p class="quar">{PR["quarantine"]}</p>',
           *([spin_line(PR, spin)] if spin else []),
           f'<p class="ref">{PR["held_note"]} <a href="{HELD_PAGE}">{PR["to_held"]}</a></p>']
    out += [f'<div class="bar" data-bar="sd"><span class="muted sm">{_esc(PR["sd_bar"])}</span>{sdb}</div>', sxhtml]
    out += [f"<p>{t.format(**fm)}</p>" for t in PR["intro"]]
    out += [f'<details class="sm"><summary><b>{_esc(PR["reading_summary"])}</b></summary>\n<ul>']
    out += [f"<li>{t.format(**fm)}</li>" for t in PR["reading"]]
    out += ["</ul></details>",
            f'<div class="bar" data-bar="pos"><button aria-pressed="true" data-f="{PR["pos_centre"]}">{_esc(PR["filter_centre"].format(**fm))}</button>'
            f'<button aria-pressed="false" data-f="all">{_esc(PR["filter_all"])}</button></div>',
            kind_bar(R, PR), hand_bar(PR), sort_bar(PR), atk_note(PR, L["atk"]),
            f'<p class="muted sm">{_esc(PR["filter_note"].format(**fm))}</p>',
            *top_table(art, cat, R, PR),
            f'<h2>{_esc(PR["h2_cards"].format(**fm))}</h2>', '<div class="grid" id="g">', cards, "</div>",
            *mid_table(art, cat, M, PR, len(R)), *inc_table(art, cat, U, PR)]
    out += ["</main>", f'<script id="{DATA_ID}" type="application/json">{data}</script>',
            f'<script id="{SETS_ID}" type="application/json">{sxisl}</script>', "<script>", js, "</script>", "<script>", sxjs, "</script></body></html>"]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ audit (a second route, straight from cum and classes)

@_idmemo
def ex_strings(b):
    """Independent recomputation of `strings`: explicit loops over the classes, exact fractions."""
    out = {}
    for k in BK:
        cum, prev, num = b["cum"][k], 0, 0
        for i, (_s, _l, p5) in enumerate(b["classes"]):
            num += (cum[i] - prev) * p5
            prev = cum[i]
        tot = cum[-1]
        out[k] = [pct(Fraction(tot, 5040 * 5040)), pct(Fraction(num, tot * 5040)) if tot else "未計", pct(Fraction(num, 5040 ** 3))]
    return out


@_idmemo
def ex_tstrings(b, pt):
    """Independent recomputation of `tstrings`: explicit loops over the classes, exact fractions."""
    out = {}
    for k in BK:
        cum, prev, num = b["cum"][k], 0, 0
        for i in range(len(b["classes"])):
            num += (cum[i] - prev) * pt[i]
            prev = cum[i]
        tot = cum[-1]
        out[k] = [pct(Fraction(num, tot * 5040)) if tot else "未計", pct(Fraction(num, 5040 ** 3))]
    return out


@_idmemo
def ex_attack(b, pt):
    """Independent recomputation of `attack_lb`: one exact fraction over 5040^3, explicit loops, floored by integer division."""
    out = {}
    for k in BK:
        cum, prev, num, numt = b["cum"][k], 0, 0, 0
        for i, (_s, _l, p5) in enumerate(b["classes"]):
            d = cum[i] - prev
            prev = cum[i]
            num += d * p5
            numt += d * pt[i]
        tenths = (10 * (6 * cum[-1] * 5040 + 4 * numt + 10 * num)) // 5040 ** 3
        out[k] = f"{tenths // 10}.{tenths % 10}"
    return out


def ex_mem(od, name):
    """Independent recount of the decision list's size straight from the no-180 plan."""
    pl = od["no180"]["plans"].get(name)
    if pl is None:
        return None
    steps = rules = 0
    for _c, rs, _t in pl["steps"]:
        steps += 1
        for _q in rs:
            rules += 1
    for _q in pl["nr"]:
        rules += 1
    if pl["else"]:
        steps += 1
    return steps, rules


_EXPLAN_MEMO = {}


def ex_plan_pc(pl, classes):
    """Memoised by CONTENT (the repr of both arguments), so a corrupted artefact copy that leaves a card's plan and classes
    as they were still hits; the recount itself is `_ex_plan_pc`. Not marshal: marshal writes a back-reference for an
    object whose refcount is above one, so equal contents gave different bytes and the memo missed (measured 2026-12-06:
    168 of 174 calls missed in a warm audit, 13.9 s)."""
    key = repr((pl, classes))
    if key not in _EXPLAN_MEMO:
        _EXPLAN_MEMO[key] = _ex_plan_pc(pl, classes)
    return _EXPLAN_MEMO[key]


def _ex_plan_pc(pl, classes):
    """Independent recount of `plan_pc`: deal every order of bag 2 one by one, read each rule as a list of precedences
    against the order's own piece positions, and give the order to the first rule's class (never-built rules first,
    then the steps, then the else)."""
    num = den = 0
    for o in order_perms():
        pos = {c: i for i, c in enumerate(o)}
        hit = lambda cj: all(pos[q[0]] < pos[q[1]] for q in cj)
        if any(hit(cj) for cj, _n in pl["nr"]):
            continue
        got = next((i for i, rs, _t in pl["steps"] if any(hit(cj) for cj, _n in rs)), None)
        if got is None and pl["else"]:
            got = pl["else"][0]
        if got is not None:
            num += classes[got][2]
            den += 1
    return Fraction(num, den * BAG) if den else None


def ex_easy(C, od, r):
    """Independent recomputation of `easy_text`."""
    sec = od["no180"]
    best, easy = sec["plans"].get(r["name"]), sec["easy"].get(r["name"])
    if best is None or easy is None:
        return C["mem_none"]
    if best == easy:
        return C["easy_same"]
    a, b = ex_plan_pc(best, r["classes"]), ex_plan_pc(easy, r["classes"])
    if a is None or b is None:
        return C["mem_none"]
    d = b - a
    n = math.floor(abs(d) * 1000)
    ds = None if d == 0 else (("+" if d > 0 else "−") + (f"{n // 10}.{n % 10}" if abs(d) >= Fraction(1, 1000)
                              else ("<0.01" if math.floor(abs(d) * 10000) == 0 else f"0.{math.floor(abs(d) * 10000):02d}")))
    steps = len(easy["steps"]) + (1 if easy["else"] else 0)
    rules = len(easy["nr"]) + sum(len(rs) for _i, rs, _t in easy["steps"])
    return C["easy_fmt"].format(s=steps, r=rules, a=pct(a), b=pct(b),
                                d=C["easy_eq"] if ds is None else C["easy_d"].format(d=ds))


@_idmemo
def ex_classes(cat, b):
    """The (shape index, leftover, p5) set the listed shapes' own tilings give (every leftover of a buildable tiling), in
    the stated order (-p5, shape index, leftover)."""
    got = set()
    for si, sid in enumerate(b["shapes"]):
        for t in cat[sid]["til"]:
            if t["B"] > 0:
                got.add((si, t["left"], t["p5"]))
    return sorted(got, key=lambda c: (-c[2], c[0], c[1]))


@_idmemo
def ex_counts(b, k, C):
    """Independent recomputation of `counts_line`: explicit loops over the classes."""
    prev, num = 0, 0
    for i, (_s, _l, p5) in enumerate(b["classes"]):
        num += (b["cum"][k][i] - prev) * p5
        prev = b["cum"][k][i]
    tot = b["cum"][k][-1]
    return f'{C["bk_" + k]}：{tot:,} / {5040 * 5040:,} 種兩包派牌砌得成 · 3 巡 PC {num:,} / {tot * 5040:,}'


_PCX_COST = re.compile(r'<li data-p="[A-Z]" data-c="[\d,]+" data-h="[01]" data-sd="(\d+)" data-k="(\d+)">')
_PCX_TOT = re.compile(r'<p class="muted sm pcx-tot" data-sd="(\d+)" data-k="(\d+)">')


def audit_pcx(cards, R, cat, pcxd):
    bad = []
    by = {r["name"]: r for r, _ in R}
    for name, rk, body in cards:
        r = by[name]
        i = shown_class(r)
        s = cat[r["shapes"][r["classes"][i][0]]]
        left, p5 = r["classes"][i][1], r["classes"][i][2]
        line = ",".join(map(str, s["rows"])) + "|" + left
        secs = OP._PCX.findall(body)
        if line not in pcxd:
            if secs:
                bad.append(f"card {rk}: a worked PC with no examples-artefact entry")
            continue
        if len(secs) != 1 or html.unescape(secs[0][0]) != line:
            bad.append(f"card {rk}: {len(secs)} worked-PC sections, or not for its displayed class")
            continue
        ex = pcxd[line]
        want = []
        if ex["b3"] is not None:
            want.append((ex["b3"]["deal"], ex["b3"]["h"], ex["b3"]["plan"]))
        got = []
        for deal, h, fb in OP._PCX_FIG.findall(secs[0][1]):
            plan = [[p, [int(x) for x in c.split(",")], bool(int(hd))] for p, c, hd in OP._PCX_STEP.findall(fb)]
            got.append((deal, int(h), plan))
            sd = []
            _, why = OP.replay(s["rows"], left, deal, int(h), plan, sd_out=sd)
            if why:
                bad.append(f"card {rk}: a worked PC does not replay ({why[0]})")
            cost = [(int(a), int(b)) for a, b in _PCX_COST.findall(fb)]
            b3 = ex["b3"]
            if b3 is None or cost != [(st[3], st[4]) for st in b3["plan"]]:
                bad.append(f"card {rk}: a worked PC's per-piece soft drops / keys are not the artefact's")
            elif [a for a, _ in cost] != sd:
                bad.append(f"card {rk}: a worked PC's soft drops are not the SDB rule on the board as it stands")
            tot = _PCX_TOT.search(fb)
            if b3 is not None and (not tot or (int(tot.group(1)), int(tot.group(2))) != (sum(a for a, _ in cost), sum(b for _, b in cost))
                                   or (b3["sd"], b3["keys"]) != (sum(a for a, _ in cost), sum(b for _, b in cost))):
                bad.append(f"card {rk}: a worked PC's totals are not its steps' sums")
        norm = lambda w: [(d, h, [[st[0], list(st[1]), bool(st[2])] for st in pl]) for d, h, pl in w]
        if norm(got) != norm(want):
            bad.append(f"card {rk}: the worked PCs are not the examples artefact's")
    return bad


def audit_builds(island, R, cat, pcxd, spin=None):
    """A second reading of every class's build and worked PC in the island: the build is the class's drawn tiling, bag 1
    first, whole pieces, no overlap, with the soft-drop total its pieces' sum; the T cells are a T, off the build; and every
    worked PC replays from the class's residue to the placed cells the island draws, with the examples artefact's plan."""
    bad = []
    for r, _ in R:
        name = r["name"]
        c = island["cards"].get(name)
        if c is None:
            bad.append(f"island card {name}: missing")
            continue
        lv = live(r)
        if c.get("n1") != len(r["pieces"]):
            bad.append(f"island card {name}: the bag-1 piece count is not the board's")
        if c.get("kind") != r["kind"]:
            bad.append(f"island card {name}: the kind is not the board's")
        if len(c.get("b", [])) != len(lv) or len(c.get("x", [])) != len(lv):
            bad.append(f"island card {name}: not one build per live class")
            continue
        for j, i in enumerate(lv):
            si, left, p5 = r["classes"][i]
            tag = f"island card {name} class {j + 1}"
            if c["b"][j] is None:
                bad.append(f"{tag}: no build")
                continue
            order, sd = c["b"][j][:2]
            flg = c["b"][j][2:]
            if (len(c["b"][j]) not in (2, 3) or flg not in (([],) if spin == "no180" else ([], [1], [2]))
                    or any(type(x) is not int for x in flg)):
                bad.append(f"{tag}: the build's 180 flag is malformed, or a 180 fallback on the no-180 page")
            b1 = frozenset((k, tuple(sorted(cs))) for k, cs, _ in order[:c["n1"]])
            if b1 != piece_set(r["pieces"]):
                bad.append(f"{tag}: the build does not place the bag-1 board first")
            nT = sum(1 for k, _cs, _ in order[:c["n1"]] if k == "T")
            if nT != (0 if r["kind"] == "held" else 1):
                bad.append(f"{tag}: the bag-1 steps of a {r['kind']} board hold {nT} T")
            seen = set()
            for k, cs, _ in order:
                if len(cs) != 4 or OP._norm([(q % 10, q // 10) for q in cs]) not in OP.SHAPE.get(k, ()):
                    bad.append(f"{tag}: a build step is not a whole {k}")
                if seen & set(cs):
                    bad.append(f"{tag}: two build steps overlap")
                seen |= set(cs)
            g = c["t"][j][0]
            H = len(g) // 10
            drawn = {(H - 1 - q // 10) * 10 + q % 10: ch.upper() for q, ch in enumerate(g) if ch != "."}
            built = {q: k for k, cs, _ in order for q in cs}
            if built != drawn:
                bad.append(f"{tag}: the build is not the class's drawn tiling")
            if sd != sum(x for _, _, x in order):
                bad.append(f"{tag}: the soft-drop total is not its steps' sum")
            occ = set()
            for k, cs, x in order:
                if not any(q < 10 or (q - 10 in occ and q - 10 not in cs) for q in cs):
                    bad.append(f"{tag}: a {k} step rests on nothing")
                over = any(q2 in occ for q in cs for q2 in range(q + 10, 120, 10) if q2 not in cs)
                if x != int(over):
                    bad.append(f"{tag}: a {k} step's soft-drop flag is not whether a filled cell stands over it")
                occ |= set(cs)
            tc, ln, a3 = c["x"][j]
            s = cat[r["shapes"][si]]
            if tc != tst_cells(s) or set(tc) & set(built) or OP._norm([(q % 10, q // 10) for q in tc]) not in OP.SHAPE["T"]:
                bad.append(f"{tag}: the TST cells are not the shape's T, or overlap the build")
            if ln != class_line(cat, r, i) or a3 != int(p5 >= BAG):
                bad.append(f"{tag}: the worked-PC line or the every-deal flag is not the class's")
            if ln not in island["px"]:
                bad.append(f"{tag}: no worked-PC entry for its line")
    for ln, e in island.get("px", {}).items():
        rows = [int(v) for v in ln.split("|")[0].split(",")]
        left = ln.split("|")[1]
        ex = pcxd.get(ln)
        if e["r"] != rows or e["l"] != left:
            bad.append(f"worked PC {ln}: its residue or leftover is not its line's")
        for key, part in (("b3", ex and ex["b3"]),):
            got = e.get(key)
            if (got is None) != (part is None):
                bad.append(f"worked PC {ln}: the {key} example is not the artefact's")
                continue
            if got is None:
                continue
            d, h, placed, steps = got
            plan = [[st[0], list(st[1]), bool(st[2])] + list(st[3:5]) for st in steps]
            if plan != [[st[0], list(st[1]), bool(st[2])] + list(st[3:5]) for st in part["plan"]] or h != part["h"]:
                bad.append(f"worked PC {ln}: the {key} steps are not the artefact's plan")
            want_d = [part["deal"]]
            if d != want_d:
                bad.append(f"worked PC {ln}: the {key} deal is not the artefact's")
            pl, why = OP.replay(rows, left, "".join(d), h, plan)
            if why:
                bad.append(f"worked PC {ln}: the {key} example does not replay ({why[0]})")
            if sorted([x, y, p, n] for (x, y), (p, n) in pl.items()) != placed:
                bad.append(f"worked PC {ln}: the {key} drawing is not what its steps place")
    return bad


def _b1_grid_check(b, names, lib):
    """A second reading: each named bag 1, drawn as text rows bottom-aligned, equals the board's own text rows, as drawn or
    mirrored by reversing each row and swapping J/L and S/Z letters."""
    def text(cells):
        my = min(y for _, y in cells)
        h = max(y for _, y in cells) - my + 1
        return ["".join(cells.get((x, y + my), ".") for x in range(10)) for y in range(h)]
    c = {}
    for k, cs in b["pieces"]:
        for i in cs:
            c[(i % 10, i // 10)] = k
    mine = text(c)
    flip = ["".join(B1_SW.get(ch, ch) for ch in row[::-1]) for row in mine]
    for nm in names:
        ok = False
        for n2, _src, by_letter, d, kd in lib:
            if kd == b["kind"] and n2 == nm and by_letter and text(dict(d)) in (mine, flip):
                ok = True
        if not ok:
            return False
    return True
def _audit_layouts_msgs(families, boards, xboards):
    msgs = []
    audit_layouts_into({"families": families, "boards": boards, "xboards": xboards}, msgs)
    return msgs


def audit_layouts(art, bad):
    # keyed by the three parts audit_layouts_into reads, so a mutant that edits another part of the artefact hits
    bad += _audit_layouts_msgs_memo(art["families"], art["boards"], art.get("xboards", []))


def audit_layouts_into(art, bad):
    """The artefact's family layouts, re-checked from its boards: seven placements one per kind on 28 disjoint cells, every
    variant a kept board equal to the layout less one piece, the mirror symmetric, the policy's figures between the best
    variant and the sum of the variants (the sandwich), picks within the 5040 first-bag orders, the PC count monotone in the
    budget (built is not: the policy maximises the joint, so it may pick a variant that builds less)."""
    F = art["families"]
    if F.get("complete") is not True:
        bad.append("families.complete is not true: the pruned variants must be counted for the family figures to be exact")
    byn = all_boards(art)
    lst = F["list"]
    for i, L in enumerate(lst):
        tag = f"layout {i}"
        ks = [k for k, _ in L["pieces"]]
        cells = [c for _, cs in L["pieces"] for c in cs]
        if sorted(ks) != sorted("IJLOSTZ") or len(cells) != 28 or len(set(cells)) != 28:
            bad.append(f"{tag}: not seven placements, one per kind, on 28 disjoint cells")
        if not (0 <= L["mirror"] < len(lst)) or lst[L["mirror"]]["mirror"] != i or lst[L["mirror"]]["variants"] == [] :
            bad.append(f"{tag}: the mirror layout does not point back")
        want = {k: tuple(sorted(c)) for k, c in L["pieces"]}
        vs = []
        for vn in L["variants"]:
            v = byn.get(vn)
            if v is None:
                bad.append(f"{tag}: variant {vn} is not a board of the artefact")
                continue
            vs.append(v)
            have = {k: tuple(sorted(c)) for k, c in v["pieces"]}
            if have != {k: c for k, c in want.items() if k != v["held"]}:
                bad.append(f"{tag}: variant {vn} is not the layout less its held piece {v['held']}")
        if len(set(L["variants"])) < 2 or len({v["held"] for v in vs}) != len(vs):
            bad.append(f"{tag}: fewer than two variants, or two holding the same piece")
        for k in BK:
            bn, pn = L["num"][k]
            # every joint shares the denominator N2 * BAG and every built N2, so the sandwich is compared on the numerators
            js = [_pc3n(v, k) for v in vs]
            bs = [v["cum"][k][-1] for v in vs]
            if len(L["pick"][k]) != len(vs) or sum(L["pick"][k]) > BAG or any(x < 0 for x in L["pick"][k]):
                bad.append(f"{tag}: the picked orders at budget {k} are not within the {BAG} first-bag orders")
            if vs and not (max(js) <= pn <= min(N2 * BAG, sum(js))):
                bad.append(f"{tag}: the family joint at budget {k} is outside the sandwich of its variants")
            if vs and not (bn <= min(N2, sum(bs))):
                bad.append(f"{tag}: the family built at budget {k} exceeds the sum of its variants")
            if bn > N2 or (pn > 0 and bn == 0):  # a family can build at a budget whose classes never clear (PC 0)
                bad.append(f"{tag}: built / PC counts at budget {k} disagree")
        for a, b2 in zip(BK, BK[1:]):
            if L["num"][a][1] > L["num"][b2][1]:
                bad.append(f"{tag}: the family PC counts are not monotone from budget {a} to {b2}")


_audit_layouts_msgs_memo = _idmemo(_audit_layouts_msgs)


def audit_orders(island, R, orders):
    """Each card's decision list and each live class's order line, re-read from the orders artefact by a second route.
    From `w` (the set of orders that build a class, read against this module's own permutation table): its size is n_inf
    and positive, the 21 pair counts are the artefact's, the island line is (n0, n_inf, held). The plan is walked with U,
    the orders not yet decided, starting as ALL 5040 (since 2026-11-24: a rule checked only against the buildable orders
    handed orders no class builds to a class, and the else step said 「任何次序」 over them): `none` counts the orders no
    live class builds; the never-built rules come first and each matches only such orders of U; the steps name live
    classes in increasing order; every rule is non-empty, valid (every order of U it matches builds the step's class, or
    for a never-built rule builds nothing), minimal (dropping any precedence breaks that) and matches exactly its recorded
    number of orders of U, which it then decides; a step's total is its rules' sum; the else class comes after every step
    and builds all of U; `open` is the buildable orders left, `none_open` the never-built ones left; and the island plan is the artefact's with classes read as tile positions. The no-180 section
    (island `d1`, `pl1`) is audited the same way, without pair counts, with a class allowed no order at all, and every
    order it builds a class with must build that class with 180 too."""
    bad = []
    P = order_perms()
    pos = [{c: i for i, c in enumerate(o)} for o in P]
    pre = {a + b: sum(1 << k for k in range(BAG) if pos[k][a] < pos[k][b]) for a in "IJLOSTZ" for b in "IJLOSTZ" if a != b}
    full = (1 << BAG) - 1

    def conj(c):
        m = full
        for q in c:
            m &= pre[q]
        return m
    pc = int.bit_count
    for r, _ in R:
        c = island["cards"].get(r["name"], {})
        lv = live(r)
        w180 = {}
        for sec, dk, pk, sname in ((orders, "d", "pl", ""), (orders["no180"], "d1", "pl1", " (no 180)")):
            main = sec is orders
            if len(c.get(dk) or []) != len(lv):
                bad.append(f"island card {r['name']}{sname}: one order line per live class")
                continue
            ws = {}
            for i, d in zip(lv, c[dk]):
                v = sec["orders"].get(f'{r["name"]}#{i}')
                tag = f"island card {r['name']} class {i}{sname}"
                if not d or not v or len(d) != 3:
                    bad.append(f"{tag}: no order line")
                    continue
                w = int.from_bytes(base64.b64decode(v["w"]), "little")
                ni = v["n"][3]
                if pc(w) != ni or (main and ni <= 0) or w & ~full:
                    bad.append(f"{tag}: w is not the n_inf orders")
                    continue
                ws[i] = w
                if main:
                    w180[i] = w
                    if [pc(w & pre[q]) for q in orders["pairs"]] != v["pairs"]:
                        bad.append(f"{tag}: the pair counts are not w's")
                elif i in w180 and w & ~w180[i]:
                    bad.append(f"{tag}: an order builds the class without 180 but not with it")
                if d != [v["n"][0], ni, r["held"]]:
                    bad.append(f"{tag}: the order line is not (n0, n_inf, held)")
            for key, ik, kname in (("plans", pk, ""), ("easy", pk + "e", " easiest-first")):
                tag = f"island card {r['name']} plan{sname}{kname}"
                pl = sec[key].get(r["name"])
                if pl is None or len(ws) != len(lv):
                    bad.append(f"{tag}: no plan")
                    continue
                # the order the steps must name their classes in: best PC rate first (the live-class order), or the class
                # most dealt orders build first, ties by class index
                seq = lv if key == "plans" else sorted(lv, key=lambda i: (-pc(ws[i]), i))
                B = 0
                for w in ws.values():
                    B |= w
                nb = full & ~B
                if pl["none"] != pc(nb):
                    bad.append(f"{tag}: the never-built count")
                U = full  # every order is undecided; no rule may hand an order to anything it does not build
                for cj, n in pl["nr"]:
                    if not cj or len(set(cj)) != len(cj) or len(cj) > 3 or any(q not in pre for q in cj):
                        bad.append(f"{tag}: never-built rule {cj} is malformed")
                        continue
                    m = conj(cj)
                    if m & U & ~nb:
                        bad.append(f"{tag}: never-built rule {','.join(cj)} matches an order some class builds")
                        continue
                    for q in cj:
                        if len(cj) > 1 and not conj([x for x in cj if x != q]) & U & ~nb:
                            bad.append(f"{tag}: never-built rule {','.join(cj)} is not minimal")
                    if pc(m & U) != n or n <= 0:
                        bad.append(f"{tag}: never-built rule {','.join(cj)}'s count")
                    U &= ~m
                last = -1
                for i, rs, tot in pl["steps"]:
                    if i not in ws or seq.index(i) <= last:
                        bad.append(f"{tag}: step class {i} is not a live class after the last step")
                        continue
                    last = seq.index(i)
                    w = ws[i]
                    if not rs or tot != sum(n for _c, n in rs):
                        bad.append(f"{tag}: step {i}'s total")
                    for cj, n in rs:
                        if not cj or len(set(cj)) != len(cj) or len(cj) > 3 or any(q not in pre for q in cj):
                            bad.append(f"{tag}: step {i} rule {cj} is malformed")
                            continue
                        m = conj(cj)
                        if m & U & ~w:
                            bad.append(f"{tag}: step {i} rule {','.join(cj)} matches an order that does not build the class")
                            continue
                        for q in cj:
                            if len(cj) > 1 and not conj([x for x in cj if x != q]) & U & ~w:
                                bad.append(f"{tag}: step {i} rule {','.join(cj)} is not minimal")
                        if pc(m & U) != n or n <= 0:
                            bad.append(f"{tag}: step {i} rule {','.join(cj)}'s count")
                        U &= ~m
                if pl["else"] is not None:
                    i, n = pl["else"]
                    if i not in ws or seq.index(i) <= last or U & ~ws[i] or n != pc(U):
                        bad.append(f"{tag}: the else class does not build every order left")
                    else:
                        U = 0
                if pl["open"] != pc(U & B):
                    bad.append(f"{tag}: the open count")
                if pl["none_open"] != pc(U & nb):
                    bad.append(f"{tag}: the never-built orders no rule decides")
                if c.get(ik) != card_plan(sec, r, key):
                    bad.append(f"{tag}: the island plan is not the artefact's")
            if len(ws) == len(lv):
                bad += audit_simple(sec, r, ws, pre, full, c.get("sp" if main else "sp1"), sname)
    return bad


def audit_simple(sec, r, ws, pre, full, isl, sname):
    """The simple plan re-derived from `w` by a second route: every set of one to three live classes (no early stop),
    each half's orders handed in turn to the set's classes best PC rate first, the half's key (buildable orders left,
    minus the PC deals taken, classes), the pair minimising the sum of its halves' keys, first in IJLOSTZ pair order on
    a tie. The artefact's pair, chains, counts, opens and never-built count must be exactly that, and the island's
    `sp` / `sp1` must be card_simple's reading of it."""
    tag = f"island card {r['name']} simple plan{sname}"
    sp = sec["simple"].get(r["name"])
    if sp is None:
        return [f"{tag}: no simple plan"]
    p5 = {i: r["classes"][i][2] for i in ws}
    key = (tuple(sorted(ws.items())), tuple(sorted(p5.items())), full)
    exp = _SIMPLE_MEMO.get(key)
    if exp is None:
        exp = _SIMPLE_MEMO[key] = _simple_exp(ws, p5, pre, full)
    bad = []
    if sp != exp:
        bad.append(f"{tag}: not the plan w gives ({sp} against {exp})")
    if isl != card_simple(sec, r):
        bad.append(f"{tag}: the island plan is not the artefact's")
    return bad


# audit_simple's expected plan is a pure function of the classes' order sets, their PC rates and the order count (`pre` is a
# fixed function of the permutation table), so it is memoised by those VALUES: a mutant that edits any of them misses the
# memo and is recomputed, and the comparison with the artefact and the island always runs.
_SIMPLE_MEMO = {}


def _simple_exp(ws, p5, pre, full):
    pc = int.bit_count
    order = sorted(ws, key=lambda i: (-p5[i], i))
    B = 0
    for w in ws.values():
        B |= w
    cands = [list(c) for n in (1, 2, 3) for c in itertools.combinations(order, n)]

    def best_half(H):
        H &= B
        top = None
        for c in cands:
            left, take, deals = H, [], 0
            for i in c:
                t = left & ws[i]
                take.append([i, pc(t)])
                deals += p5[i] * pc(t)
                left &= ~t
            k = (pc(left), -deals, len(c))
            if top is None or k < top[0]:
                top = (k, take, pc(left))
        return top
    want = None
    for a, b in itertools.combinations("IJLOSTZ", 2):
        h = [best_half(pre[a + b]), best_half(pre[b + a])]
        k = tuple(x + y for x, y in zip(h[0][0], h[1][0]))
        if want is None or k < want[0]:
            want = (k, a + b, h)
    _k, pr, h = want
    return {"pair": pr, "halves": [{"chain": x[1], "open": x[2]} for x in h], "none": pc(full & ~B)}


_B1R = re.compile(r'<span data-fl="(\w+)" data-b1r="(\w+),(\w?),(\w?),(\d+),(\d+)"( hidden)?>(.*?)</span>', re.S)
_B1R_SETS = None


def _b1r_sets():
    """{"xy": the indices of the dealt orders where x comes before y}, as Python sets built from each order's string: a
    second route to `_pre_masks`' bitmasks for the audit."""
    global _B1R_SETS
    if _B1R_SETS is None:
        P = order_perms()
        _B1R_SETS = {x + y: frozenset(i for i, o in enumerate(P) if o.index(x) < o.index(y))
                     for x in P7 for y in P7 if x != y}
    return _B1R_SETS


_B1R_MEMO = {}


def _b1r_core(va, vb, lim, S):
    """For two first-bag vectors and a budget: the sizes of each hand's covered set and the union, each precedence's
    coverage (x before y on this hand, y before x on the mirror) and the largest. Memoised by the vector STRINGS and the
    budget, so a mutant that edits a vector misses the memo; the comparison with the printed span always runs."""
    key = (va, vb, lim)
    got = _B1R_MEMO.get(key)
    if got is None:
        A = {i for i, c in enumerate(va) if c != "." and int(c) <= lim}
        B = {i for i, c in enumerate(vb) if c != "." and int(c) <= lim}
        covs = {p: len(A & S[p]) + len(B & S[p[1] + p[0]]) for p in S}
        got = _B1R_MEMO[key] = (len(A), len(B), len(A | B), covs, max(covs.values()))
    return got


def audit_b1r(body, r, m, vecs, C):
    """The card's bag-1 hand line, recomputed from the two first-bag vectors without the bitmask route: one span per
    budget in BK order, the opening budget shown; the hands' covered sets and the union; the printed rule's coverage; that
    no other precedence covers more; that a no-rule line is only printed when one hand alone covers the union; the text."""
    name = r["name"]
    sp = _B1R.findall(body)
    if [x[0] for x in sp] != BK or [not x[6] for x in sp] != [k == BK_SHOWN for k in BK]:
        return [f"card {name}: the bag-1 hand line is not one span per budget with the opening one shown"]
    if name not in vecs or m["name"] not in vecs:
        return [f"card {name}: no first-bag vector for the board or its mirror"]
    va, vb = vecs[name], vecs[m["name"]]
    S = _b1r_sets()
    out = []
    for k, kind, x, y, cov, e, _h, txt in sp:
        lim = 9 if k == "inf" else int(k)
        nA, nB, nU, covs, top = _b1r_core(va, vb, lim, S)
        cov, e = int(cov), int(e)
        if e != nU:
            out.append(f"card {name}: the bag-1 union at budget {k} is {e}, recomputed {nU}")
            continue
        if kind == "this":
            ok = not x and not y and cov == e and nA == e
        elif kind == "mirror":
            ok = not x and not y and cov == e and nB == e and nA < e
        elif kind == "rule" and x in P7 and y in P7 and x != y:
            ok = nA < e and nB < e and cov == covs[x + y] == top
        else:
            ok = False
        if not ok:
            out.append(f"card {name}: the bag-1 hand rule at budget {k} ({kind} {x}<{y} {cov}/{e}) is not the recomputed one")
            continue
        want = C["b1r_lead"] + b1r_text(C, (kind, x, y, cov, e), r["held"], m["held"])
        if html.unescape(txt) != want:
            out.append(f"card {name}: the bag-1 hand sentence at budget {k} is not its rule's")
    return out


def ex_atk(b, k, at):
    """The four attack figures of a card at budget `k` as display strings, recomputed with integers from the cum counts and the
    artefact's per-class sums (a second reading of `atk_strings`): [expected, PC share, fail average, unrestricted]."""
    c = b["cum"][k]
    tot = c[-1]
    if not tot:
        return ["未計"] * 4
    d = [c[i] - (c[i - 1] if i else 0) for i in range(len(c))]
    den = tot * BAG
    a = sum(x * (u[0] + u[1]) for x, u in zip(d, at))
    pc = sum(x * u[0] for x, u in zip(d, at))
    fl = sum(x * u[1] for x, u in zip(d, at))
    nf = sum(x * (BAG - q[2]) for x, q in zip(d, b["classes"]))
    fr = sum(x * u[2] for x, u in zip(d, at))

    def fl1(num, dn):
        n = (10 * num) // dn
        return f"{n // 10}.{n % 10}"
    return [fl1(6 * den + a, den), pct(Fraction(pc, 6 * den + a)), fl1(fl, nf) if nf else "–", fl1(6 * den + fr, den)]


def ex_atk_rank(R, ats, k):
    """Competition ranks and card orders by expected attack over all deals (built x given built) at budget `k`, recomputed from the display-independent integers."""
    v = []
    for r, _p in R:
        tot = r["cum"][k][-1]
        c = r["cum"][k]
        d = [c[i] - (c[i - 1] if i else 0) for i in range(len(c))]
        v.append(None if not tot else Fraction(6 * tot * BAG + sum(x * (u[0] + u[1]) for x, u in zip(d, ats[r["name"]])), BAG ** 3))
    rk, order = [], [0] * len(R)
    for i, x in enumerate(v):
        rk.append("–" if x is None else "#" + str(1 + sum(1 for y in v if y is not None and y > x)))
    seq = sorted(range(len(R)), key=lambda i: (v[i] is None, -(v[i] or 0), i))
    for pos, i in enumerate(seq):
        order[i] = pos
    return rk, order


def audit_atk(page, R, PR, L, spin, island, cards):
    """The first-three-bag attack ranking: the artefact is this page's spin mode's, every printed figure is the recomputed one,
    the island's strings, ranks and orders are the recomputed ones, the sort bar defaults to the PC ranking and every caveat
    sentence is printed with the artefact's own settings."""
    bad = []
    at, A = L["atk"], PR["atk"]
    if spin and bool(at["meta"].get("no180")) != (spin == "no180"):
        bad.append(f"the {spin} page loads the attack artefact of the other spin mode")
    if at["meta"].get("bad_plans") != 0 or at["meta"].get("report_eligible") is not False or at["meta"].get("constructed") is not True:
        bad.append("the attack artefact is not constructed, quarantined and free of refused plans")
    for name, _rk, body in cards:
        rr = next(r for r, _ in R if r["name"] == name)
        got = [html.unescape(x) for x in [(re.search(rf'data-f="{f}">(.*?)</b>', body, re.S) or [0, ""])[1] for f in ("aex", "ash", "afl", "afr")]]
        if got != ex_atk(rr, BK_SHOWN, at["rows"][name]):
            bad.append(f"card {name}: the attack figures {got} are not the recomputed {ex_atk(rr, BK_SHOWN, at['rows'][name])}")
    sb = re.search(r'<div class="bar" data-bar="sort">(.*?)</div>', page, re.S)
    if not sb or re.findall(r'aria-pressed="(\w+)" data-s="(\w+)"', sb.group(1)) != [("true", "pc"), ("false", "atk")]:
        bad.append("the sort bar is missing or does not open on the PC ranking")
    if island is not None:
        if island.get("sort_default") != SORT_DEFAULT:
            bad.append("the island's default sort is not the PC ranking")
        for r, _ in R:
            c = island["cards"][r["name"]]
            if c.get("ak") != {k: ex_atk(r, k, at["rows"][r["name"]]) for k in BK}:
                bad.append(f"island card {r['name']}: the attack figures are not the recomputed ones")
        for k in BK:
            rk, od = ex_atk_rank(R, at["rows"], k)
            for n, (r, _) in enumerate(R):
                c = island["cards"][r["name"]]
                if c.get("ar", {}).get(k) != rk[n] or c.get("ao", {}).get(k) != od[n]:
                    bad.append(f"island card {r['name']}: the rank or order by expected attack at budget {k} is not the recomputed one")
    m = at["meta"]
    fm = {"beam": f'<b data-atk="beam">{m["beam"]}</b>', "pcnodes": f'<b data-atk="pcnodes">{m["pcnodes"]}</b>',
          "upc": f'<b data-atk="u_pc">{m["u_pc"]}</b>', "uclean": f'<b data-atk="u_clean">{m["u_clean"]}</b>',
          "nl": f'<b data-atk="nlines">{m["nlines"]}</b>'}
    for t in A["caveat"]:
        if f"<li>{t.format(**fm)}</li>" not in page:
            bad.append(f"an attack caveat sentence is missing or carries another figure: {t[:20]}")
    if A["sort_note"] not in page or f'<p class="muted sm" data-atk="rules">{_esc(m["rules"])}</p>' not in page:
        bad.append("the attack ranking's note or the artefact's rules text is missing")
    return bad


# set True only in a selftest worker, where the verdict is bool(bad): audit() then returns at its first finding
_FIRST_FAIL = False


def audit(page, art, cat, PR, pcxd=None, builds=None, L=None, orders=None, spin=None):
    builds = builds if builds is not None else load_builds()
    L = L if L is not None else load_sets()
    orders = orders if orders is not None else load_orders()
    pcxd = pcxd if pcxd is not None else load_pcx()
    bad = RP.audit_quarantine(page, [RS.EYEBROW, RS.NO_CLAIM, PR["quarantine"]], DATA_ID)
    bad += audit_sets(page, art, cat, PR, L)
    if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
        return bad
    if PR["held_note"] not in page or f'<a href="{HELD_PAGE}">' not in page:
        bad.append("the note or the link to the reference page is missing")
    if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
        return bad
    bad += spin_bad(page, PR, spin)
    if set(page) & SIMPLIFIED:
        bad.append(f"the page carries simplified glyph(s) {sorted(set(page) & SIMPLIFIED)}")
    # every prose key the script reads from D.cl must be one the island carries
    used = set(re.findall(r"D\.cl\.(\w+)", page))
    if used - set(CL_KEYS):
        bad.append(f"the script reads prose key(s) {sorted(used - set(CL_KEYS))} the island does not carry")
    if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
        return bad
    R, U, M_ = ranked(art, cat), unranked(art, cat), mid(art, cat)
    RA = card_ra(art, cat)
    RALL = ranked_all(art, cat)
    b1lib = bag1_library()
    th = threshold(art)
    by = mirror_index(art)
    cards = _CARD.findall(page)
    if [c[0] for c in cards] != [r["name"] for r, _ in R]:
        bad.append(f"the cards are not the ranked pairs in rank order (page {len(cards)}, artefact {len(R)})")
        return bad
    # the pruning numbers and the mirror sentence
    pr = {k: v for k, v in _PR.findall(page)}
    want_pr = {k: str(v) for k, v in pr_figs(art).items()}
    if pr != want_pr:
        bad.append(f"the printed pruning numbers {pr} are not the artefact's {want_pr}")
    # the artefact's per-kind pruning numbers are its own boards': kept = the boards of that kind, placed ones first
    kd = art["prune"]["kinds"]
    for k in KINDS:
        if sum(1 for b in art["boards"] if b["kind"] == k) != kd[k][1] or kd[k][1] > kd[k][0]:
            bad.append(f"the artefact's pruning numbers for kind {k} {kd[k]} are not its boards'")
    if kd["placed"][0] + kd["held"][0] != art["prune"]["boards_total"] or kd["placed"][1] + kd["held"][1] != art["prune"]["kept"]:
        bad.append("the artefact's pruning totals are not the sum over its kinds")
    kinds_seq = [b["kind"] for b in art["boards"]]
    if kinds_seq != sorted(kinds_seq, key=KINDS.index):
        bad.append("the artefact's boards are not the placed ones first")
    for b in art["boards"]:
        letters = sorted(k for k, _ in b["pieces"])
        if b["kind"] == "held":
            if letters != sorted("IJLOSZ") or b["held"] != "T" or not b["name"].startswith("h"):
                bad.append(f"board {b['name']}: a held board is not the six pieces IJLOSZ with the T in hold")
        elif letters.count("T") != 1 or b["held"] == "T" or not b["name"].startswith("t") or len(set(letters)) != len(letters):
            bad.append(f"board {b['name']}: a placed board is not six distinct pieces with exactly one T")
        if by[b["mirror"]]["kind"] != b["kind"]:
            bad.append(f"board {b['name']}: its mirror is of the other kind")
    # the kind attribute of every card and the kind bar's counts
    ck = dict(_CARDKIND.findall(page))
    if ck != {r["name"]: r["kind"] for r, _ in R}:
        bad.append("a card's data-kind is not its board's kind in the artefact")
    kb = {k: html.unescape(v) for k, v in _KBTN.findall(page)}
    if kb != kind_labels(R, PR):
        bad.append(f"the kind bar {kb} is not the recomputed {kind_labels(R, PR)}")
    for name, body in ((n, b) for n, _rk, b in cards):
        rr = next(r for r, _ in R if r["name"] == name)
        if f'<span class="kc kc-{rr["kind"]}" data-kc="1">{_esc(PR["card"]["kind_" + rr["kind"]])}</span>' not in body:
            bad.append(f"card {name}: the kind chip is missing or of the other kind")
    if PR["mirror_assumed" if art["mirror"]["assumed"] else "mirror_counted"] not in page:
        bad.append("the mirror sentence does not match the artefact's `mirror.assumed`")
    if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
        return bad
    # the artefact's own invariants a page figure rests on
    seen = set()
    for r, _ in R:
        if ex_classes(cat, r) != [tuple(c) for c in r["classes"]]:
            bad.append(f"board {r['name']}: the artefact's classes are not what its shapes' tilings give")
        if len(holders(cat, r)) != len(live(r)):
            bad.append(f"board {r['name']}: a class that ends deals has no tiling holding the board")
        for k in BK:
            c = r["cum"][k]
            if any(c[i] > c[i + 1] for i in range(len(c) - 1)) or c[-1] > N2:
                bad.append(f"board {r['name']}: cum[{k}] is not a non-decreasing count within 5040^2")
        for a, b2 in zip(BK, BK[1:]):
            if r["cum"][a][-1] > r["cum"][b2][-1]:
                bad.append(f"board {r['name']}: the soft-drop budgets are not monotone")
    if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
        return bad
    RD = rank_data(art, RA, len(R))
    rk, od = RD["both"]
    fam = families(art, cat)
    audit_layouts(art, bad)
    if "4 巡" in page or "第 4 包" in page:
        bad.append("the page mentions a 4th bag: this page counts bag 3 only")
    rkm = {r["name"]: rk[BK_SHOWN][i] for i, (r, _) in enumerate(R)}
    card_at = {}  # name -> where `data-card="name"` first occurs, i.e. page.index of it, found in one pass
    for cm in _CARDAT.finditer(page):
        card_at.setdefault(cm.group(1), cm.start())
    if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
        return bad
    for n, (name, rkt, body) in enumerate(cards):
        if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
            return bad
        r, m = R[n]
        f = {k: re.sub(r"<[^>]+>", "", html.unescape(v)) for k, v in OP._FIG.findall(body)}
        ex = ex_strings(r)
        want = ex[BK_SHOWN]
        if [f.get("two"), f.get("pc3"), f.get("joint")] != want:
            bad.append(f"card {name}: printed figures {[f.get('two'), f.get('pc3'), f.get('joint')]} are not the recomputed {want}")
        if [f.get("tsd"), f.get("tsdj")] != ex_tstrings(r, L["pt"][name])[BK_SHOWN]:
            bad.append(f"card {name}: the TST->TSD->PC figures are not the recomputed ones")
        eap = {k: re.sub(r"<[^>]+>", "", html.unescape(v)) for k, v in re.findall(r'data-ea="(\w+)"[^>]*>(.*?)</b>', body, re.S)}
        if eap != ex_attack(r, L["pt"][name]):
            bad.append(f"card {name}: the expected-attack lower bounds {eap} are not the recomputed {ex_attack(r, L['pt'][name])}")
        mm = re.search(r'data-mem="1">(.*?)</b>', body, re.S)
        if not mm or html.unescape(mm.group(1)) != mem_text(PR["card"], ex_mem(orders, name)):
            bad.append(f"card {name}: the step/rule count of the decision list is not the recomputed one")
        me = re.search(r'data-easy="1">(.*?)</b>', body, re.S)
        if not me or html.unescape(me.group(1)) != ex_easy(PR["card"], orders, r):
            bad.append(f"card {name}: the easiest-first line is not the recomputed one")
        bad += audit_b1r(body, r, m, L["vecs"], PR["card"])
        if any(not 0 <= q <= c[2] for q, c in zip(L["pt"][name], r["classes"])):
            bad.append(f"card {name}: a TST->TSD->PC count is over the class's any-PC count")
        if [f.get("sd0"), f.get("sd1"), f.get("sd2")] != [ex[k][2] for k in ("0", "1", "2")]:
            bad.append(f"card {name}: the soft-drop line is not the recomputed one")
        if "未計" in want and "0%" in (f.get("pc3"),):
            bad.append(f"card {name}: a 0% PC where 未計 is required")
        cm = re.search(r'data-cnt="1">(.*?)</div>', body, re.S)
        if not cm or html.unescape(cm.group(1)) != ex_counts(r, BK_SHOWN, PR["card"]):
            bad.append(f"card {name}: the counts line is not the recomputed one at the opening budget")
        sm = re.search(r'<div class="src">(.*?)</div>', body, re.S)
        src = html.unescape(sm.group(1)) if sm else ""
        body_src = re.sub(r"^【[^】]*】", "", src)
        for sid in r["shapes"]:
            for nm in cat[sid]["names"]:
                if sid < ID_OFFSET and route_of(nm) and ROUTE[route_of(nm)] not in body_src and len(body_src.split(", ")) < 4:
                    bad.append(f"card {name}: the title lacks the route opener {ROUTE[route_of(nm)]}")
        bm = re.search(r'data-b1="([^"]*)" data-b1s="([^"]*)"', body)
        b1x, b1s = bag1_names(r, b1lib)
        if not bm or [html.unescape(bm.group(1)), html.unescape(bm.group(2))] != ["|".join(b1x), "|".join(b1s)]:
            bad.append(f"card {name}: the bag-1 names are not the recomputed {b1x} / {b1s}")
        for nm in b1x:
            if PR["b1_prefix"].format(n="、".join(b1x)) not in src:
                bad.append(f"card {name}: the title lacks the bag-1 opener {nm}")
        if b1x and not _b1_grid_check(r, b1x, b1lib):
            bad.append(f"card {name}: a named bag 1 does not draw the same board cell for cell")
        if f'（hold {r["held"]}）' not in src:
            bad.append(f"card {name}: the title does not name the hold piece")
        if rkt != rk[BK_SHOWN][n]:
            bad.append(f"card {name}: the opening rank {rkt} is not the recomputed {rk[BK_SHOWN][n]}")
        shown_rk = _RKNUM.search(page, card_at[name]).group(1)
        if shown_rk != rkt:
            bad.append(f"card {name}: the rank badge and its data-rk differ")
        mm = _MIR.search(body)
        em = ex_strings(m)
        if not mm or (mm.group(1) == "1") != (em == ex):
            bad.append(f"card {name}: the mirror line says the wrong thing about the mirror board")
        elif mm.group(1) == "0":
            got = {k: v for k, v in _MF.findall(mm.group(2))}
            if got != {k: " · ".join(em[k]) for k in BK}:
                bad.append(f"card {name}: the mirror board's figures are not the recomputed ones")
        if by[r["mirror"]] is not m:
            bad.append(f"card {name}: the mirror board is not the artefact's")
        # the two-hand joint in the card head: the artefact's policy over the board and its mirror, per budget
        # the with-mirror pair line: the policy over the card's board and its mirror board
        pm = re.search(r'data-pair="1">(.*?)</div>', body, re.S)
        try:
            PP = pair_of(art, r["name"], m["name"])
        except KeyError:
            PP = None
        if PP is None or not pm:
            bad.append(f"card {name}: the with-mirror pair line or its artefact entry is missing")
        else:
            wp = {k: PR["card"]["pair_line"].format(a=fam_strings(PP, k)[0], b=fam_strings(PP, k)[1], c=fam_strings(PP, k)[2])
                  for k in BK}
            gp = {k: html.unescape(v) for k, v in re.findall(r'data-fl="(\w+)"[^>]*>(.*?)</span>', pm.group(1))}
            if gp != wp:
                bad.append(f"card {name}: the with-mirror pair line is not the recomputed one")
            jp = Fraction(PP["num"][BK_SHOWN][1], N2 * BAG)
            if jp < max(figs(r, BK_SHOWN)[2], figs(m, BK_SHOWN)[2]):
                bad.append(f"card {name}: the with-mirror joint is below a hand's own")
        # the hold-swap family: the card's best layout, its variants' own joints, its policy figures
        fb = re.search(r'<details class="fam" data-fam="(\d+)">(.*?)</details>', body, re.S)
        idx = card_layouts(r, m, art, fam[0])
        if not idx:
            if fb:
                bad.append(f"card {name}: a family block on a board with no layout")
        elif not fb or int(fb.group(1)) != idx[0]:
            bad.append(f"card {name}: the family block is missing or is not the best layout {idx[0]}")
        else:
            FL = art["families"]["list"][idx[0]]
            fbody = fb.group(2)
            rows = re.findall(r'<tr data-fv="(\w+)">(.*?)</tr>', fbody, re.S)
            if [x for x, _ in rows] != FL["variants"]:
                bad.append(f"card {name}: the family rows {[x for x, _ in rows]} are not the layout's {FL['variants']}")
            byn = all_boards(art)
            for j, (vn, rb) in enumerate(rows):
                v = byn.get(vn)
                got = dict(re.findall(r'data-fg="(\w+)">(.*?)</td>', rb))
                if v is None or got != {k: ex_strings(v)[k][2] for k in BK}:
                    bad.append(f"card {name}: family variant {vn}'s figures are not its recomputed joints")
                if vn not in {b["name"] for b in art["boards"]} and ("<a " in rb or 'data-fr="1">–</td>' not in rb):
                    bad.append(f"card {name}: family variant {vn} has no card, so it takes no rank and no link")
                pk = dict(re.findall(r'data-fl="(\w+)"[^>]*>(\d+)</span>', rb))
                if pk != {k: str(FL["pick"][k][j]) for k in BK}:
                    bad.append(f"card {name}: family variant {vn}'s picked orders are not the artefact's")
            ff = re.search(r'<tr data-ffam="1">(.*?)</tr>', fbody, re.S)
            if not ff:
                bad.append(f"card {name}: the family row is missing")
            else:
                got = dict(re.findall(r'data-ff="(\w+)">(.*?)</td>', ff.group(1)))
                if got != {k: fam_strings(FL, k)[2] for k in BK}:
                    bad.append(f"card {name}: the family joints are not the recomputed ones")
                tot = dict(re.findall(r'data-fl="(\w+)"[^>]*>(\d+)</span>', ff.group(1)))
                if tot != {k: str(sum(FL["pick"][k])) for k in BK}:
                    bad.append(f"card {name}: the family's built-order totals are not the picks' sum")
            lm = re.search(r'data-fline="1">(.*?)</p>', fbody, re.S)
            want = {k: PR["card"]["fam_line"].format(a=fam_strings(FL, k)[0], b=fam_strings(FL, k)[1], c=fam_strings(FL, k)[2]) for k in BK}
            got = {k: html.unescape(v) for k, v in re.findall(r'data-fl="(\w+)"[^>]*>(.*?)</span>', lm.group(1))} if lm else {}
            if got != want:
                bad.append(f"card {name}: the family line is not the recomputed one")
            bm = re.search(r'data-fboth="1">(.*?)</p>', fbody, re.S)
            wb = {k: PR["card"]["fam_both"].format(a=fam_strings(FL["both"], k)[0], b=fam_strings(FL["both"], k)[1],
                                                    c=fam_strings(FL["both"], k)[2]) for k in BK}
            gb = {k: html.unescape(v) for k, v in re.findall(r'data-fl="(\w+)"[^>]*>(.*?)</span>', bm.group(1))} if bm else {}
            if gb != wb:
                bad.append(f"card {name}: the family's with-mirror line is not the recomputed one")
            mir = {byn[x]["mirror"] for x in FL["variants"]}
            if set(FL["both"]["variants"]) != set(FL["variants"]) | mir:
                bad.append(f"card {name}: the family's with-mirror variants are not the variants and their mirror boards")
            om = re.search(r'data-fother="1">(.*?)</p>', fbody, re.S)
            if (len(idx) > 1) != bool(om) or (om and html.unescape(om.group(1)) != PR["card"]["fam_other"].format(n=len(idx) - 1)):
                bad.append(f"card {name}: the note on the other layouts is wrong")
    if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
        return bad
    # ranks and orders, recomputed from the artefact's raw counts: the two-hand figure from `families.pairs`, the single hand from `cum`
    def pj_of(r, k):
        return Fraction(pair_of(art, r["name"], by[r["mirror"]]["name"])["num"][k][1], N2 * BAG)

    def sj_of(r, k):
        return Fraction(sum((r["cum"][k][i] - (r["cum"][k][i - 1] if i else 0)) * r["classes"][i][2] for i in range(len(r["classes"]))), N2 * BAG)
    floor = min(Fraction(1), 2 * th) if art["prune"].get("by") != "pair" else th
    RAr = [r for r, _ in RA]
    if len(RA) != len(R) + len(M_) or [r["name"] for r in RAr] != [r["name"] for r, _ in R] + [r["name"] for r, _ in M_]:
        bad.append("the ranked pairs are not the cards followed by the folded table's pairs")
    pos = {r["name"]: i for i, (r, _) in enumerate(RALL)}
    if sorted(r["name"] for r in RAr) != sorted(pos) or any(
            [pos[r["name"]] for r, _ in part] != sorted(pos[r["name"]] for r, _ in part) for part in (R, M_)):
        bad.append("the cards or the folded table's pairs are not the ranked pairs in rank order")
    if any(pj_of(r, BK_SET) <= th for r in RAr) or any(pj_of(r, BK_SET) > th for r, _ in U):
        bad.append("a pair is on the wrong side of the threshold at the unlimited budget")
    # the learn names, recounted from the sets themselves: every member of every 學邊幾個 set and every ladder budget
    ln = learn_names((L["S"], L["Sref"]))
    if set(art.get("learn", ())) != ln:
        bad.append("the artefact's learn names are not the sets' members")
    def on_card(r, p):
        return pj_of(r, BK_SET) > CARD_MIN or r["name"] in ln or p["name"] in ln
    if any(not on_card(r, p) for r, p in R) or any(on_card(r, p) for r, p in M_):
        bad.append("a pair is on the wrong side of the card line")
    # every learn board in a ranked pair is on a card; one in a pair at or under the threshold has no rank and
    # no card, and the learn page draws it 「排行冇卡（門檻以下）」
    in_rall = {b["name"] for r, p in RALL for b in (r, p)}
    in_u = {b["name"] for r, p in U for b in (r, p)}
    if not (ln & in_rall) <= {b["name"] for r, p in R for b in (r, p)} or not ln <= in_rall | in_u:
        bad.append("a learn board in a ranked pair is on no card")
    if [pj_of(r, BK_SET) for r, _ in RALL] != sorted((pj_of(r, BK_SET) for r, _ in RALL), reverse=True):
        bad.append("the ranked pairs are not in descending two-hand joint")
    for r in RAr:
        mm_ = by[r["mirror"]]
        for k in BK:
            if not max(sj_of(r, k), sj_of(mm_, k)) <= pj_of(r, k) <= min(Fraction(1), sj_of(r, k) + sj_of(mm_, k)):
                bad.append(f"board {r['name']}: the two-hand joint at budget {k} is outside the sandwich of its two hands")
    for k in BK:
        jb = [pj_of(r, k) for r in RAr]
        js = [sj_of(r, k) for r in RAr]
        # competition ranks recounted by walking the joints in descending order (the renderer bisects instead): a value's
        # rank is 1 + the position of the first value equal to it
        comp = {}
        for md, jj in (("both", jb), ("one", js)):
            c = {}
            for at, x in enumerate(sorted(jj, reverse=True)):
                c.setdefault(x, at + 1)
            comp[md] = c
        for i, r in enumerate(RAr):
            for md, jj, lim in (("both", jb, floor), ("one", js, th)):
                shown = RD[md][0][k][i]
                if (shown != "–") != (jj[i] > lim):
                    bad.append(f"board {r['name']}: a {md} rank at budget {k} is printed at or below its floor, or missing above it")
                elif shown != "–" and shown != f"#{comp[md][jj[i]]}":
                    bad.append(f"board {r['name']}: the {md} rank at budget {k} is not the competition rank of its joint")
        for md, jj in (("both", jb), ("one", js)):
            o = RD[md][1][k]
            if sorted(o) != list(range(len(R))) or [i for i, _ in sorted(enumerate(o), key=lambda x: x[1])] != \
                    sorted(range(len(R)), key=lambda i: (-jj[i], i)):
                bad.append(f"budget {k}: the {md} card order is not by that mode's figure")
    if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
        return bad
    bad += audit_pcx(cards, R, cat, pcxd)
    if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
        return bad
    # the ranking table, the folded mid table and the unranked table
    got = [(n, {k: re.sub(r"<[^>]+>", "", v) for k, v in _G.findall(b)}) for n, b in _TROW.findall(page)]
    exp_order = sorted(range(len(R)), key=lambda i: (-pj_of(R[i][0], TABLE_BK), i))[:TABLE_SHOWN]
    if [g[0] for g in got] != [R[i][0]["name"] for i in exp_order]:
        bad.append("the ranking table is not the recomputed ranking")
    else:
        for (name, fg), i in zip(got, exp_order):
            r0 = R[i][0]
            if [fg.get(k) for k in BK] != [pct(pj_of(r0, k)) for k in BK] or fg.get("main") != rk[BK_SHOWN][i] \
                    or fg.get("one") != pct(sj_of(r0, TABLE_BK)):
                bad.append(f"ranking table row {name}: figures are not the recomputed ones")
    gm = [(n, {k: re.sub(r"<[^>]+>", "", v) for k, v in _G.findall(b)}) for n, b in _MROW.findall(page)]
    if [g[0] for g in gm] != [r["name"] for r, _ in M_]:
        bad.append("the folded table is not the artefact's pairs between the card line and the unranked ones, in order")
    else:
        for j, ((name, fg), (r0, _)) in enumerate(zip(gm, M_)):
            if [fg.get(k) for k in BK] != [pct(pj_of(r0, k)) for k in BK] or fg.get("main") != rk[BK_SHOWN][len(R) + j] \
                    or fg.get("one") != pct(sj_of(r0, BK_SET)):
                bad.append(f"folded table row {name}: figures are not the recomputed ones")
    if M_ and not re.search(r'<details class="inc mid">', page):
        bad.append("the folded table of the pairs under the card line is missing")
    if any(f'href="#c{r["name"]}"' in b for n, b in _MROW.findall(page) for r, _ in M_ if r["name"] == n):
        bad.append("a folded-table row links to a card that does not exist")
    gi = [(n, {k: re.sub(r"<[^>]+>", "", v) for k, v in _G.findall(b)}) for n, b in _IROW.findall(page)]
    if [g[0] for g in gi] != [r["name"] for r, _ in U]:
        bad.append("the unranked table is not the artefact's unranked pairs")
    else:
        for (name, fg), (r0, _) in zip(gi, U):
            if [fg.get(k) for k in BK] != [pct(pj_of(r0, k)) for k in BK]:
                bad.append(f"unranked table row {name}: figures are not the recomputed ones")
    if _FIRST_FAIL and bad:  # selftest workers stop at the first finding (only bool(bad) is compared)
        return bad
    # the island
    m = OP._ISLAND.search(page)
    if not m:
        bad.append("no data island")
    else:
        try:
            island = _loads_island(m.group(1))
        except ValueError:
            island = None
        try:
            built = build_data(art, cat, R, PR, builds, pcxd, orders, L["pt"], spin, L["atk"])
        except ValueError as e:
            built = None
            bad.append(f"the artefact does not build an island: {e}")
        if island != built:
            bad.append("the data island is not what the artefact builds")
        if island:
            bad += audit_builds(island, R, cat, pcxd, spin) + builds_bad(builds, no180=spin == "no180")
            bad += audit_orders(island, R, orders)
        bad += audit_atk(page, R, PR, L, spin, island if built is not None and island == built else None, cards)
        if built is not None and island == built:
            for n, (r, _) in enumerate(R):
                c = island["cards"][r["name"]]
                if c["cnt"] != {k: ex_counts(r, k, PR["card"]) for k in BK}:
                    bad.append(f"island card {r['name']}: the counts lines are not the recomputed ones")
                if c["ft"] != ex_tstrings(r, L["pt"][r["name"]]):
                    bad.append(f"island card {r['name']}: the TST->TSD->PC figures are not the recomputed ones")
                if c["f"] != ex_strings(r):
                    bad.append(f"island card {r['name']}: figures are not the recomputed ones")
                if c["rk"] != {md: {k: RD[md][0][k][n] for k in BK} for md in MODES} or c["o"] != {md: {k: RD[md][1][k][n] for k in BK} for md in MODES}:
                    bad.append(f"island card {r['name']}: the ranks and orders by hand are not the recomputed ones")
            if island.get("hand_default") != HAND_DEFAULT:
                bad.append("the island's default hand is not the page's")
                lv = live(r)
                if len(c["t"]) != len(lv):
                    bad.append(f"island card {r['name']}: not one row per live class")
                bs = piece_set(r["pieces"])
                for row, (si, left, p5) in zip(c["t"], [r["classes"][i] for i in lv]):
                    g = row[0]
                    up = {(i, ch) for i, ch in enumerate(g) if ch.isupper()}
                    H = len(g) // 10
                    cells = {(H - 1 - i // 10) * 10 + i % 10: ch for i, ch in enumerate(g) if ch != "."}
                    own = {cc: k for k, cs in r["pieces"] for cc in cs}
                    if {cc: ch for cc, ch in cells.items() if ch.isupper()} != own:
                        bad.append(f"island card {r['name']}: a row's bag-1 pieces are not the board's")
                    ok = any(set(cells) == {cc for _, cs in t["pieces"] for cc in cs} and bs <= t["set"] and t["left"] == left
                             for t in cat[r["shapes"][si]]["til"] if t["B"] > 0)
                    if not ok:
                        bad.append(f"island card {r['name']}: a row's drawing is not a tiling of its shape holding the board")
                    if row[2] != (left or "–") or row[3] != pct(Fraction(p5, BAG)):
                        bad.append(f"island card {r['name']}: a row's leftover or p5 is not the class's")
                ds = {k: deltas(r, k) for k in BK}
                for ri, row in zip(lv, c["t"]):
                    if row[4:] != [pct(Fraction(ds[k][ri], N2)) for k in BK]:
                        bad.append(f"island card {r['name']}: a row's share of the deals is not the recomputed one")
    return bad



# ------------------------------------------------------------------ audit of the 學邊幾個 section

class _TreeParse(HTMLParser):
    """The rule's nested lines as a token list: ('q', feature), ('leaf', member), ('li', a), ('/li',), ('ul',), ('/ul',)."""
    def __init__(self):
        super().__init__()
        self.tok = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "span" and "data-q" in a:
            self.tok.append(("q", a["data-q"]))
        elif tag == "span" and "data-leaf" in a:
            self.tok.append(("leaf", int(a["data-leaf"])))
        elif tag == "li":
            self.tok.append(("li", a.get("data-a")))
        elif tag == "ul":
            self.tok.append(("ul",))

    def handle_endtag(self, tag):
        if tag in ("li", "ul"):
            self.tok.append(("/" + tag,))


def parse_rule(body):
    """The decision tree a rule block's markup says, or None when it is not a well-formed binary tree."""
    p = _TreeParse()
    p.feed(body)
    tk, pos = p.tok, [0]

    def peek():
        return tk[pos[0]] if pos[0] < len(tk) else ("end",)

    def eat(k):
        if peek()[0] != k:
            raise ValueError(k)
        pos[0] += 1
        return tk[pos[0] - 1]

    def node():
        if peek()[0] == "leaf":
            return {"m": eat("leaf")[1]}
        f = eat("q")[1]
        eat("ul")
        kids = {}
        for a in ("y", "n"):
            eat("li")
            if tk[pos[0] - 1][1] != a:
                raise ValueError("li")
            kids[a] = node()
            eat("/li")
        eat("/ul")
        return {"f": f, "feature": f, "y": kids["y"], "n": kids["n"]}
    try:
        n = node()
    except ValueError:
        return None
    return n if pos[0] == len(tk) else None


def ex_set(art_by, vecs, names, bk, pt=None):
    """A second route to a set's picks: per-order tables rebuilt from the cumulative counts with exact fractions, the
    forward identity cum_b = sum_s n_s * D(b - s) checked on the way, ties to the earlier member. Returns (picks, pc3, built)."""
    lim = _lim(bk)
    tabs = []
    for n in names:
        b, v = art_by[n], [INFEAS if c == "." else int(c) for c in vecs[n]]
        cnt = collections.Counter(v)
        try:
            Dfin, Dinf = _solve_d(b["cum"], v)
        except ValueError:
            return None
        for bb in (0, 1, 2):
            if any(c * 1 for c in b["cum"][str(bb)]):
                for k, c in enumerate(b["cum"][str(bb)]):
                    if sum(cnt[s] * Dfin[bb - s][k] for s in range(bb + 1) if (bb - s) in Dfin) != c:
                        return None
        p5 = pt[n] if pt else [c[2] for c in b["classes"]]

        def at(row):
            d0, j = 0, 0
            for d, p in zip(row, p5):
                j += (d - d0) * p
                d0 = d
            return j, row[-1]
        tabs.append((v, {s: at(Dinf if bk == "inf" else Dfin[int(bk) - s]) for s in range(INFEAS)
                         if s <= lim and (bk == "inf" or (int(bk) - s) in Dfin)}))
    out, pc, bt = [], 0, 0
    for o in range(BAG):
        best = None
        for i, (v, tab) in enumerate(tabs):
            if v[o] in tab and (best is None or tab[v[o]] > best[1]):
                best = (i, tab[v[o]])
        if best is None:
            out.append("x")
        else:
            out.append(str(best[0]))
            pc += best[1][0]
            bt += best[1][1]
    return "".join(out), pc, bt


_SX_MEMO = {}


_CARDAT = re.compile(r'data-card="([^"]*)"')
_RKNUM = re.compile(r'<div class="rk num">(.*?)</div>', re.S)


_LOADS_MEMO = collections.OrderedDict()


def _loads_island(raw):
    """json.loads of a page island, memoised by its text's sha256 (the last few only: an island is megabytes once decoded).
    A mutant of the artefact leaves the page unchanged, so its audit decodes the same island the clean audit did. Callers
    only read and compare the result, never mutate it."""
    k = hashlib.sha256(raw.encode()).digest()
    if k in _LOADS_MEMO:
        _LOADS_MEMO.move_to_end(k)
        return _LOADS_MEMO[k]
    v = json.loads(raw.replace("<\\/", "</"))
    _LOADS_MEMO[k] = v
    while len(_LOADS_MEMO) > 4:
        _LOADS_MEMO.popitem(last=False)
    return v


@_idmemo
@_idmemo
def _part_digest(v):
    return hashlib.md5(json.dumps(v, sort_keys=True).encode()).digest()


def _art_digest(art):
    """The whole artefact's digest: its keys and each part's digest, a part hashed once per object (a corrupted part is a
    new object and is hashed afresh; a part a worker shares with the clean artefact is not hashed again)."""
    return tuple(sorted((k, _part_digest(v)) for k, v in art.items()))


def audit_sets(page, art, cat, PR, L):
    sx = page[page.find('<section class="sx"'):page.find("</section>", page.find('<section class="sx"')) + 10]
    isl = _SXISL.search(page)
    bar = page.find('<div class="bar" data-bar="sd">') > page.find("<main>")
    key = (hashlib.sha256((sx + (isl.group(1) if isl else "") + str(bar) + str(page.count('<div class="bar" data-bar="sd">'))
                           + str(page.find('<div class="bar" data-bar="sd">') > page.find('<section class="sx"'))).encode()).digest(),
           id(L["S"]), json.dumps(art["boards"][:1], sort_keys=True), _art_digest(art))
    if key not in _SX_MEMO:
        try:
            _SX_MEMO[key] = _audit_sets(page, art, cat, PR, L)
        except ValueError as e:
            _SX_MEMO[key] = [f"the 學邊幾個 audit cannot recompute from the artefact: {e}"]
    return list(_SX_MEMO[key])


def _audit_sets(page, art, cat, PR, L):
    S, SP, bad = L["S"], PR["sets"], []
    sec = _SX.findall(page)
    if len(sec) != 1:
        return ["the 學邊幾個 section is not on the page exactly once"]
    body = sec[0]
    if f'<p>{SP["edge_note"]}</p>' not in body:
        bad.append("the 學邊幾個 section does not say the edge C-Spin boards are left out")
    if page.count('<div class="bar" data-bar="sd">') != 1 or page.find('<div class="bar" data-bar="sd">') > page.find('<section class="sx"'):
        bad.append("the soft-drop bar is not once, above the 學邊幾個 section")
    by = all_boards(art)
    names_at = [b["name"] for b in list(art["boards"]) + list(art["xboards"])]
    posn = {n: i for i, n in enumerate(names_at)}
    R = ranked(art, cat)
    reps = {r["name"] for r, _ in R}
    rep_of = {p["name"]: r["name"] for r, p in R}
    sfx = art["mirror"]["suffix"]
    blocks = _SXBK.findall(body)
    if [b[0] for b in blocks] != BK:
        return bad + ["the section does not hold one block per soft-drop budget, in order"]
    ix = _SXISL.findall(page)
    isl = None
    if len(ix) == 1:
        try:
            isl = _loads_island(ix[0])
        except ValueError:
            isl = None
    if isl is None:
        bad.append("the section's island is missing or not JSON")
    picks_ex = {}
    for bk, blk in blocks:
        bb = S["budgets"][bk]
        rows = {(k, int(i)): (a, j, b, g, nm, tx) for k, i, a, j, b, g, nm, tx in _SXROW.findall(blk)}
        prev = None
        for k in (1, 2, 3, 4, 5):
            m = _members(S, bk, k)
            nm = [x["name"] for x in m["boards"]]
            if any(edge_cspin(cat, by[n]) for n in nm):
                bad.append(f"{bk}/{k}: the set holds a board with an edge C-Spin finish")
            if len(m["pairs"]) != k or sorted(i for q in m["pairs"] for i in q) != sorted(posn[n] for n in nm) or \
                    any(len(q) == 2 and by[names_at[q[0]]]["mirror"] != names_at[q[1]] for q in m["pairs"]):
                bad.append(f"{bk}/{k}: the set is not {k} mirror pairs whose boards are the listed ones")
            got = rows.get((bk, k))
            ex = ex_set(by, L["vecs"], nm, bk, L.get("pt"))
            if ex is None:
                bad.append(f"{bk}/{k}: a board's cumulative counts do not satisfy the soft-drop identity")
                continue
            if (ex[1], ex[2]) != (m["pc3"], m["built"]):
                bad.append(f"{bk}/{k}: the set's recomputed figures are not the artefact's")
            js = pct(Fraction(ex[1], BAG ** 3))
            want = (html.escape(SP["k_label"].format(k=k), quote=False), js, pct(Fraction(ex[2], BAG ** 2)),
                    gain_text(prev, js, SP), " ".join(nm),
                    html.escape("、".join(sx_set_names(cat, by, nm, sfx, PR)), quote=False) + " " + sx_ids(nm))
            if got is None or tuple(got) != tuple(want):
                bad.append(f"{bk}/{k}: the ladder row is not the recomputed one")
            prev = js
        wantref = ref_html(L["Sref"], bk, SP, cat, by, sfx, PR, lambda nm: ex_set(by, L["vecs"], nm, bk) or (None, 0, 0))
        if blk.count('<details class="sx-ref"') != 1 or wantref not in blk:
            bad.append(f"{bk}: the folded reference sets are not the any-PC objective's recomputed ones")
        e1, e2, e3 = (_members(S, bk, k) for k in (1, 2, 3))
        mem = [x["name"] for x in e3["boards"]]
        pk = ex_set(by, L["vecs"], mem, bk, L.get("pt"))
        picks_ex[bk] = pk[0] if pk else None
        lead = _SXLEAD.findall(blk)
        lp = lead_parts(cat, by, sfx, PR, S, bk)
        wl = [lead_html(SP, *lp)] if lp else []
        if lead != wl:
            bad.append(f"{bk}: the lead sentence is not the one the ladder gives")
        figs_ = _SXFIG.findall(blk)
        grp = sx_pairs(cat, by, mem)
        if [f[0] for f in figs_] != [r if r in ms else ms[0] for r, ms in grp]:
            bad.append(f"{bk}: the drawn boards are not one per pair of the best three")
        for (n, sh, fb), (_r, ms) in zip(figs_, grp):
            if pk and int(sh) != sum(pk[0].count(str(mem.index(x))) for x in ms):
                bad.append(f"{bk}: {n}'s share of orders is not the recomputed one")
            if html.unescape(fb).count(pct(Fraction(int(sh), BAG))) < 1 or SP["share"].format(n=sh, p=pct(Fraction(int(sh), BAG))) not in html.unescape(fb):
                bad.append(f"{bk}: {n}'s share sentence is not the figure's")
            card = f'href="#c{n if n in reps else rep_of.get(n, "")}"'
            if (n in reps or n in rep_of) != (card in fb):
                bad.append(f"{bk}: {n}'s card link is wrong")
            for x in ms:
                hx = SP["hand"].format(l=sx_label(cat, by[x], sfx, PR, by), n=pk[0].count(str(mem.index(x))) if pk else 0)
                if pk and f'data-hand="{x}">{html.escape(hx, quote=False)}<' not in fb:
                    bad.append(f"{bk}: {n} does not name the hand {x} with its share")
            if f'<b>{html.escape(sx_set_names(cat, by, ms, sfx, PR)[0], quote=False)}</b> {sx_ids(ms)}' not in fb:
                bad.append(f"{bk}: {n}'s heading is not its pair's name with the ids beside it")
            bad.extend(f"{bk}: {n}: {e}" for e in b1_tags_bad(fb, by, ms, PR))
            if f'data-np="{sx_pics(cat, by[n], sfx)}"' not in fb:
                bad.append(f"{bk}: {n}'s picture count is not the catalogue's")
            cells = len(re.findall(r"<rect", fb))
            if cells < 28:
                bad.append(f"{bk}: {n}'s drawing holds fewer than its 28 cells")
        fx = _SXFX.findall(blk)
        fxn = [x["name"] for x in S["fixed"]["boards"]]
        fv = ex_set(by, L["vecs"], fxn, bk, L.get("pt"))
        want = fixed_html(SP, set(mem) == set(fxn), sx_set_names(cat, by, fxn, sfx, PR), {"pc3": fv[1], "built": fv[2]} if fv else {"pc3": 0, "built": 0},
                          Fraction(e3["pc3"] - fv[1], BAG ** 3) if fv else 0)
        if fx != [want] or not fv or (fv[1], fv[2]) != (S["fixed"]["values"][bk]["pc3"], S["fixed"]["values"][bk]["built"]):
            bad.append(f"{bk}: the fixed-set sentence is not the recomputed one")
        rl = _SXRULE.findall(blk)
        if len(rl) != 1:
            bad.append(f"{bk}: not exactly one rule")
            continue
        depth, rbody, loss = rl[0]
        tree = parse_rule(rbody)
        d = rule_depth(bb["rule"], BAG ** 3)
        if tree is None or depth != d:
            bad.append(f"{bk}: the rule's tree is malformed or not the printed depth")
            continue
        labels = [sx_label(cat, by[n], sfx, PR, by) for n in mem]
        if tree_html(tree, labels, SP) != rbody:
            bad.append(f"{bk}: the rule's wording is not the tree's")
        # evaluate the tree the page prints on every order, with positions rather than the artefact's feature code
        def holds(f, o):
            return o[0] == f[6] if f.startswith("first=") else o.find(f[0]) < o.find(f[2])
        pcs = bts = diff = unb = 0
        v = [[INFEAS if c == "." else int(c) for c in L["vecs"][n]] for n in mem]
        T = set_tables(by, L, mem)
        if pk:
            for o, p in enumerate(all_perms()):
                t = tree
                while "m" not in t:
                    t = t["y"] if holds(t["feature"], p) else t["n"]
                c = v[t["m"]][o]
                diff += pk[0][o] != "x" and str(t["m"]) != pk[0][o]
                if c > _lim(bk):
                    unb += 1
                else:
                    pcs += T[mem[t["m"]]][1][bk][0][c]
                    bts += T[mem[t["m"]]][1][bk][1][c]
            r = {"pc3": pcs, "built": bts, "differs": diff, "unbuildable": unb}
            if any(r[k] != bb["rule"][d][k] for k in r):
                bad.append(f"{bk}: the rule's recomputed figures are not the artefact's")
            if loss != rule_loss_html(SP, r, e3, BAG ** 3, BAG ** 2):
                bad.append(f"{bk}: the rule's loss sentence is not the recomputed one")
        if isl and len(figs_) == len(mem) and isl["m"].get(bk, {}).get("3") != mem:
            bad.append(f"{bk}: the lookup's members are not the best three")
    if isl:
        P = all_perms()
        if isl["fix"] != [[P[i], i] for i in FIX_IDX] or any(P.index(p) != i for p, i in isl["fix"]):
            bad.append("the lookup's order-index fixtures are not the permutation ranks")
        if isl.get("ks") != list(SX_KS) or isl.get("k0") != SX_K0 or "2" not in isl.get("ks", []):
            bad.append("the lookup's choices of how many boards to learn are not 1, 2, 3 opening on 2")
        mem = {bk: {k: sx_members(S, bk, k) for k in SX_KS} for bk in BK}
        if isl["m"] != mem:
            bad.append("the lookup's board sets for 1, 2 and 3 boards are not the artefact's")
        for bk in BK:
            for k in SX_KS:
                pk = ex_set(by, L["vecs"], mem[bk][k], bk, L.get("pt"))
                if not pk or isl["p"].get(bk, {}).get(k) != pk[0]:
                    bad.append(f"the lookup's pick string for the best {k} at budget {bk} is not the recomputed one")
            if isl["p"].get(bk, {}).get("3") != S["budgets"][bk]["picks"]:
                bad.append(f"the lookup's best-three picks at budget {bk} are not the artefact's")
        allm = sorted({n for v in mem.values() for w in v.values() for n in w})
        if isl["bd"] != {n: {"v": L["vecs"][n], "c": by[n]["pieces"]} for n in allm}:
            bad.append("the lookup's cost vectors or board cells are not the artefact's")
        lk = {n: sx_link(n, reps, rep_of) for n in allm}
        if isl["lk"] != lk:
            bad.append("the lookup's card links are not the page's cards")
        lb = {n: sx_label(cat, by[n], sfx, PR, by) for n in allm}
        for v in lk.values():
            if v:
                lb.setdefault(v[1], sx_label(cat, by[v[1]], sfx, PR, by))
        if isl["lb"] != lb:
            bad.append("the lookup's board names are not each board's opener-and-hand name")
        lib = bag1_library()
        if isl.get("b1") != {n: b1_tag({"b1": bag1_names(by[n], lib)}, PR) for n in allm} or isl.get("b1n") != PR["b1_prefix_none"]:
            bad.append("the lookup's bag-1 opener tags are not the ones recomputed from the bag-1 library")
        T = set_tables(by, L, sx_names(S))
        for bk in BK:
            if set(isl["f"].get(bk, {})) != {n for w in mem[bk].values() for n in w}:
                bad.append(f"the lookup's figures at budget {bk} do not name the boards of the three choices")
                continue
            for n in isl["f"][bk]:
                for s in range(INFEAS):
                    f = isl["f"][bk][n][s]
                    w = None if s > _lim(bk) else [pct(Fraction(T[n][1][bk][1][s], BAG)), pct(Fraction(T[n][1][bk][0][s], BAG ** 2))]
                    if f != w:
                        bad.append(f"the lookup's figure for {n} at {bk}/{s} is not the recomputed one")
        if isl["t"] != {k: SP[k] for k in SX_T_KEYS}:
            bad.append("the lookup's texts are not the prose's")
        tg = re.findall(r'<button data-k="(\d)" aria-pressed="(\w+)">', body)
        if tg != [(k, "true" if k == SX_K0 else "false") for k in SX_KS]:
            bad.append("the lookup's 1 / 2 / 3 toggle is not there, or does not open on 2")
    for w in ("至少", "逐個組合窮舉", "窮舉"):
        # 「窮舉收尾形」 is a shape NAME (the enumerated finishes), not a claim about how a set was found.
        if w in re.sub(r"<[^>]+>", "", body).replace(SP["best_note"], "").replace("窮舉收尾形", ""):
            bad.append(f"the section says {w!r}")
    if SP["best_note"] not in html.unescape(body):
        bad.append("the section lacks the sentence that says which sets are exhaustive and which are proven by bound")
    return bad


# ------------------------------------------------------------------ driver

def render_all(repo=REPO, inputs=None, prose=None):
    """Two pages: the no-180 ranking (OVERVIEW, the default) and the 180 one (PAGE_180), each from its own artefacts
    (the board and class indices differ between the two counts), each linking to the other."""
    PR = prose or load_prose()
    out = {}
    for spin in SPIN_PAGES:
        out.update(render_spin(spin, repo, inputs, PR))
    return out


def render_spin(spin, repo=REPO, inputs=None, prose=None):
    """One spin page of `render_all`, rendered and audited: {name: page}. `bin/build-docs` runs the two spins in
    separate forked workers, so the two halves of `render_all` overlap; the output is the same bytes."""
    PR = prose or load_prose()
    name, tag = SPIN_PAGES[spin]
    art, cat = (inputs if inputs and not tag else None) or load_inputs(repo, tag)
    pcxd, L, builds, orders = load_pcx(repo, tag), load_sets(repo, tag), load_builds(repo, tag), load_orders(repo, tag)
    page = render(art, cat, PR, pcxd, builds, L, orders, spin=spin)
    bad = audit(page, art, cat, PR, pcxd, builds, L, orders, spin=spin)
    _need(not bad, f"{name}: " + "; ".join(bad[:5]))
    return {name: page}


def site_card(inputs=None, prose=None):
    art, cat = inputs or load_inputs(REPO, SPIN_PAGES["no180"][1])
    PR = prose or load_prose()
    return {"href": OVERVIEW, "cases": len(ranked(art, cat)), "unit": "個板", "kicker": PR["index_card"]["kicker"],
            "title": PR["overview_title"], "blurb": PR["index_card"]["blurb"]}


_COPIES = []  # (original, copy) for each _dc since the last mutant was submitted


def _dc(x):
    """copy.deepcopy for the JSON-shaped graphs the selftest corrupts (dict / list / tuple / scalars, no shared sub-objects:
    checked on every input it is used for). A marshal round trip copies such a graph in C; a graph marshal refuses falls
    back to the walk below, which keeps no memo. The pair is recorded so the parent can share the copy's unedited
    parts with the original (see _share)."""
    try:
        c = marshal.loads(marshal.dumps(x))
    except ValueError:
        c = _dc_walk(x)
    _COPIES.append((x, c))
    return c


_SHARE_DEPTH = 3
_CLEAN = {}  # id(clean input) -> the input, registered in the parent before any worker forks


def _share(o, c, d=0):
    """The copy c with every subtree equal to the original's replaced by the original object, so the identity memos hit
    there and only the edited path is recomputed. Sound: a container on the edited path differs from the original, so it
    stays the copy's own (new) object, and its id misses every memo; an equal subtree is the same value, and nothing
    mutates an input once a worker audits it. Equality is Python's == (a C walk, a fraction of a second over the whole
    artefact), which takes 1 == 1.0 == True: below _SHARE_DEPTH a type change is seen (the types are compared on the way
    down), deeper it is not, and the copy is then audited as the original, so such a mutant would SURVIVE, loudly, and
    never be counted killed by mistake. (A digest of the marshal bytes was tried first: marshal writes a back-reference
    only for an object whose refcount is above one, so a copy and its original encoded equal values differently, and
    hashing cost more than the audit it saved.)"""
    t = type(c)
    if type(o) is not t:
        return c
    if d >= _SHARE_DEPTH or t not in (dict, list, tuple):
        return o if o == c else c
    if t is dict:
        for k in c:
            if k in o:
                c[k] = _share(o[k], c[k], d + 1)
        if d < _KEY_DEPTH and len(c) <= _KEY_LEN:
            # a memo then keys this dict by its values, as it keys the clean one (_composite), so a function of the whole
            # input still hits when the values it reads are the original's (the dict, and so its values, pinned by the memo)
            _COMPOSITE.add(id(c))
        return o if d and list(c) == list(o) and all(c[k] is o[k] for k in c) else c
    if t is list:
        for i in range(min(len(o), len(c))):
            c[i] = _share(o[i], c[i], d + 1)
        return o if d and len(c) == len(o) and all(x is y for x, y in zip(c, o)) else c
    s = tuple(_share(o[i], v, d + 1) if i < len(o) else v for i, v in enumerate(c))
    return o if len(s) == len(o) and all(x is y for x, y in zip(s, o)) else s


_KEY_DEPTH = 2
_KEY_LEN = 32  # a larger dict (a catalogue keyed by shape) keeps the identity key: its value tuple would cost more than it saves


def _composite(x, d=0):
    """Register the clean input's dicts above _KEY_DEPTH (the input itself and its dict values: a handful) so the memos key
    them by their values, the same key a shared copy gets."""
    if type(x) is dict and d < _KEY_DEPTH and len(x) <= _KEY_LEN:
        _COMPOSITE.add(id(x))
        for v in x.values():
            _composite(v, d + 1)


def _share_copies(pairs):
    """Before the worker forks: share each copy's unedited parts with its clean input, in place (the copy itself stays its own object,
    because the mutant's closure holds it)."""
    for o, c in pairs:
        if _CLEAN.get(id(o)) is o and type(c) in (dict, list):
            _share(o, c)


def _dc_walk(x):
    t = type(x)
    if t is dict:
        return {k: _dc_walk(v) for k, v in x.items()}
    if t is list:
        return [_dc_walk(v) for v in x]
    if t is tuple:
        return tuple(_dc_walk(v) for v in x)
    if x is None or t in (str, int, float, bool):
        return x
    return copy.deepcopy(x)


def _mem_jobs(per_gb=3):
    try:
        with open("/proc/meminfo") as f:
            kb = next(int(l.split()[1]) for l in f if l.startswith("MemAvailable:"))
    except (OSError, StopIteration, ValueError):
        return os.cpu_count() or 1
    return max(1, kb // (per_gb * 1024 * 1024))


class _ForkPool:
    """Run zero-argument callables returning a short str in forked children, at most cpu_count at a time.

    The result is small (one line of JSON), so a child writes it to its pipe and exits before the parent
    reads it; the pipe buffer holds it. A slot is [(ok, text)] once its child has been reaped."""

    def __init__(self, jobs=None):
        # each child dirties its copy of the parent's pages (refcounts), so workers are capped by memory as well as
        # by cpu: TST_SELFTEST_JOBS overrides; otherwise one worker per 3 GB available, at least one
        env = os.environ.get("TST_SELFTEST_JOBS")
        self.jobs = jobs or (int(env) if env else min(os.cpu_count() or 1, _mem_jobs()))
        self.running = {}

    def submit(self, fn):
        while len(self.running) >= self.jobs:
            self._reap()
        sys.stdout.flush()
        sys.stderr.flush()
        r, w = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(r)
            code = 0
            try:
                text = fn()
            except BaseException:
                import traceback
                text, code = traceback.format_exc()[-4000:], 1
            os.write(w, text.encode())
            os._exit(code)
        os.close(w)
        slot = [None]
        self.running[pid] = (r, slot)
        return slot

    def _reap(self):
        pid, status = os.wait()
        r, slot = self.running.pop(pid)
        chunks = []
        while True:
            b = os.read(r, 65536)
            if not b:
                break
            chunks.append(b)
        os.close(r)
        slot[0] = (os.waitstatus_to_exitcode(status) == 0, b"".join(chunks).decode())

    def drain(self):
        while self.running:
            self._reap()


def selftest(repo=REPO):
    _t0 = time.monotonic()

    def phase(name):  # wall seconds since the selftest started, so a shard's serial part can be told from its pool
        print(f"  phase {name}: {time.monotonic() - _t0:.1f} s wall", flush=True)
    art, cat = load_inputs(repo)
    phase("inputs loaded")
    # the indexed bag-1 lookup must answer exactly what the reference scan answers, on every kept board and a stride of the rest
    lib = bag1_library(repo)
    for b in art["boards"] + art["xboards"][::7]:
        _need(bag1_names(b, lib) == bag1_names_ref(b, lib), f"bag1_names disagrees with bag1_names_ref on {b.get('name')}")
    PR = load_prose()
    pcxd = load_pcx(repo)
    Lsets = load_sets(repo)
    page = render(art, cat, PR, pcxd, L=Lsets)
    phase("clean page rendered")
    killed = survived = 0

    def rnd(a):
        # a corrupted artefact may be refused by the section's own tables; the audit is then asked about the clean page
        try:
            return render(a, cat, PR, pcxd, L=Lsets)
        except ValueError:
            return page

    builds = load_builds(repo)
    phase("builds loaded")
    # the order180 fallback's own rules, asked of builds_bad directly (each must be refused)
    k = next((k for k, v in builds.items() if v.get("order180")), None)
    if k is None:
        print("  skipped: the order180 checks (no order180 build in the artefact)")
    else:
        for lab, edit, n180 in (("order180 with a T that misses the slot", {"tst": False, "tst180": True}, False),
                                ("order180: null", {"order180": None}, False), ("order180: 1", {"order180": 1}, False),
                                ("order180 on the no-180 ranking", {}, True)):
            _need(builds_bad({k: dict(builds[k], **edit)}, no180=n180), f"selftest: builds_bad accepted {lab}")
        _need(builds_bad({"x": {"order": [], "tst": False, "tst180": True}}, no180=True),
              "selftest: builds_bad accepted a tst180 fallback on the no-180 ranking")
        print("  killed: 5 order180 / no-180 fallback checks (builds_bad)")

    # each audit runs in a forked worker (copy-on-write, nothing pickled); the verdicts are read back and
    # reported in submission order at the end, so the counts and the printed lines are the serial run's
    for x in (art, cat, pcxd, builds, Lsets):
        _composite(x)
    audit(page, art, cat, PR, pcxd, builds, Lsets)  # warm the identity memos in the parent: the forked workers inherit them
    phase("clean audit (memo warm)")
    # the loaded inputs and memos are gigabytes of plain objects: move them out of the collector's reach, so neither the
    # workers' collections (which would traverse, and dirty, the inherited pages) nor the parent's walk them again
    for x in (art, cat, pcxd, builds, Lsets):
        _CLEAN[id(x)] = x
    gc.collect()
    gc.freeze()
    pool = _ForkPool()
    pending = []
    # TST_SELFTEST_SHARD=i/n runs every n-th mutant from the i-th (CI splits the suite over a matrix); the parent's
    # checks run on every shard, and a skipped mutant's copies are dropped unshared
    shard_i, shard_n = (int(v) for v in os.environ.get("TST_SELFTEST_SHARD", "1/1").split("/"))
    _need(1 <= shard_i <= shard_n, f"TST_SELFTEST_SHARD {shard_i}/{shard_n}")
    seen = [0]
    # parent wall seconds spent building each mutant (the code between two expect calls), split by whether this shard ran it
    last = [time.monotonic()]
    built = {"ran": 0.0, "skipped": 0.0}

    def other(label):
        """True (and the mutant's shard slot taken) when the next mutant is another shard's: the caller then skips building
        it, which for an artefact copy is seconds of the serial parent. Never changes which mutant takes which slot."""
        if seen[0] % shard_n == shard_i - 1:
            return False
        expect(label, None, True)
        return True

    def expect(label, mutated, want, a=None, c=None, bd=None, px=None, L=None, sp=None):
        k = seen[0]
        seen[0] += 1
        now = time.monotonic()
        dt, last[0] = now - last[0], now
        if k % shard_n != shard_i - 1:
            built["skipped"] += dt
            print(f"  parent {dt:.2f} s: {label} (other shard)")
            _COPIES.clear()
            return
        built["ran"] += dt
        print(f"  parent {dt:.2f} s: {label}")
        args = (mutated, a or art, c or cat, PR, px or pcxd, bd or builds, L or Lsets) + ((None, sp) if sp else ())
        # the copies made since the last mutant are this mutant's; their unedited parts are shared with the clean
        # inputs before the worker forks. The parent drops them here: each is gigabytes, and the closure keeps what it needs
        # sharing runs here, not in the worker: comparing a copy with the clean inputs touches their refcounts, and in
        # a forked worker that copies every page it reads (each worker then held the whole artefact and the run hit OOM)
        _share_copies(_COPIES)
        _COPIES.clear()

        def run(args=args):
            if callable(args[0]):  # a mutant page built in the worker, not in the serial parent
                args = (args[0](),) + args[1:]
            global _FIRST_FAIL
            _FIRST_FAIL = True  # a forked worker: the parent and the clean audit keep the full run
            t0 = time.process_time()
            bad = audit(*args)
            return json.dumps([bool(bad), str(bad[:2])[:2000], round(time.process_time() - t0, 2)])
        pending.append((label, want, pool.submit(run)))

    def pooled(label, fn):
        """A mutant that is not a page: fn runs in a forked worker and returns the audit's findings (a list), or None when
        the edit had nothing to plant. It takes a shard slot like expect, so the orders mutants split over the matrix
        instead of running serially in every shard's parent."""
        k = seen[0]
        seen[0] += 1
        now = time.monotonic()
        dt, last[0] = now - last[0], now
        if k % shard_n != shard_i - 1:
            built["skipped"] += dt
            print(f"  parent {dt:.2f} s: {label} (other shard)")
            return
        built["ran"] += dt
        print(f"  parent {dt:.2f} s: {label}")

        def run():
            t0 = time.process_time()
            bad = fn()
            if bad is None:
                return json.dumps([None, "NOT PLANTED", 0.0])
            return json.dumps([bool(bad), str(bad[:2])[:2000], round(time.process_time() - t0, 2)])
        pending.append((label, True, pool.submit(run)))

    def report_expects():
        nonlocal killed, survived
        phase("every mutant submitted")
        pool.drain()
        phase("pool drained")
        if shard_n > 1:
            print(f"  shard {shard_i}/{shard_n}: {len(pending)} of {seen[0]} mutants")
        cpu = [0.0]
        for label, want, slot in pending:
            ok, data = slot[0]
            if not ok:
                raise RuntimeError(f"selftest worker failed on {label!r}:\n{data}")
            bad, shown, secs = json.loads(data)
            cpu[0] += secs
            if bad == want:
                killed += want
                print(f'  {"killed" if want else "passed"}: {label} [{secs} s cpu]')
            else:
                survived += 1
                print(f'  {"SURVIVED" if want else "FAILED control"}: {label} {shown}', file=sys.stderr)
        print(f"  mutant audits: {cpu[0]:.1f} s cpu over {len(pending)}")
        print(f"  parent mutant building: {built['ran']:.1f} s wall for this shard's, {built['skipped']:.1f} s for other shards'")

    def sub(pattern, fn, flags=0, text=None):
        text = page if text is None else text
        m = re.search(pattern, text, flags)
        _need(m, f"selftest: nothing to plant at {pattern!r}")
        return text[:m.start(1)] + fn(m.group(1)) + text[m.end(1):]

    bump = lambda d: str((int(d) + 1) % 10)
    expect("the rendered page (control)", page, False)
    expect("the quarantine sentence deleted", page.replace(PR["quarantine"], "", 1), True)
    # TST->TSD->PC
    expect("a card's TST->TSD->PC figure edited", sub(r'data-f="tsd">(?:<[^>]*>)*(\d)', bump), True)
    expect("a card's expected-attack figure edited", sub(r'data-ea="inf"[^>]*>(\d+)', lambda d: str(int(d) + 1)), True)
    expect("a card's decision-list step count edited", sub(r'data-mem="1">[^\d<]*(\d+)', lambda d: str(int(d) + 1)), True)
    expect("a card's easiest-first PC rate edited", sub(r'data-easy="1">[^<]*?→ (\d)', bump), True)
    expect("a reference row figure edited", sub(r'data-ref="0:2"><td>[^<]*</td><td class="num">(\d)', bump), True)
    # the first-three-bag attack ranking
    expect("a card's expected attack edited", sub(r'data-f="aex">(\d)', bump), True)
    expect("a card's attack figure after the point edited", sub(r'data-f="afr">\d+\.(\d)', bump), True)
    swp = re.search(r'(data-f="ash">)([^<]*)(</b></span><span class="atk">[^<]*<b class="num" data-f="afl">)([^<]*)(</b>)', page)
    _need(swp and swp.group(2) != swp.group(4), "selftest: nothing to swap between the PC share and the fail average")
    expect("a card's PC share swapped with its fail average",
           page[:swp.start()] + swp.group(1) + swp.group(4) + swp.group(3) + swp.group(2) + swp.group(5) + page[swp.end():], True)
    expect("a rank under the attack toggle edited", re.sub(r'"ar":\{"0":"#(\d+)"', lambda m: '"ar":{"0":"#' + str(int(m.group(1)) + 1) + '"', page, count=1), True)
    expect("an order under the attack toggle edited", re.sub(r'"ao":\{"0":(\d+)', lambda m: '"ao":{"0":' + str(int(m.group(1)) + 1), page, count=1), True)
    expect("an attack caveat sentence deleted", page.replace(f"<li>{PR['atk']['caveat'][0]}</li>", "", 1), True)
    expect("the beam width in the caveat edited", sub(r'data-atk="beam">(\d+)', lambda d: str(int(d) + 1)), True)
    expect("the sort bar's default moved to the attack ranking",
           page.replace('aria-pressed="true" data-s="pc"', 'aria-pressed="false" data-s="pc"', 1), True)
    # the rank formula: expected attack over ALL deals (built x given built), not given built alone. Two mutants of the formula
    # (the conditional figure; the unconditional one with the unbuilt not counted 0 is the same thing) must each give another order
    # than the audit's independent recomputation on this artefact, and the page's own ranking must equal that recomputation.
    atk_ = Lsets["atk"]["rows"]
    R = ranked(art, cat)
    rank_diff = 0
    for k in BK:
        rk, od = atk_rank(R, atk_, k)
        _need((rk, od) == ex_atk_rank(R, atk_, k), "selftest: atk_rank and the audit's ex_atk_rank disagree")
        cond = [atk_figs(r, k, atk_[r["name"]])[0] for r, _p in R]
        cond = [x if x is not None else Fraction(-1) for x in cond]
        crk = ["#" + str(1 + sum(1 for y in cond if y > cond[i])) if cond[i] != -1 else "–" for i in range(len(R))]
        rank_diff += crk != rk
    _need(rank_diff > 0, "selftest: the conditional rank equals the all-deals rank at every budget, so the formula mutant has no teeth")
    mflip = {**Lsets["atk"], "meta": {**Lsets["atk"]["meta"], "no180": True}}
    pg180 = page.replace("</h1>", "</h1>" + spin_line(PR, "180"), 1)
    pgno = page.replace("</h1>", "</h1>" + spin_line(PR, "no180"), 1)
    expect("the 180 page with its own attack artefact (control)", pg180, False, sp="180")
    expect("the no-180 page loading the 180 attack artefact", pgno, True, sp="no180")
    expect("the 180 page loading the no-180 attack artefact", pg180, True, L={**Lsets, "atk": mflip}, sp="180")
    for tg, ar in (("-no180", art),):  # an artefact built from another tst-openers-tp.json is refused by the loader
        try:
            load_atk(repo, tg, ar, cat)
            _need(False, "selftest: load_atk accepted the other spin mode's artefact")
        except ValueError:
            killed += 1
            print("  killed: the loader refuses the no-180 attack artefact against the 180 inputs")
    n0 = R[0][0]["name"]  # a card's board: the audit reads pt3 for the cards
    if not other("a pt3 above p5 in the tsd lines"):
        ptb = {**Lsets["pt"], n0: [q + 10 ** 6 for q in Lsets["pt"][n0]]}
        expect("a pt3 above p5 in the tsd lines", page, True, L={**Lsets, "pt": ptb})
    expect("the objectives swapped (any-PC sets as the main ones)", page, True, L={**Lsets, "S": Lsets["Sref"]})
    expect("the folded reference block dropped", re.sub(r'<details class="sx-ref".*?</details>', "", page, count=1, flags=re.S), True)
    for sp in SPIN_PAGES:  # the switch: each page's own line passes, a deleted or swapped one is refused
        ok = page.replace("</h1>", "</h1>" + spin_line(PR, sp), 1)
        _need(not spin_bad(ok, PR, sp), f"the {sp} switch line is refused on a page that carries it")
        for lab, mut in (("deleted", page), ("swapped", page.replace("</h1>", "</h1>" + spin_line(PR, "180" if sp == "no180" else "no180"), 1))):
            if spin_bad(mut, PR, sp):
                killed += 1
                print(f"killed  : the {sp} switch {lab}")
            else:
                survived += 1
                print(f"SURVIVED: the {sp} switch {lab}")
    expect("the reference note deleted", page.replace(PR["held_note"], "", 1), True)
    expect("the link to the reference page deleted", page.replace(f'<a href="{HELD_PAGE}">', "<a>", 1), True)
    expect("a claim badge planted", page.replace("</h1>", '<span data-claim="C001">✓</span></h1>', 1), True)
    expect("a simplified glyph", page.replace("</h1>", "<p>实</p></h1>", 1), True)
    expect("an external request planted", page.replace("<style>", '<link rel="stylesheet" href="https://x.example/a.css"><style>', 1), True)
    expect("the script reads a prose key the island does not carry", page.replace("D.cl.pl_r180", "D.cl.pl_r180x", 1), True)
    # 學邊幾個
    sxp = page[page.index('<section class="sx"'):page.index("</section>", page.index('<section class="sx"'))]
    expect("a ladder joint figure edited", sub(r'data-r="2:2"><td>[^<]*</td><td data-c="j">(\d)', bump), True)
    expect("a ladder built figure edited", sub(r'data-r="2:3"><td>[^<]*</td><td data-c="j">[^<]*</td><td data-c="b">(\d)', bump), True)
    expect("a ladder board name changed", sub(r'<td colspan="4" data-names="(t\d+)', lambda s: s + "9"), True)
    expect("a board's share of orders edited", sub(r'data-share="(\d)', bump), True)
    expect("a hand's share of orders edited", sub(r'data-hand="\w+">[^<]*：(\d)', bump), True)
    expect("a mirror hand named by its own catalogue name", sub(r'data-hand="\w+">([^<]*?) 鏡像', lambda t: t + "X"), True)
    if 'data-k="lx"' in page:  # the lead sentence exists only when the best single pair is not among the best two
        expect("the lead sentence's figure edited", sub(r'data-k="lx">(\d)', bump), True)
    expect("the fixed-set figure edited", sub(r'data-k="f[jb]">(\d)', bump), True)
    expect("a rule leaf swapped", sub(r'data-leaf="(\d)"', lambda d: str((int(d) + 1) % 3)), True)
    for kk in SX_KS:
        expect(f"a lookup pick of the best {kk} edited", sub(r'"p":\{"0":\{[^}]*?"' + kk + r'":"(.)', lambda c: "1" if c != "1" else "2"), True)
    expect("a lookup set of boards edited", sub(r'"m":\{"0":\{"1":\["(t\d+)', lambda n: n + "9"), True)
    expect("a lookup board name edited", sub(r'"lb":\{"t\d+":"([^"]{2})', lambda c: "XX"), True)
    expect("a lookup board cell edited", sub(r'"c":\[\["[A-Z]",\[(\d+)', lambda d: str(int(d) + 1)), True)
    expect("a lookup card link edited", sub(r'"lk":\{[^}]*?"[th]\d+":\["(.)', lambda c: "m" if c != "m" else "c"), True)
    expect("the lookup's 1/2/3 toggle dropped", re.sub(r'<button data-k="1" aria-pressed="false">.*?</button>', "", page, count=1), True)
    expect("the lookup opening on 3", page.replace('data-k="2" aria-pressed="true"', 'data-k="2" aria-pressed="false"', 1), True)
    expect("a ladder board shown by its bare id", sub(r'<td colspan="4" data-names="[^"]*">(.*?) <span class="sx-id">', lambda t: "t105"), True)
    expect("a figure heading shown by its bare id", sub(r'<div class="sx-tt"><b>(.*?)</b>', lambda t: "t105"), True)
    expect("a ladder gain not the printed difference", sub(r'data-c="g">\+(\d)', bump), True)
    expect("the bound-proof sentence replaced by an exhaustive claim", page.replace(PR["sets"]["best_note"], "三者都係逐個組合窮舉。", 1), True)
    expect("a per-set figure called at-least", sxp and page.replace(PR["sets"]["built_note"], "砌到係至少數。", 1), True)
    expect("a lookup fixture index edited", sub(r'"fix":\[\["[A-Z]+",(\d+)', lambda d: str(int(d) + 1)), True)
    expect("a lookup cost vector edited", sub(r'"bd":\{"t\d+":\{"v":"(.)', lambda c: "9" if c != "9" else "8"), True)
    expect("a card's joint figure edited", sub(r'data-f="joint">(\d)', bump), True)
    expect("a card's two-bag figure edited", sub(r'data-f="two">(\d)', bump), True)
    expect("a card's bag-3 PC figure edited", sub(r'data-f="pc3">(\d)', bump), True)
    expect("a counts line edited", sub(r'data-cnt="1">[^<]*?(\d)', bump), True)
    # a title the route rule reads: under four names after the bag-1 prefix, one of them a route opener
    def _route_drop(t):
        for m_ in re.finditer(r'<div class="src">(.*?)</div>', t):
            src_ = html.unescape(m_.group(1))
            pre_ = re.match(r"^(【[^】]*】)?", src_).group(0)
            body_ = src_[len(pre_):]
            names_ = body_.split(", ")
            hit = next((v for v in ROUTE.values() if v in names_), None) if len(names_) < 4 else None
            if hit and len(names_) > 1:
                return t[:m_.start(1)] + _esc(pre_ + ", ".join(n_ for n_ in names_ if n_ != hit)) + t[m_.end(1):]
        return None
    _rd = _route_drop(page)
    if _rd is None:
        # Measured, not skipped silently: since the enumerated finishes were catalogued (2026-11-29) no card
        # with a title of under four names holds a route opener, so the title rule has nothing to read.
        print("selftest: route-name title rule NOT APPLICABLE on this artefact (no short card title names a route opener)")
    else:
        expect("a route name dropped from a card's title", _rd, True)
    expect("a bag-1 opener name dropped from a title", sub(r'<div class="src">(' + re.escape(PR["b1_prefix"]).replace(re.escape("{n}"), "[^】]+") + ')', lambda t: ""), True)
    expect("a bag-1 tag dropped from a set's board", re.sub(r'<div class="[^"]*b1t" data-b1t="\w+">[^<]*</div>', "", page, count=1), True)
    expect("a set's board given another bag-1 tag", re.sub(r'(<div class="[^"]*b1t" data-b1t="\w+">)[^<]*(</div>)', r"\1【第一巡：山岳積み】\2", page, count=1), True)
    _none = re.escape(_esc(PR["b1_prefix_none"]))
    expect("a nameless set board given a bag-1 name", re.sub(r'<div class="muted sm b1t" (data-b1t="\w+")>' + _none + '</div>', lambda m: f'<div class="sm b1t" {m[1]}>' + _esc(PR["b1_prefix"].format(n="迷走砲")) + '</div>', page, count=1), True)
    expect("a named set board made nameless", re.sub(r'<div class="sm b1t" (data-b1t="\w+")>[^<]*</div>', lambda m: f'<div class="muted sm b1t" {m[1]}>' + _esc(PR["b1_prefix_none"]) + '</div>', page, count=1), True)
    expect("a nameless bag-1 tag not muted", re.sub(r'<div class="muted sm b1t"', '<div class="sm b1t"', page, count=1), True)
    expect("a lookup bag-1 tag edited", sub(r'"b1":\{"\w+":"([^"]+)"', lambda c: "第一巡：山岳積み"), True)
    expect("a bag-1 name line emptied", re.sub(r'data-b1="[^"]+"', 'data-b1=""', page, count=1), True)
    expect("a bag-1 name planted on an unnamed board", re.sub(r'data-b1="" data-b1s=""', 'data-b1="迷走砲" data-b1s=""', page, count=1), True)
    expect("a bag-1 hand-rule coverage edited", sub(r'data-b1r="\w+,\w?,\w?,(\d+),', lambda d: str(int(d) + 1)), True)
    expect("a bag-1 hand rule's pieces swapped", sub(r'data-b1r="rule,(\w,\w)', lambda xy: xy[::-1]), True)
    expect("a bag-1 hand-rule line dropped", re.sub(r'<div class="sm b1r">.*?</div>\n', "", page, count=1, flags=re.S), True)
    expect("a hidden bag-1 hand-rule budget shown", re.sub(r'(data-b1r="[^"]*") hidden>', r'\1>', page, count=1), True)
    expect("a bag-1 hand-rule sentence edited", page.replace(PR["card"]["b1r_lead"], PR["card"]["b1r_lead"] + "x", 1), True)
    if not other("a wrong bag-1 name in the artefact"):
        worse = _dc(art)
        for b in worse["boards"]:
            if b["b1"][0] and b["name"] == R[0][0]["name"]:
                b["b1"] = (["山岳積み"], [])
                break
        expect("a wrong bag-1 name in the artefact", lambda worse=worse: rnd(worse), True)
    expect("a hold tag dropped from a title", sub(r'<div class="src">(.*?)</div>', lambda s: re.sub("（hold .）", "", s)), True)
    flip = lambda k: "held" if k == "placed" else "placed"
    expect("a card's data-kind flipped", sub(r'data-kind="(\w+)"', flip), True)
    expect("a card's kind chip flipped", sub(r'class="kc kc-(\w+)"', flip), True)
    expect("a kind-bar count edited", sub(r'data-k="held">[^<]*?(\d)', bump), True)
    expect("a kind-bar count edited (T placed)", sub(r'data-k="placed">[^<]*?(\d)', bump), True)
    expect("a held pruning number edited", sub(r'data-pr="kept_held">(\d)', bump), True)
    expect("a held boards total edited", sub(r'data-pr="boards_held">(\d)', bump), True)
    expect("a placed pruning number edited", sub(r'data-pr="kept_placed">(\d)', bump), True)
    if not other("a held board given held S"):
        worse = _dc(art)
        hb = next(b for b in worse["boards"] if b["kind"] == "held")
        hb["held"] = "S"
        expect("a held board given held S", page, True, a=worse)
    if not other("a placed board given held T"):
        worse = _dc(art)
        pb = next(b for b in worse["boards"] if b["kind"] == "placed")
        pb["held"] = "T"
        expect("a placed board given held T", page, True, a=worse)
    if not other("the held pruning count edited in the artefact"):
        worse = _dc(art)
        worse["prune"]["kinds"]["held"][1] += 1
        worse["prune"]["kept"] += 1
        expect("the held pruning count edited in the artefact", page, True, a=worse)
    expect("an island card's kind flipped", sub(r'"kind":"(\w+)"', flip), True)
    expect("the kind bar deleted", re.sub(r'<div class="bar" data-bar="kind">.*?</div>', "", page, count=1, flags=re.S), True)
    expect("an island counts line edited", sub(r'"cnt":\{"0":"[^"]*?(\d)', bump), True)
    expect("a soft-drop line figure edited", sub(r'data-f="sd1">(\d)', bump), True)
    expect("a soft-drop line figure edited (budget 0)", sub(r'data-f="sd0">(\d)', bump), True)
    expect("a family variant's figure edited", sub(r'data-fg="1">(\d)', bump), True)
    expect("a family row dropped", sub(r'<details class="fam"[^>]*>.*?(<tr data-fv="\w+">.*?</tr>)', lambda t: "", re.S), True)
    expect("a family's joint edited", sub(r'data-ff="inf">(\d)', bump), True)
    expect("a family's picked-order count edited", sub(r'data-fl="' + BK_SHOWN + r'">(\d)', bump), True)
    expect("a family's line edited", sub(r'data-fline="1"><span data-fl="0" hidden>[^<]*?(\d)', bump), True)
    expect("a with-mirror pair line edited", sub(r'data-pair="1"><span data-fl="0" hidden>[^<]*?(\d)', bump), True)
    expect("a with-mirror pair line deleted", re.sub(r'<div data-pair="1">.*?</div>', "", page, count=1, flags=re.S), True)
    expect("a family's with-mirror line edited", sub(r'data-fboth="1"><span data-fl="0" hidden>[^<]*?(\d)', bump), True)
    if not other("an edited pair joint in the artefact"):
        w = _dc(art)
        w["families"]["pairs"][0]["num"]["inf"][1] += 10 ** 12
        expect("an edited pair joint in the artefact", page, True, a=w)
    expect("a family table deleted", re.sub(r'<details class="fam".*?</details>', "", page, count=1, flags=re.S), True)
    expect("a family pointed at another layout", sub(r'data-fam="(\d+)"', lambda h: "999"), True)
    shown = int(re.search(r'data-fam="(\d+)"', page).group(1))
    if not other("an edited family joint in the artefact"):
        w = _dc(art)
        w["families"]["list"][0]["num"]["inf"][1] += 10 ** 12
        expect("an edited family joint in the artefact", page, True, a=w)
    if not other("an edited family built count in the artefact"):
        w = _dc(art)
        w["families"]["list"][shown]["num"]["inf"][0] += N2 // 100
        expect("an edited family built count in the artefact", page, True, a=w)
    if not other("an edited family pick count in the artefact"):
        w = _dc(art)
        w["families"]["list"][shown]["pick"]["inf"][0] += 1
        expect("an edited family pick count in the artefact", page, True, a=w)
    if not other("a family variant dropped from the artefact"):
        w = _dc(art)
        w["families"]["list"][0]["variants"].pop()
        w["families"]["list"][0]["pick"]["inf"].pop()
        expect("a family variant dropped from the artefact", page, True, a=w)
    if not other("a family variant that is not a hold swap of the layout"):
        w = _dc(art)
        L0 = w["families"]["list"][0]
        L0["variants"][0] = next(b["name"] for b in art["boards"] if b["name"] not in L0["variants"])
        expect("a family variant that is not a hold swap of the layout", page, True, a=w)
    if not other("families.complete flipped"):
        w = _dc(art)
        w["families"]["complete"] = False
        expect("families.complete flipped", page, True, a=w)
    expect("a 4th-bag word on the page", page.replace("</body>", "<p>4 巡</p></body>", 1), True)
    m = _CARD.search(page)
    expect("a card dropped", page.replace(m.group(0), "", 1), True)
    expect("a card's rank edited", page.replace(f'data-rk="{m.group(2)}"', 'data-rk="#999"', 1), True)
    expect("the pruning count edited", sub(r'data-pr="kept">(\d)', bump), True)
    expect("the boards total edited", sub(r'data-pr="boards_total">(\d)', bump), True)
    expect("the mirror sentence swapped", page.replace(PR["mirror_assumed" if art["mirror"]["assumed"] else "mirror_counted"],
                                                       PR["mirror_counted" if art["mirror"]["assumed"] else "mirror_assumed"], 1), True)
    expect("a mirror line falsified", re.sub(r'data-same="1"', 'data-same="0"', page, count=1), True)
    expect("a ranking table figure edited", re.sub(r'(<tr data-p3="[^"]+">.*?data-g="inf">)(\d)', lambda mm: mm.group(1) + bump(mm.group(2)), page, count=1, flags=re.S), True)
    expect("an unranked table figure edited", re.sub(r'(<tr data-inc="[^"]+">.*?data-g="inf">)(\d)', lambda mm: mm.group(1) + bump(mm.group(2)), page, count=1, flags=re.S), True)
    rows = _TROW.findall(page)
    expect("two ranking table rows swapped",
           page.replace(f'data-p3="{rows[0][0]}"', 'data-p3="X"', 1).replace(f'data-p3="{rows[1][0]}"', f'data-p3="{rows[0][0]}"', 1)
           .replace('data-p3="X"', f'data-p3="{rows[1][0]}"', 1), True)
    expect("an island figure edited", sub(r'"f":\{"0":\["(\d)', bump), True)
    expect("an island detail row share edited", sub(r'"t":\[\["[A-Za-z.]+","[^"]*","[^"]*","[^"]*","(\d)', bump), True)
    m = OP._ISLAND.search(page)
    if not other("two budget orders swapped"):
        isl = json.loads(m.group(1).replace("<\\/", "</"))
        k0 = next(k for k, v in isl["cards"].items() if v["o"]["both"]["1"] != v["o"]["both"]["0"])
        isl["cards"][k0]["o"]["both"]["1"], isl["cards"][k0]["o"]["both"]["0"] = isl["cards"][k0]["o"]["both"]["0"], isl["cards"][k0]["o"]["both"]["1"]
        expect("two budget orders swapped", page[:m.start(1)] + json.dumps(isl, separators=(",", ":"), ensure_ascii=False)
               .replace("</", "<\\/") + page[m.end(1):], True)
    if not other("a rank printed below the threshold"):
        isl = json.loads(m.group(1).replace("<\\/", "</"))
        kr = next(k for k, v in isl["cards"].items() if v["rk"]["one"]["0"] == "–")
        isl["cards"][kr]["rk"]["one"]["0"] = "#1"
        expect("a rank printed below the threshold", page[:m.start(1)] + json.dumps(isl, separators=(",", ":"), ensure_ascii=False)
               .replace("</", "<\\/") + page[m.end(1):], True)
    # the two-hand ranking: a both-mode order that is the single hand's, a both rank below the floor, the folded table
    if not other("a card's two-hand order taken from the single hand's joint"):
        isl = json.loads(m.group(1).replace("<\\/", "</"))
        kb = next(k for k, v in isl["cards"].items() if any(v["o"]["both"][b] != v["o"]["one"][b] for b in BK))
        bb = next(b for b in BK if isl["cards"][kb]["o"]["both"][b] != isl["cards"][kb]["o"]["one"][b])
        isl["cards"][kb]["o"]["both"][bb] = isl["cards"][kb]["o"]["one"][bb]
        expect("a card's two-hand order taken from the single hand's joint", page[:m.start(1)] + json.dumps(isl, separators=(",", ":"), ensure_ascii=False)
               .replace("</", "<\\/") + page[m.end(1):], True)
    if not other("a two-hand rank printed below the rank floor"):
        isl = json.loads(m.group(1).replace("<\\/", "</"))
        kf = next(k for k, v in isl["cards"].items() if v["rk"]["both"]["0"] == "–")
        isl["cards"][kf]["rk"]["both"]["0"] = "#1"
        expect("a two-hand rank printed below the rank floor", page[:m.start(1)] + json.dumps(isl, separators=(",", ":"), ensure_ascii=False)
               .replace("</", "<\\/") + page[m.end(1):], True)
    mrows = _MROW.findall(page)
    expect("a two-hand rank printed below the floor in the folded table",
           re.sub(r'(<tr data-mid="[^"]+">.*?data-g="main">)–', r'\g<1>#1', page, count=1, flags=re.S), True)
    expect("two folded-table rows swapped",
           page.replace(f'data-mid="{mrows[0][0]}"', 'data-mid="X"', 1).replace(f'data-mid="{mrows[1][0]}"', f'data-mid="{mrows[0][0]}"', 1)
           .replace('data-mid="X"', f'data-mid="{mrows[1][0]}"', 1), True)
    expect("a folded-table row missing", re.sub(r'<tr data-mid="[^"]+">.*?</tr>', "", page, count=1, flags=re.S), True)
    expect("a folded-table figure edited", re.sub(r'(<tr data-mid="[^"]+">.*?data-g="inf">)(\d)', lambda mm: mm.group(1) + bump(mm.group(2)), page, count=1, flags=re.S), True)
    m2 = OP._PCX.search(page)
    expect("a worked-PC section dropped", page.replace(m2.group(0), "", 1), True)
    expect("a worked-PC deal letter swapped", sub(r'<figure data-deal="([A-Z]{2})', lambda d: d[::-1] if d[0] != d[1] else "IO"), True)
    expect("a worked-PC cell moved", sub(r'<li data-p="[A-Z]" data-c="(\d+)', lambda c: str((int(c) + 1) % 60)), True)
    expect("a worked-PC hold flag flipped", sub(r'<li data-p="[A-Z]" data-c="[\d,]+" data-h="([01])"', lambda h: "1" if h == "0" else "0"), True)

    r0 = R[0][0]["name"]
    k0 = f'{r0}#{live(R[0][0])[0]}'
    n1 = len(R[0][0]["pieces"])
    if not other("a class's p5 edited in the artefact"):
        worse = _dc(art)
        b = next(b for b in worse["boards"] if len(b["classes"]) > 1 and b["name"] == r0)
        b["classes"][0][2] -= 1
        expect("a class's p5 edited in the artefact", lambda: render(art, cat, PR, pcxd), True, a=worse)
    if not other("a cumulative count edited after rendering"):
        worse = _dc(art)
        b = next(b for b in worse["boards"] if b["name"] == r0)
        b["cum"]["inf"][-1] += 7
        expect("a cumulative count edited after rendering", page, True, a=worse)
    if not other("a budget count above the unlimited one"):
        worse = _dc(art)
        b = next(b for b in worse["boards"] if b["name"] == r0)
        b["cum"]["0"][-1] = b["cum"]["inf"][-1] + 1
        expect("a budget count above the unlimited one", lambda: rnd(worse), True, a=worse)
    if not other("classes reordered"):
        worse = _dc(art)
        b = next(b for b in worse["boards"] if b["name"] == r0)
        b["classes"].reverse()
        expect("classes reordered", page, True, a=worse)
    if not other("the pruning count edited in the artefact"):
        worse = _dc(art)
        worse["prune"]["kept"] += 1
        expect("the pruning count edited in the artefact", page, True, a=worse)
    # the builds and worked PCs: rendered from corrupted inputs, so only audit_builds can see it
    if not other("a build piece moved"):
        bd = _dc(builds)
        o = bd[k0]["order"]
        o[-1][1] = [q + 1 for q in o[-1][1]]
        expect("a build piece moved", lambda: render(art, cat, PR, pcxd, bd), True, bd=bd)
    if not other("bag 1 not placed first"):
        bd = _dc(builds)
        o = bd[k0]["order"]
        o[0], o[n1] = o[n1], o[0]
        expect("bag 1 not placed first", lambda: render(art, cat, PR, pcxd, bd), True, bd=bd)
    if not other("a soft-drop count edited"):
        bd = _dc(builds)
        bd[k0]["order"][0][2] += 1
        expect("a soft-drop count edited", lambda: render(art, cat, PR, pcxd, bd), True, bd=bd)
    if not other("two build steps swapped so one floats"):
        bd = _dc(builds)
        rests = lambda cs, occ: any(q < 10 or (q - 10 in occ and q - 10 not in cs) for q in cs)
        o, sw = next((v["order"], i) for v in bd.values() for i in range(len(v["order"]) - 1)
                     if not rests(v["order"][i + 1][1], {q for _, cs, _ in v["order"][:i] for q in cs}))
        o[sw], o[sw + 1] = o[sw + 1], o[sw]
        expect("two build steps swapped so one floats", lambda: render(art, cat, PR, pcxd, bd), True, bd=bd)
    if not other("a soft drop moved to another step, total unchanged"):
        bd = _dc(builds)
        kk, o = next((k, v["order"]) for k, v in bd.items()
                     if any(x for _, _, x in v["order"]) and not all(x for _, _, x in v["order"]))
        a = next(i for i, st in enumerate(o) if st[2])
        z = next(i for i, st in enumerate(o) if not st[2])
        o[a][2], o[z][2] = 0, 1
        expect("a soft drop moved to another step, total unchanged", lambda: render(art, cat, PR, pcxd, bd), True, bd=bd)
    k180 = next((k for k, v in builds.items() if v.get("tst") is False), None)
    if k180 is None:
        print("  skipped: a build whose T needs a 180 (none in the artefact)")
    else:
        if not other("a build whose T reaches the slot neither without nor with 180"):
            bd = _dc(builds)
            bd[k180]["tst180"] = False
            expect("a build whose T reaches the slot neither without nor with 180", page, True, bd=bd)
        if not other("a no-180 miss with its 180 result dropped"):
            bd = _dc(builds)
            del bd[k180]["tst180"]
            expect("a no-180 miss with its 180 result dropped", page, True, bd=bd)
    hk = next((r for r, _ in R if r["kind"] == "held"), None)
    if hk is None:
        print("  skipped: a held build with a T in its first six steps (no ranked held card)")
    else:
        if not other("a held build with a T in its first six steps"):
            bd = _dc(builds)
            kh = f'{hk["name"]}#{live(hk)[0]}'
            bd[kh]["order"][0][0] = "T"
            expect("a held build with a T in its first six steps", lambda: render(art, cat, PR, pcxd, bd), True, bd=bd)
    if not other("a build missing"):
        bd = _dc(builds)
        del bd[k0]
        expect("a build missing", lambda: render(art, cat, PR, pcxd, bd), True, bd=bd)
    if not other("a class's worked-PC step moved"):
        px = _dc(pcxd)
        shown = {shown_line(cat, r) for r, _ in R}
        ln = next(k for k, v in px.items() if v["b3"] and k not in shown)
        pl = px[ln]["b3"]["plan"]
        pl[0][1] = [q + 1 for q in pl[0][1]]
        expect("a class's worked-PC step moved", lambda: render(art, cat, PR, px), True, px=px)
    expect("a worked-PC step's soft drop edited on the page", sub(r'data-sd="(\d+)" data-k="\d+">', lambda d: str(int(d) + 1)), True)
    expect("a worked-PC step's key count edited on the page", sub(r'<li data-p="[A-Z]" data-c="[\d,]+" data-h="[01]" data-sd="\d+" data-k="(\d+)">', lambda d: str(int(d) + 1)), True)
    expect("a worked-PC total edited on the page", sub(r'pcx-tot" data-sd="\d+" data-k="(\d+)">', lambda d: str(int(d) + 1)), True)
    if not other("a worked-PC soft-drop total edited in the artefact"):
        px = _dc(pcxd)
        ex0 = next(v["b3"] for v in px.values() if v["b3"])
        ex0["sd"] += 1
        expect("a worked-PC soft-drop total edited in the artefact", lambda: render(art, cat, PR, px), True, px=px)
    if not other("a soft drop claimed where nothing lies above (total kept consistent)"):
        px = _dc(pcxd)
        ex0 = next(v["b3"] for v in px.values() if v["b3"] and any(st[3] == 0 for st in v["b3"]["plan"]))
        st0 = next(st for st in ex0["plan"] if st[3] == 0)
        st0[3] = 1
        ex0["sd"] += 1
        expect("a soft drop claimed where nothing lies above (total kept consistent)", lambda: render(art, cat, PR, px), True, px=px)
    m = OP._ISLAND.search(page)
    isl = json.loads(m.group(1).replace("<\\/", "</"))
    e = next(v for v in isl["px"].values() if v["b3"])
    e["b3"][2][0][0] = (e["b3"][2][0][0] + 1) % 10
    expect("a class's worked-PC drawing moved in the island", page[:m.start(1)] + json.dumps(isl, separators=(",", ":"),
           ensure_ascii=False).replace("</", "<\\/") + page[m.end(1):], True)
    bdj = os.path.join(repo, "analysis", "tst-openers-tp-builds.json")
    try:
        bad_md5 = json.load(open(bdj))
        bad_md5["md5"]["tst_openers_tp"] = "0" * 32
        tmp = os.path.join(tempfile.mkdtemp(), "analysis")
        os.makedirs(tmp)
        json.dump(bad_md5, open(os.path.join(tmp, "tst-openers-tp-builds.json"), "w"))
        for f in ("tst-openers-tp.json",):
            shutil.copy(os.path.join(repo, "analysis", f), tmp)
        load_builds(os.path.dirname(tmp))
        survived += 1
        print("  SURVIVED: a stale builds artefact", file=sys.stderr)
    except Exception:
        killed += 1
        print("  killed: a stale builds artefact")
    for label, edit in (("a build the engine did not confirm reaches the TST", lambda v: v.update(tst=False)),
                        ("a build with no placement order", lambda v: v.update(order=None))):
        try:
            bad_b = json.load(open(bdj))
            edit(next(iter(bad_b["builds"].values())))
            tmp = os.path.join(tempfile.mkdtemp(), "analysis")
            os.makedirs(tmp)
            json.dump(bad_b, open(os.path.join(tmp, "tst-openers-tp-builds.json"), "w"))
            shutil.copy(os.path.join(repo, "analysis", "tst-openers-tp.json"), tmp)
            load_builds(os.path.dirname(tmp))
            survived += 1
            print(f"  SURVIVED: {label}", file=sys.stderr)
        except Exception:
            killed += 1
            print(f"  killed: {label}")
    # the orders artefact and the order lines
    odj = os.path.join(repo, "analysis", "tst-openers-tp-orders.json")
    try:
        bad_o = json.load(open(odj))
        bad_o["md5"]["tst_openers_tp"] = "0" * 32
        tmp = os.path.join(tempfile.mkdtemp(), "analysis")
        os.makedirs(tmp)
        json.dump(bad_o, open(os.path.join(tmp, "tst-openers-tp-orders.json"), "w"))
        shutil.copy(os.path.join(repo, "analysis", "tst-openers-tp.json"), tmp)
        load_orders(os.path.dirname(tmp))
        survived += 1
        print("  SURVIVED: a stale orders artefact", file=sys.stderr)
    except Exception:
        killed += 1
        print("  killed: a stale orders artefact")
    orders = load_orders(repo)
    R = ranked(art, cat)
    good = build_data(art, cat, R, PR, builds, pcxd, orders)
    if audit_orders(good, R, orders):
        survived += 1
        print("  SURVIVED (control fails): the order lines as built", file=sys.stderr)

    def island_mut(label, edit):
        def fn():
            isl = copy.deepcopy(good)
            if edit(isl) is False:
                return None
            return audit_orders(isl, R, orders)
        pooled(label, fn)

    def first(pred):
        for nm, c in isl_iter(good):
            for j, d in enumerate(c["d"]):
                if pred(d):
                    return nm, j
        return None

    def isl_iter(isl):
        return [(r["name"], isl["cards"][r["name"]]) for r, _ in R]

    def at(pred, f):
        hit = first(pred)
        if not hit:
            return lambda isl: False
        nm, j = hit
        return lambda isl: f(isl["cards"][nm]["d"][j])
    island_mut("n_inf edited", at(lambda d: True, lambda d: d.__setitem__(1, d[1] - 1)))
    island_mut("n0 edited", at(lambda d: d[0] > 0, lambda d: d.__setitem__(0, d[0] - 1)))
    island_mut("the held kind edited", at(lambda d: True, lambda d: d.__setitem__(2, "I" if d[2] != "I" else "O")))
    island_mut("a plan step's tile moved", lambda isl: next((c["pl"]["s"][0].__setitem__(0, c["pl"]["s"][0][0] + 1)
                                                          for _n, c in isl_iter(isl) if c["pl"]["s"]), False))
    island_mut("a plan's else dropped", lambda isl: next((c["pl"].__setitem__("e", None)
                                                         for _n, c in isl_iter(isl) if c["pl"]["e"]), False))

    def art_mut(label, edit, sec=False, key="plans"):
        def fn():
            od = copy.deepcopy(orders)
            S = od["no180"] if sec else od
            for card, pl in S[key].items():
                if edit(pl, S, card) is not False:
                    break
            else:
                return None
            return audit_orders(build_data(art, cat, R, PR, builds, pcxd, od), R, od)
        pooled(label + (" (no 180)" if sec else ""), fn)
    ranked_names = {r["name"] for r, _ in R}

    def easy_is_best(pl, S, card):
        if card not in ranked_names or pl == S["plans"][card]:
            return False
        S["easy"][card] = copy.deepcopy(S["plans"][card])
    art_mut("an easiest-first plan replaced by the best-first one", easy_is_best, key="easy")
    art_mut("an easiest-first plan replaced by the best-first one", easy_is_best, sec=True, key="easy")

    def w_flip(pl, od, card):
        if card not in ranked_names or not pl["steps"]:
            return False
        v = od["orders"][f'{card}#{pl["steps"][0][0]}']
        w = bytearray(base64.b64decode(v["w"]))
        w[0] ^= 1
        v["w"] = base64.b64encode(bytes(w)).decode()

    def r_pair(pl, od, card):  # a rule's precedence reversed: then it is invalid or its count moves
        if card not in ranked_names or not pl["steps"]:
            return False
        rl = pl["steps"][0][1][0]
        rl[0][0] = rl[0][0][::-1]

    def r_count(pl, od, card):
        if card not in ranked_names or not pl["steps"]:
            return False
        st = pl["steps"][0]
        st[1][0][1] -= 1
        st[2] -= 1

    def r_extra(pl, od, card):  # a precedence added that the rule already implies: not minimal
        if card not in ranked_names:
            return False
        for st in pl["steps"]:
            for rl in st[1]:
                if len(rl[0]) < 3:
                    a, b = rl[0][0]
                    x = next(k for k in "IJLOSTZ" if k not in (a, b))
                    if a + x not in rl[0] and x + b not in rl[0]:
                        rl[0] = rl[0] + [a + x, x + b] if len(rl[0]) == 1 else rl[0] + [a + x]
                        if len(rl[0]) > 3:
                            return False
                        return
        return False

    def s_swap(pl, od, card):
        if card not in ranked_names or len(pl["steps"]) < 2:
            return False
        pl["steps"][0], pl["steps"][1] = pl["steps"][1], pl["steps"][0]

    def s_drop(pl, od, card):  # a step dropped: the else no longer builds everything left
        if card not in ranked_names or not pl["steps"] or not pl["else"]:
            return False
        pl["steps"].pop(0)

    def e_count(pl, od, card):
        if card not in ranked_names or not pl["else"]:
            return False
        pl["else"][1] += 1

    def e_class(pl, od, card):  # the else moved to an earlier live class that does not build all of what is left
        if card not in ranked_names or not pl["else"] or not pl["steps"]:
            return False
        pl["else"][0] = pl["steps"][-1][0]

    def o_count(pl, od, card):
        if card not in ranked_names:
            return False
        pl["open"] += 1

    def z_count(pl, od, card):
        if card not in ranked_names:
            return False
        pl["none"] += 1
    def nr_count(pl, od, card):
        if card not in ranked_names or not pl["nr"]:
            return False
        pl["nr"][0][1] += 1

    def nr_to_step(pl, od, card):  # the 2026-11-24 bug: a never-built rule handed to a class
        if card not in ranked_names or not pl["nr"] or not pl["steps"]:
            return False
        rl = pl["nr"].pop(0)
        pl["steps"][0][1].insert(0, rl)
        pl["steps"][0][2] += rl[1]

    def nr_drop(pl, od, card):  # a never-built rule dropped: its orders fall to the else, which said 任何次序 over them
        if card not in ranked_names or not pl["nr"] or not pl["else"]:
            return False
        rl = pl["nr"].pop(0)
        pl["else"][1] += rl[1]

    def y_count(pl, od, card):
        if card not in ranked_names:
            return False
        pl["none_open"] += 1
    for sec in (False, True):
        art_mut("a never-built rule's count edited", nr_count, sec)
        art_mut("a never-built rule moved into a class step", nr_to_step, sec)
        art_mut("a never-built rule dropped into the else", nr_drop, sec)
        art_mut("the undecided never-built count edited", y_count, sec)
        art_mut("a w bit flipped", w_flip, sec)
        art_mut("a rule's precedence reversed", r_pair, sec)
        art_mut("a rule's count edited", r_count, sec)
        art_mut("a non-minimal rule", r_extra, sec)
        art_mut("two steps swapped", s_swap, sec)
        art_mut("a step dropped", s_drop, sec)
        art_mut("the else count edited", e_count, sec)
        art_mut("the else moved to a step's class", e_class, sec)
        art_mut("the open count edited", o_count, sec)
        art_mut("the never-built count edited", z_count, sec)

    def no180_gains(pl, od, card):  # the no-180 w gains an order the 180 w lacks
        if card not in ranked_names or not pl["steps"]:
            return False
        k = f'{card}#{pl["steps"][0][0]}'
        w = int.from_bytes(base64.b64decode(orders["orders"][k]["w"]), "little")
        miss = next((i for i in range(BAG) if not w >> i & 1), None)
        if miss is None:
            return False
        v = od["orders"][k]
        w0 = int.from_bytes(base64.b64decode(v["w"]), "little") | 1 << miss
        v["w"] = base64.b64encode(w0.to_bytes(BAG // 8, "little")).decode()
        v["n"] = [x + 1 for x in v["n"]]
    art_mut("an order built without 180 but not with it", no180_gains, True)

    def swap_sec(isl):  # the two sections' lines and plans swapped on a card where they differ
        for _n, c in isl_iter(isl):
            if c["d"] != c["d1"] and c["pl"] != c["pl1"]:
                c["d"], c["d1"], c["pl"], c["pl1"] = c["d1"], c["d"], c["pl1"], c["pl"]
                return
        return False
    island_mut("the 180 and no-180 lines swapped", swap_sec)
    island_mut("an easiest-first plan swapped for the best-first one", lambda isl: next((c.__setitem__("pl1e", c["pl1"])
                                                                                  for _n, c in isl_iter(isl) if c["pl1e"] != c["pl1"]), False))
    def sp_chain(sp, S, card):  # a two-class chain run the other way round: its counts move, or it is not the best
        for h in sp["halves"]:
            if card in ranked_names and len(h["chain"]) > 1:
                h["chain"] = h["chain"][::-1]
                return
        return False

    def sp_count(sp, S, card):
        if card not in ranked_names:
            return False
        sp["halves"][1]["chain"][0][1] -= 1

    def sp_pair(sp, S, card):  # the halves swapped: the pair then names the wrong half first
        if card not in ranked_names or sp["halves"][0] == sp["halves"][1]:
            return False
        sp["halves"] = sp["halves"][::-1]
    for f, lab in ((sp_chain, "a simple plan's chain reversed"), (sp_count, "a simple plan's count edited"),
                   (sp_pair, "a simple plan's halves swapped")):
        art_mut(lab, f, key="simple")
    art_mut("a simple plan's chain reversed", sp_chain, sec=True, key="simple")
    island_mut("the simple plans of the two sections swapped", lambda isl: next((c.update(sp=c["sp1"], sp1=c["sp"])
                                                                              for _n, c in isl_iter(isl) if c["sp"] != c["sp1"]), False))
    island_mut("a simple plan's tile moved", lambda isl: next((c["sp"]["h"][0][0][0].__setitem__(0, c["sp"]["h"][0][0][0][0] + 1)
                                                             for _n, c in isl_iter(isl)), False))
    island_mut("a no-180 plan step's tile moved", lambda isl: next((c["pl1"]["s"][0].__setitem__(0, c["pl1"]["s"][0][0] + 1)
                                                                  for _n, c in isl_iter(isl) if c["pl1"]["s"]), False))
    island_mut("a no-180 n_inf edited", lambda isl: next((c["d1"][0].__setitem__(1, c["d1"][0][1] + 1)
                                                         for _n, c in isl_iter(isl) if c["d1"] and c["d1"][0]), False))
    expect("an order line edited in the orders artefact",
           lambda: render(art, cat, PR, pcxd, None, L=Lsets, orders={**orders, "orders": {**orders["orders"], next(iter(orders["orders"])):
                                                                  {**next(iter(orders["orders"].values())), "n": [0, 0, 0, 1]}}}),
           True)
    report_expects()
    print(f"selftest: {killed} killed, {survived} survived")
    return 1 if survived else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out-dir")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    d = a.out_dir or os.path.join(REPO, "docs")
    os.makedirs(d, exist_ok=True)
    for name, page in render_all().items():
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(page)
        print(f"wrote {os.path.join(d, name)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
