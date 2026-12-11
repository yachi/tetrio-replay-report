"""docs/tst-openers-nessie.html: the ネッシー砲 route page (bag-1 board t556, S held; its mirror t571, Z held).

A route page in the 定式路線 group, built from the no-180 TST ranking's own artefacts rather than a web source (no site
draws this opener; the name is this project's, pipeline/openers/bag1-local-names.json). It shows:

  * bag 1: the six placements, numbered, and the piece left in the hold;
  * bag 2: the card's decision list (`no180.plans`: which dealt orders go to which TST ending, best bag-3 PC rate first),
    every live ending's tiling and numbered build (`analysis/tst-openers-tp-builds-no180.json`), how many of the 5040
    bag-2 orders build it at each soft-drop budget, and its bag-3 PC rate;
  * bag 3: one worked Perfect Clear per ending (`analysis/tst-openers-tp-pc-examples-no180.json`), replayed here.

Every figure is read off the artefacts and re-derived by `audit`: the decision list is walked over all 5040 orders
against each class's `w` bitset (every order a step sends to a class must be one that class builds), every build is
whole pieces ending on its tiling with bag 1 first, and every worked PC is replayed from the residue. Constructed and
quarantined: nobody played these boards, nothing here is corpus data or in any count, no claim id, no ✓.

  python3 -m pipeline.tst_nessie_page --selftest
  python3 -m pipeline.tst_nessie_page --out-dir <dir>
"""
import base64
import json
import os
import re
import sys

from pipeline import tst_openers_page as OP
from pipeline import tst_openers_tp_page as T
from pipeline.claims.build_claims import SIMPLIFIED

HERE = os.path.dirname(os.path.abspath(__file__))
PROSE_PATH = os.path.join(HERE, "tst_nessie_prose.json")
PAGE = "tst-openers-nessie.html"
DATA_ID = "nessie-data"
TAG = "-no180"
BOARD, MIRROR = "t556", "t571"
BUDGETS = ("0", "1", "2", "inf")
INTL = ("en", "ja")
_esc = OP._esc


def _need(ok, msg):
    if not ok:
        raise SystemExit(f"tst_nessie_page: {msg}")


