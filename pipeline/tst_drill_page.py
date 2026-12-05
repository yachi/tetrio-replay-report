"""docs/tst-openers-drill.html: practise building a TST ending from a dealt bag 2, no 180 rotation.

Each drill is one card of the 學邊幾個 ladders (docs/tst-openers-learn.html; the representative card of every board in
them, as `tst_learn_page._links` maps it). Bag 1 starts placed and the piece it left out in the hold, as the ranking counts
it; the page deals a random bag-2 order that some ending of the card builds, and the player plays it with the keys (no 180).
The drill is solved by a T lock the engine calls a full T-spin clearing three rows whose board before the lock is, cell for
cell, one of the card's endings (`analysis/tst-openers-tp-builds-no180.json`, one tiling per live class). A full TST on a
board that is no listed ending is reported as one, not as solved.

Which ending the hint draws is the card's decision list (`no180.plans`, best bag-3 PC rate first): the first step one of
whose rules holds for the dealt order, else its `else` class, else the first class whose `w` builds the order. `w` is the
set of the 5040 bag-2 orders a class builds at an unlimited soft-drop budget, so the drill sets no soft-drop limit. Every
choice is computed here and re-checked: the chosen class's `w` must hold the order, and an order no class builds is never
dealt.

Constructed and quarantined: nobody played these boards, nothing here is corpus data or in any count, no claim id, no ✓.
The in-page engine is pipeline/cutcopy_practice_engine.js (inlined, not edited); this page never asks it for a 180.

  python3 -m pipeline.tst_drill_page --selftest
  python3 -m pipeline.tst_drill_page --out-dir <dir>
"""
import base64
import json
import os
import re
import sys

from pipeline import tst_learn_page as LP
from pipeline import tst_openers_page as OP
from pipeline import tst_openers_tp_page as T
from pipeline.claims.build_claims import SIMPLIFIED

HERE = os.path.dirname(os.path.abspath(__file__))
PROSE_PATH = os.path.join(HERE, "tst_drill_prose.json")
JS_PATH = os.path.join(HERE, "tst_drill_page.js")
ENGINE_PATH = os.path.join(HERE, "cutcopy_practice_engine.js")
CSS_PATH = os.path.join(HERE, "cutcopy_practice_page.css")
PAGE = "tst-openers-drill.html"
DATA_ID = "drill-data"
TAG = "-no180"
TILE = "0123456789abcdefghijklmnopqrstuvwxyz"
_esc = OP._esc


def _need(ok, msg):
    if not ok:
        raise SystemExit(f"tst_drill_page: {msg}")


def load_prose():
    with open(PROSE_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_inputs(repo=T.REPO):
    art, cat, L = LP.load_inputs(repo)
    od = T.load_orders(repo, TAG)
    bd = T.load_builds(repo, TAG)
    return art, cat, L, od, bd


def cards(art, cat, L):
    """The representative cards of every board in the learn page's ladders, in ladder order (first appearance)."""
    links = LP._links(art, cat)
    out = []
    for bk in LP.BUDGETS:
        for _obj, key in LP.OBJS:
            for _k, names, _j, _b in LP.ladder(L, key, bk):
                for n in names:
                    c = links.get(n)
                    _need(c is not None, f"ladder board {n} has no card")
                    if c not in out:
                        out.append(c)
    return out


def _holds(p, cj):
    return all(p.index(q[0]) < p.index(q[1]) for q in cj)


def plan_string(r, sec):
    """5040 characters, one per bag-2 order in `order_perms()` order: the tile index (a live-class position, base 36) of the
    class the card's decision list sends that order to, '.' when no class builds it."""
    lv = T.live(r)
    _need(len(lv) <= len(TILE), f"{r['name']}: more live classes than tile characters")
    ws = {i: int.from_bytes(base64.b64decode(sec["orders"][f'{r["name"]}#{i}']["w"]), "little") for i in lv}
    pl = sec["plans"][r["name"]]
    out = []
    for k, p in enumerate(T.order_perms()):
        built = [i for i in lv if ws[i] >> k & 1]
        cls = None
        if any(_holds(p, cj) for cj, _n in pl["nr"]):
            _need(not built, f"{r['name']} order {p}: a never-built rule matches an order {built} builds")
        else:
            for i, rs, _t in pl["steps"]:
                if any(_holds(p, cj) for cj, _n in rs):
                    cls = i
                    break
            if cls is None and pl["else"]:
                cls = pl["else"][0]
            if cls is None and built:
                cls = built[0]
        if cls is None:
            _need(not built, f"{r['name']} order {p}: no class chosen although {built} build it")
            out.append(".")
        else:
            _need(cls in built, f"{r['name']} order {p}: the plan sends it to class {cls}, whose w does not build it")
            out.append(TILE[lv.index(cls)])
    return "".join(out)


def card_data(art, cat, r, sec, bd, PR):
    """One drill: bag 1, the held piece, every live class's tiling (placement order, bag 1 first), the plan string."""
    lv = T.live(r)
    b1 = sorted((k, sorted(cs)) for k, cs in r["pieces"])
    cls = []
    for i in lv:
        b = bd[f'{r["name"]}#{i}']
        _need(b.get("tst") is True, f"{r['name']}#{i}: the build does not leave the TST slot open")
        order = [[k, list(cs)] for k, cs, _sd in b["order"]]
        _need(sorted((k, sorted(cs)) for k, cs in order[:len(b1)]) == b1, f"{r['name']}#{i}: the build's first bag is not the board")
        cells = sorted(c for _k, cs in order for c in cs)
        _need(len(cells) == len(set(cells)), f"{r['name']}#{i}: the build overlaps itself")
        cls.append({"i": i, "o": order[len(b1):]})
    sfx = art["mirror"]["suffix"]
    return {"name": r["name"], "title": T.board_title(cat, r, sfx, PR), "held": r["held"],
            "b1": [[k, list(cs)] for k, cs in r["pieces"]], "cls": cls, "plan": plan_string(r, sec)}


def build_data(art, cat, L, od, bd, PR=None):
    PR = PR or T.load_prose()
    by = T.all_boards(art)
    sec = od["no180"]
    return {"perm_check": T.order_perms()[:3] + T.order_perms()[-1:],
            "cards": [card_data(art, cat, by[n], sec, bd, PR) for n in cards(art, cat, L)]}


def render(art, cat, L, od, bd, P=None):
    P = P or load_prose()
    data = build_data(art, cat, L, od, bd)
    with open(CSS_PATH, encoding="utf-8") as f:
        css = f.read().strip("\n")
    with open(ENGINE_PATH, encoding="utf-8") as f:
        eng = f.read()
    with open(JS_PATH, encoding="utf-8") as f:
        js = f.read()
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    opts = "".join(f'<option value="{k}">{_esc(c["title"])}（{_esc(c["name"])}）</option>' for k, c in enumerate(data["cards"]))
    keys = "".join(f"<li>{s}</li>" for s in P["keys"])
    return "\n".join([
        '<!doctype html><html lang="zh-HK"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{_esc(P['title'])}</title>", f'<meta name="description" content="{_esc(P["desc"])}">',
        "<style>", css, P_CSS.strip("\n"), "</style></head><body><div class=\"wrap\">",
        f'<p class="back"><a href="index.html">{_esc(P["back"])}</a> · <a href="{LP.PAGE}">{_esc(P["to_learn"])}</a> · '
        f'<a href="{T.OVERVIEW}">{_esc(P["to_ranking"])}</a></p>',
        f'<p class="eyebrow">{_esc(P["eyebrow"])}</p>',
        f'<div class="top"><h1>{_esc(P["title"])}</h1><select id="card" class="psel" style="display:block" aria-label="{_esc(P["pick"])}">{opts}</select></div>',
        f'<div class="qn">{"".join(f"<p>{s}</p>" for s in P["page_sentences"])}</div>',
        '<div class="main"><div class="col"><div class="stage">',
        f'<div class="side"><div class="box"><b>{_esc(P["hold"])}</b><canvas id="hold" width="56" height="44"></canvas></div></div>',
        '<canvas id="board" width="240" height="480"></canvas>',
        f'<div class="side"><div class="box"><b>{_esc(P["next"])}</b><canvas id="next" width="56" height="300"></canvas></div></div>',
        '</div>',
        f'<p id="status" class="fb"></p>',
        '<div class="row act">',
        f'<button class="btn pri" id="deal">{_esc(P["deal"])}</button><button class="btn" id="retry">{_esc(P["retry"])}</button>'
        f'<button class="btn" id="undo">{_esc(P["undo"])}</button><button class="btn" id="hint" aria-pressed="false">{_esc(P["hint"])}</button>',
        '</div>',
        '<div class="pad" id="pad">' + "".join(
            f'<button class="btn k" data-a="{a}" aria-label="{_esc(lab)}">{_esc(sym)}</button>' for a, sym, lab in P["pad"]) + "</div>",
        '</div><div class="panel">',
        f'<h2>{_esc(P["h_how"])}</h2><p class="note">{_esc(P["how"])}</p>',
        f'<ul class="keys">{keys}</ul>',
        f'<h2>{_esc(P["h_order"])}</h2><p class="note">{_esc(P["order_note"])}</p><p id="order" class="path"></p>',
        f'<h2>{_esc(P["h_log"])}</h2><ol id="log" class="log"></ol>',
        f'<p class="note">{_esc(P["counts_note"])}</p>',
        '</div></div>',
        f'<script type="application/json" id="{DATA_ID}">{blob}</script>',
        f'<script type="application/json" id="drill-prose">{json.dumps(P["js"], ensure_ascii=False)}</script>',
        "<script>", eng, js, "</script>", "</div></body></html>"]) + "\n"


P_CSS = """
#hint[aria-pressed="true"]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.pad{grid-template-columns:repeat(4,1fr)}
"""

ISLAND_RE = re.compile(r'<script type="application/json" id="' + DATA_ID + r'">(.*?)</script>', re.S)


def audit(page, art, cat, L, od, bd, P=None):
    P = P or load_prose()
    bad = []
    m = ISLAND_RE.search(page)
    if not m:
        return ["no data island"]
    got = json.loads(m.group(1).replace("<\\/", "</"))
    want = build_data(art, cat, L, od, bd)
    if got != want:
        bad.append("the data island is not build_data")
    else:
        for c in got["cards"]:
            lv = len(c["cls"])
            if set(c["plan"]) - set("." + TILE[:lv]):
                bad.append(f"{c['name']}: plan names a tile that is not a live class")
            if c["plan"].count(".") == len(c["plan"]):
                bad.append(f"{c['name']}: no order can be dealt")
    for s in P["page_sentences"]:
        if s not in page:
            bad.append(f"quarantine sentence missing: {s[:16]}")
    body = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S)
    if any(c in SIMPLIFIED for c in body + json.dumps(P["js"], ensure_ascii=False)):
        bad.append("simplified glyph")
    if re.search(r"data-claim|✓|innerHTML|outerHTML|insertAdjacentHTML|document\.write", body):
        bad.append("a badge, claim or markup sink")
    js = page[page.rfind("<script>"):]
    if re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", js):
        bad.append("a markup sink in the script")
    with open(ENGINE_PATH, encoding="utf-8") as f:
        own = js.replace(f.read(), "", 1)  # the engine offers a 180 to its own pages; this page's script must not ask for one
    if re.search(r"rotate\([^)]*,\s*2\)", own):
        bad.append("the script asks the engine for a 180")
    return bad