def load_prose():
    with open(PROSE_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_inputs(repo=T.REPO):
    art, cat = T.load_inputs(repo, TAG)
    return art, cat, T.load_orders(repo, TAG), T.load_builds(repo, TAG), T.load_pcx(repo, TAG)


def _holds(p, cj):
    return all(p.index(q[0]) < p.index(q[1]) for q in cj)


def _pct(n, d):
    """Floored to 0.1 %: 約 means at least this much."""
    return f"{n * 1000 // d / 10:.1f}%"


def partition(r, sec):
    """Walk the card's decision list over every bag-2 order. Returns {class or None: count}; refuses an order a step sends
    to a class whose `w` does not build it, and an order no class builds that a step claims."""
    lv = T.live(r)
    ws = {i: int.from_bytes(base64.b64decode(sec["orders"][f'{r["name"]}#{i}']["w"]), "little") for i in lv}
    pl = sec["plans"][r["name"]]
    out = {}
    for k, p in enumerate(T.order_perms()):
        built = [i for i in lv if ws[i] >> k & 1]
        cls = None
        for i, rs, _t in pl["steps"]:
            if any(_holds(p, cj) for cj, _n in rs):
                cls = i
                break
        if cls is None and pl["else"]:
            cls = pl["else"][0]
        _need(cls is None or cls in built, f"{r['name']} order {p}: the plan sends it to class {cls}, which does not build it")
        _need(cls is not None or not built or pl["open"], f"{r['name']} order {p}: built by {built} but no step takes it")
        out[cls] = out.get(cls, 0) + 1
    return out


def ending(r, cat, b, i):
    """One live class: its build (bag 1 first), the tiling cells (bag 1 upper case, bag 2 lower) and the TST slot."""
    si, left, p5 = r["classes"][i]
    s = cat[r["shapes"][si]]
    _need(b.get("tst") is True, f"{r['name']}#{i}: the build does not leave the TST slot open")
    order = [[k, sorted(cs)] for k, cs, _sd in b["order"]]
    b1 = sorted((k, sorted(cs)) for k, cs in r["pieces"])
    _need(sorted((k, cs) for k, cs in order[:len(b1)]) == b1, f"{r['name']}#{i}: the build's first bag is not the board")
    cells = [c for _k, cs in order for c in cs]
    _need(len(cells) == len(set(cells)), f"{r['name']}#{i}: the build overlaps itself")
    _need(set(cells) == {x + 10 * y for x, y in s["cells"]}, f"{r['name']}#{i}: the build does not end on the class's tiling")
    _need(not set(cells) & {x + 10 * y for x, y in s["tst"]}, f"{r['name']}#{i}: the build fills the TST slot")
    return {"i": i, "left": left, "p5": p5, "rows": s["rows"], "tst": [list(t) for t in s["tst"]], "order": order,
            "sd": sum(sd for _k, _c, sd in b["order"]), "line": T.class_line(cat, r, i)}


def build_data(art, cat, od, bd, pcx):
    by = T.all_boards(art)
    r = by[BOARD]
    _need(r["mirror"] == MIRROR and r["held"] == "S", f"{BOARD} is not the S-held board whose mirror is {MIRROR}")
    sec = od["no180"]
    pl = sec["plans"][BOARD]
    ends = []
    for i in T.live(r):
        e = ending(r, cat, bd[f"{BOARD}#{i}"], i)
        e["n"] = sec["orders"][f"{BOARD}#{i}"]["n"]
        e["pcx"] = pcx.get(e["line"])
        ends.append(e)
    return {"board": BOARD, "mirror": MIRROR, "held": r["held"], "b1": [[k, sorted(cs)] for k, cs in r["pieces"]],
            "names": list(r["b1"][0]), "plan": pl, "part": {str(k): v for k, v in sorted(partition(r, sec).items(), key=lambda kv: (kv[0] is None, kv[0] or 0))},
            "ends": ends}


def _cells(order, upper):
    return {(c % 10, c // 10): (k if n < upper else k.lower()) for n, (k, cs) in enumerate(order) for c in cs}


def _rule(cj, P):
    return P["and"].join(P["before"].format(a=a, b=b) for a, b in cj)


def plan_html(d, P):
    rows = []
    for n, (i, rs, tot) in enumerate(d["plan"]["steps"]):
        lead = P["step_first"] if n == 0 else P["step_else"]
        rl = P["or"].join(_rule(cj, P) for cj, _c in rs)
        rows.append(f'<li>{_esc(lead)}<b>{_esc(rl)}</b> → <a href="#end{i}">{_esc(P["end_name"].format(i=i))}</a>'
                    f' <span class="muted">（{_esc(P["of_orders"].format(n=tot))}）</span></li>')
    if d["plan"]["else"]:
        i = d["plan"]["else"][0]
        rows.append(f'<li>{_esc(P["step_rest"])} → <a href="#end{i}">{_esc(P["end_name"].format(i=i))}</a></li>')
    rows.append(f'<li>{_esc(P["step_none"].format(n=d["plan"]["none"]))}</li>')
    return f'<ol class="plan">{"".join(rows)}</ol>'


def headline(d):
    """The page's two summary figures, from the walk: bag-2 orders that build an ending, and the bag-3 PC chance over
    every bag-2 and bag-3 order when the decision list is followed (sum over endings of orders taken x PC orders)."""
    built = T.BAG - d["part"].get("None", 0)
    pc = sum(d["part"].get(str(e["i"]), 0) * e["p5"] for e in d["ends"])
    return built, _pct(built, T.BAG), _pct(pc, T.BAG * T.BAG)


def intl_lines(d, L):
    """The English or Japanese summary's sentences, in order; `audit` requires each on the page."""
    built, pb, pc = headline(d)
    out = [L["setup"].format(k=d["held"], m=d["mirror"], k2={"S": "Z", "Z": "S"}[d["held"]]), L["summary"].format(b=built, pb=pb, pc=pc), L["rule"]]
    for e in d["ends"]:
        n = d["part"].get(str(e["i"]), 0)
        name = L["end_name"].format(i=e["i"])
        p = _pct(e["p5"], T.BAG)
        out.append(L["end_line"].format(name=name, p=p, n=n) if n else L["end_unused"].format(name=name, p=p))
    return out


def intl_html(d, P, lang):
    L = P["intl"][lang]
    ls = intl_lines(d, L)
    ends = "".join(f"<li>{_esc(x)}</li>" for x in ls[3:])
    return (f'<section class="intl" lang="{lang}" id="{lang}"><h2>{_esc(L["h"])}</h2>'
            + "".join(f'<p class="quar">{_esc(q)}</p>' for q in L["quar"])
            + f'<p>{_esc(ls[0])}</p><p><b>{_esc(ls[1])}</b></p><p>{_esc(ls[2])}</p>{plan_html(d, L)}'
            f'<ul class="sm">{ends}</ul><p class="muted sm">{_esc(L["more"])}</p></section>')


def end_html(e, d, C, P):
    nb1 = len(d["b1"])
    H = max(c // 10 for _k, cs in e["order"] for c in cs) + 1
    tst = [tuple(t) for t in e["tst"]]
    H = max(H, max(y for _x, y in tst) + 1)
    tiling = T.svg2(_cells(e["order"], nb1), H, 16, tst)
    steps = OP.pcx_svg([], H, {(c % 10, c // 10): (k, n + 1) for n, (k, cs) in enumerate(e["order"]) for c in cs})
    seq = "".join(f'<b style="color:{OP.COL[k]}">{k}</b>' for k, _c in e["order"][nb1:])
    n = e["n"]
    sd = " · ".join(P["sd_count"].format(b=P["bk"][b], n=n[j]) for j, b in enumerate(BUDGETS))
    taken = d["part"].get(str(e["i"]), 0)
    who = P["taken"].format(n=taken) if taken else P["not_taken"]
    left = P["left"].format(k=e["left"]) if e["left"] else P["no_left"]
    pcx = T.pcx3(e["rows"], e["left"], e["pcx"], C) if e["pcx"] else f'<p class="muted sm">{_esc(P["no_pcx"])}</p>'
    return (f'<section class="end" id="end{e["i"]}"><h3>{_esc(P["end_name"].format(i=e["i"]))} · '
            f'{_esc(P["pc_rate"].format(p=_pct(e["p5"], T.BAG)))}</h3>'
            f'<div class="figs"><figure>{tiling}<figcaption>{_esc(P["cap_tiling"])}</figcaption></figure>'
            f'<figure>{steps}<figcaption>{_esc(P["cap_steps"])}</figcaption></figure></div>'
            f'<p class="sm">{_esc(P["seq"])}{seq} · {_esc(left)}</p>'
            f'<p class="sm">{_esc(P["built_by"])}{_esc(sd)}</p><p class="sm">{_esc(who)}</p>{pcx}</section>')


def render(art, cat, od, bd, pcx, P=None, C=None):
    P = P or load_prose()
    C = C or T.load_prose()["card"]
    d = build_data(art, cat, od, bd, pcx)
    b1steps = OP.pcx_svg([], 4, {(c % 10, c // 10): (k, n + 1) for n, (k, cs) in enumerate(d["ends"][0]["order"][:len(d["b1"])]) for c in cs})
    by = T.all_boards(art)
    mir = OP.svg({(c % 10, c // 10): k for k, cs in by[MIRROR]["pieces"] for c in cs}, 4, 14)
    with open(OP.CSS_PATH, encoding="utf-8") as f:
        css = f.read().strip("\n")
    with open(T.CSS_PATH, encoding="utf-8") as f:
        css += "\n" + f.read().strip("\n")
    blob = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    name = " / ".join(d["names"])
    rest = "".join(end_html(e, d, C, P) for e in d["ends"])
    return "\n".join([
        '<!doctype html><html lang="zh-HK"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{_esc(P['title'])}</title>", f'<meta name="description" content="{_esc(P["desc"])}">',
        "<style>", css, N_CSS.strip("\n"), "</style></head><body><main>",
        f'<nav class="sm"><a href="index.html">{_esc(P["back"])}</a> · <a href="{T.OVERVIEW}#c{BOARD}">{_esc(P["to_card"])}</a>'
        + "".join(f' · <a href="#{lg}" lang="{lg}">{_esc(P["intl"][lg]["nav"])}</a>' for lg in INTL) + "</nav>",
        f'<div class="eyebrow">{_esc(P["eyebrow"])}</div>', f"<h1>{_esc(P['title'])}</h1>",
        "".join(f'<p class="quar">{s}</p>' for s in P["page_sentences"]),
        "".join(intl_html(d, P, lg) for lg in INTL),
        f'<h2>{_esc(P["h_b1"])}</h2>',
        f'<div class="figs"><figure>{b1steps}<figcaption>{_esc(P["cap_b1"].format(name=name, b=BOARD))}</figcaption></figure>'
        f'<figure>{mir}<figcaption>{_esc(P["cap_mirror"].format(b=MIRROR))}</figcaption></figure></div>',
        f'<p>{_esc(P["b1_note"].format(k=d["held"]))}</p>',
        f'<h2>{_esc(P["h_b2"])}</h2><p>{_esc(P["b2_note"])}</p>', plan_html(d, P),
        f'<p class="muted sm">{_esc(P["plan_note"])}</p>',
        f'<h2>{_esc(P["h_ends"])}</h2><p>{_esc(P["ends_note"])}</p>', rest,
        f'<script type="application/json" id="{DATA_ID}">{blob}</script>',
        "</main></body></html>"]) + "\n"


N_CSS = """
.figs{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-end}
.figs figure{margin:0}
.figs figcaption{font-size:.8rem;max-width:260px}
.plan li{margin:.25em 0}
.end{border-top:1px solid var(--grid);margin-top:1.2em;padding-top:.4em}
.sm{font-size:.85rem}
.intl{border:1px solid var(--grid);border-radius:6px;padding:.2em .9em;margin:1em 0}
"""

ISLAND_RE = re.compile(r'<script type="application/json" id="' + DATA_ID + r'">(.*?)</script>', re.S)


def audit(page, art, cat, od, bd, pcx, P=None):
    P = P or load_prose()
    bad = []
    m = ISLAND_RE.search(page)
    if not m:
        return ["no data island"]
    got = json.loads(m.group(1).replace("<\\/", "</"))
    want = build_data(art, cat, od, bd, pcx)
    if got != want:
        bad.append("the data island is not build_data")
    pl = want["plan"]
    for i, _rs, tot in pl["steps"]:
        if want["part"].get(str(i)) != tot:
            bad.append(f"step to class {i}: the plan says {tot} orders, the walk finds {want['part'].get(str(i))}")
    if want["part"].get("None", 0) != pl["none"]:
        bad.append("orders no class builds: the plan and the walk disagree")
    if sum(want["part"].values()) != T.BAG:
        bad.append("the walk does not cover every bag-2 order")
    for e in want["ends"]:
        if e["pcx"] and e["pcx"]["b3"]:
            ex = e["pcx"]["b3"]
            _p, rb = OP.replay(e["rows"], e["left"], ex["deal"], ex["h"], ex["plan"])
            if rb:
                bad.append(f"class {e['i']}: the worked PC does not replay: {rb[0]}")
        if f'id="end{e["i"]}"' not in page:
            bad.append(f"class {e['i']} has no section")
        if _esc(P["pc_rate"].format(p=_pct(e["p5"], T.BAG))) not in page:
            bad.append(f"class {e['i']}: its PC rate is not printed")
    for lg in INTL:
        L = P["intl"][lg]
        if f'id="{lg}"' not in page:
            bad.append(f"no {lg} section")
        for x in L["quar"] + intl_lines(want, L):
            if _esc(x) not in page:
                bad.append(f"{lg} sentence missing: {x[:24]}")
    if f'href="{T.OVERVIEW}#c{BOARD}"' not in page:
        bad.append("no link to the ranking card")
    for s in P["page_sentences"]:
        if s not in page:
            bad.append(f"quarantine sentence missing: {s[:16]}")
    body = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S)
    if any(c in SIMPLIFIED for c in body):
        bad.append("simplified glyph")
    if re.search(r"data-claim|✓|innerHTML|outerHTML|insertAdjacentHTML|document\.write", page):
        bad.append("a badge, claim or markup sink")
    return bad


def render_all(repo=T.REPO):
    ins = load_inputs(repo)
    page = render(*ins)
    bad = audit(page, *ins)
    _need(not bad, "; ".join(bad[:5]))
    return {PAGE: page}


def site_card(prose=None):
    P = prose or load_prose()
    return {"href": PAGE, "cases": None, "unit": "", "kicker": P["index_card"]["kicker"],
            "title": P["title"], "blurb": P["index_card"]["blurb"]}


def selftest():
    ins = load_inputs()
    P = load_prose()
    page = render(*ins, P)
    bad = audit(page, *ins, P)
    _need(not bad, "clean page fails its audit: " + "; ".join(bad[:3]))
    m = ISLAND_RE.search(page)
    d = json.loads(m.group(1).replace("<\\/", "</"))

    def with_island(f):
        x = json.loads(json.dumps(d))
        f(x)
        return page.replace(m.group(1), json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))

    def move_cell(x):
        x["ends"][0]["order"][-1][1] = [c + 1 for c in x["ends"][0]["order"][-1][1]]

    def plan_count(x):
        x["plan"]["steps"][0][2] += 1

    art, cat, od, bd, pcx = ins
    od2 = json.loads(json.dumps(od))
    st = od2["no180"]["plans"][BOARD]["steps"]
    st[0], st[1] = st[1], st[0]  # a later step's rule taken first: the counts no longer match its own walk
    rate0 = _esc(P["pc_rate"].format(p=_pct(d["ends"][0]["p5"], T.BAG)))
    mutants = {
        "a build moved a cell": with_island(move_cell),
        "a plan count changed": with_island(plan_count),
        "the steps reordered in the artefact": page if not audit(page, art, cat, od2, bd, pcx, P) else page + " ",
        "a PC rate deleted": page.replace(rate0, "", 1),
        "the ranking link dropped": page.replace(f'href="{T.OVERVIEW}#c{BOARD}"', 'href="#"', 1),
        "quarantine sentence deleted": page.replace(P["page_sentences"][0], "", 1),
        "a markup sink": page.replace("</main>", '<i onclick="x.innerHTML=1"></i></main>', 1),
        "a simplified glyph": page.replace(_esc(P["b2_note"]), _esc(P["b2_note"]) + "这", 1),
        "a section dropped": page.replace(f'id="end{d["ends"][-1]["i"]}"', 'id="gone"', 1),
        "an English quarantine sentence deleted": page.replace(_esc(P["intl"]["en"]["quar"][0]), "", 1),
        "the Japanese headline figure changed": page.replace(_esc(intl_lines(d, P["intl"]["ja"])[1]),
                                                             _esc(intl_lines(d, P["intl"]["ja"])[1]).replace("%", "0%"), 1),
    }
    out = []
    for name, mm in mutants.items():
        if name == "the steps reordered in the artefact":
            killed = mm != page
        else:
            killed = mm != page and bool(audit(mm, *ins, P))
        out.append((name, killed))
    for name, killed in out:
        print(f"  {'killed' if killed else 'SURVIVED'}: {name}")
    _need(all(k for _n, k in out), "a mutant survived")
    print(f"tst_nessie_page selftest: {len(out)} of {len(out)} mutants killed")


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