def render_all(repo=T.REPO):
    art, cat, L, od, bd = load_inputs(repo)
    page = render(art, cat, L, od, bd)
    bad = audit(page, art, cat, L, od, bd)
    _need(not bad, "; ".join(bad[:5]))
    return {PAGE: page}


def site_card(prose=None, n=None):
    P = prose or load_prose()
    return {"href": PAGE, "cases": n, "unit": "張卡", "kicker": P["index_card"]["kicker"],
            "title": P["title"], "blurb": P["index_card"]["blurb"]}


def selftest():
    art, cat, L, od, bd = load_inputs()
    P = load_prose()
    page = render(art, cat, L, od, bd, P)
    bad = audit(page, art, cat, L, od, bd, P)
    _need(not bad, "clean page fails its audit: " + "; ".join(bad[:3]))
    m = ISLAND_RE.search(page)
    d = json.loads(m.group(1).replace("<\\/", "</"))

    def with_island(f):
        x = json.loads(json.dumps(d))
        f(x)
        return page.replace(m.group(1), json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))

    def flip_plan(x):
        c = x["cards"][0]
        k = next(i for i, ch in enumerate(c["plan"]) if ch != ".")
        c["plan"] = c["plan"][:k] + "." + c["plan"][k + 1:]

    def bad_tile(x):
        c = x["cards"][0]
        k = next(i for i, ch in enumerate(c["plan"]) if ch != ".")
        c["plan"] = c["plan"][:k] + TILE[len(c["cls"])] + c["plan"][k + 1:]

    def move_cell(x):
        o = x["cards"][0]["cls"][0]["o"][0]
        o[1] = [c + 1 for c in o[1]]

    def drop_card(x):
        x["cards"].pop()

    def swap_held(x):
        c = x["cards"][0]
        c["held"] = "T" if c["held"] != "T" else "L"

    mutants = {
        "plan says never built": with_island(flip_plan),
        "plan names a missing tile": with_island(bad_tile),
        "an ending moved a cell": with_island(move_cell),
        "a card dropped": with_island(drop_card),
        "held piece changed": with_island(swap_held),
        "quarantine sentence deleted": page.replace(P["page_sentences"][0], "", 1),
        "a 180 asked of the engine": page.replace("E.rotate(st.board, st.cur, 1)", "E.rotate(st.board, st.cur, 2)", 1),
        "a markup sink": page.replace("textContent =", "innerHTML =", 1),
        "a simplified glyph": page.replace(_esc(P["how"]), _esc(P["how"]) + "这", 1),
    }
    out = []
    for name, mm in mutants.items():
        out.append((name, mm != page and bool(audit(mm, art, cat, L, od, bd, P))))
    for name, killed in out:
        print(f"  {'killed' if killed else 'SURVIVED'}: {name}")
    _need(all(k for _n, k in out), "a mutant survived")
    print(f"tst_drill_page selftest: {len(out)} of {len(out)} mutants killed")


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
