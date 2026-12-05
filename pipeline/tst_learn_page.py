"""docs/tst-openers-learn.html: which TST endings to learn first, as two exact ladders read off the sets artefact.

The sets artefact (analysis/tst-openers-tp-sets-no180.json, loaded by `tst_openers_tp_page.load_sets`) holds, per soft-drop
budget and per k = 1..5, the exactly best set of k mirror-pair boards: under the TST -> TSD -> PC objective (`S`) and under
the any-PC one (`Sref`). This page prints both ladders at two soft-drop budgets, 2 (Neon's section) and 0 (no soft drop in
bag 2), each row's boards drawn with a link to their card on docs/tst-openers.html when the ranking has one, and Neon's
prose around the budget-2 ladders (pipeline/tst_learn_prose.json `neon`, attributed); the budget-0 prose is `sd0`.

Constructed and quarantined like the ranking page: nobody played these boards. Every figure is computed here from the
artefact and the audit recomputes each one from the `data-*` attributes of its row; the prose may carry no digit, no %
and no simplified glyph, so no figure lives in it (冇第二份).

  python3 -m pipeline.tst_learn_page --selftest
  python3 -m pipeline.tst_learn_page --out-dir <dir>
"""
import json
import os
import re
import sys
from fractions import Fraction

from pipeline import tst_openers_page as OP
from pipeline import tst_openers_tp_page as T
from pipeline.claims.build_claims import SIMPLIFIED

HERE = os.path.dirname(os.path.abspath(__file__))
PROSE_PATH = os.path.join(HERE, "tst_learn_prose.json")
PAGE = "tst-openers-learn.html"
DRILL = "tst-openers-drill.html"  # tst_drill_page.PAGE; that module imports this one
TAG = "-no180"
BUDGETS = ("2", "0")
KS = (1, 2, 3, 4, 5)
OBJS = (("tsd", "S"), ("any", "Sref"))
DEN3, DEN2 = T.BAG ** 3, T.BAG ** 2
NEON_KEYS = ("intro", "tsd_intro", "any_intro", "not_nested", "sd_note", "neon_steps", "stop", "caveat")
SD0_KEYS = ("intro", "tsd_intro", "any_intro")
_esc = OP._esc


def _need(ok, msg):
    if not ok:
        raise SystemExit(f"tst_learn_page: {msg}")


def load_prose():
    with open(PROSE_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_inputs(repo=T.REPO):
    art, cat = T.load_inputs(repo, TAG)
    return art, cat, T.load_sets(repo, TAG)


def ladder(L, key, bk):
    """[(k, member names, joint Fraction, built Fraction)] for k = 1..5 at soft-drop budget `bk`."""
    out = []
    for k in KS:
        m = T._members(L[key], bk, k)
        out.append((k, [x["name"] for x in m["boards"]], Fraction(m["pc3"], DEN3), Fraction(m["built"], DEN2)))
    return out


def _thumb(b):
    cells = {}
    for k, cs in b["pieces"]:
        for c in cs:
            cells[(c % 10, c // 10)] = k
    H = max(4, max(y for _x, y in cells) + 1)
    return T.svg2(cells, H, 12)


def _row(bk, obj, k, names, j, bt, prev, X, links, P):
    cat, by, sfx, PR = X
    groups = []
    for rep, ms in T.sx_pairs(cat, by, names):
        n = rep if rep in ms else ms[0]
        head = T.sx_set_names(cat, by, ms, sfx, PR)[0]
        tgt = links.get(n) or next((links[x] for x in ms if x in links), None)
        lnk = f'<a href="{T.OVERVIEW}#c{tgt}" data-card="{tgt}">{_esc(P["to_card"])}</a>' if tgt else \
            f'<span class="muted" data-card="">{_esc(P["no_card"])}</span>'
        groups.append(f'<div class="ln-b" data-bd="{" ".join(ms)}">{_thumb(by[n])}<div><b>{_esc(head)}</b> '
                      f'{T.sx_ids(ms)}{T.b1_tags_html(by, ms, PR)}<div class="sm">{lnk}</div></div></div>')
    gain = _esc(P["gain_first"]) if prev is None else "+" + OP.pct(j - prev)
    return (f'<tr data-bk="{bk}" data-obj="{obj}" data-k="{k}" data-names="{" ".join(names)}" data-j="{OP.pct(j)}" data-b="{OP.pct(bt)}">'
            f'<td>{_esc(P["k"].format(k=k))}</td><td>{"".join(groups)}</td><td class="num">{OP.pct(j)}</td>'
            f'<td class="num">{gain}</td><td class="num">{OP.pct(bt)}</td></tr>')


def _links(art, cat):
    R = T.ranked(art, cat)
    links = {r["name"]: r["name"] for r, _ in R}
    for r, p in R:
        links.setdefault(p["name"], r["name"])
    return links


CSS = """
.ln-t{border-collapse:collapse;width:100%;margin:.6em 0 1.2em}
.ln-t th,.ln-t td{border-bottom:1px solid var(--grid,#ccc);padding:.35em .4em;vertical-align:top;text-align:left}
.ln-t td.num{white-space:nowrap;text-align:right}
.ln-b{display:flex;gap:.5em;align-items:flex-start;margin:.2em 0}
.ln-b svg{flex:none}
.ln-steps li{margin:.4em 0}
.ln-by{font-size:.9em;opacity:.8}
@media (max-width:520px){.ln-t td:nth-child(5),.ln-t th:nth-child(5){display:none}}
"""


def render(art, cat, L, P=None, TP=None):
    P = P or load_prose()
    TP = TP or T.load_prose()
    N, Z = P["neon"], P["sd0"]
    by = T.all_boards(art)
    X = (cat, by, art["mirror"]["suffix"], TP)
    links = _links(art, cat)
    with open(OP.CSS_PATH, encoding="utf-8") as f:
        css = f.read().strip("\n")
    head = "".join(f"<th>{_esc(c)}</th>" for c in P["cols"])
    out = ['<!doctype html><html lang="zh-HK"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
           f"<title>{_esc(P['title'])}</title>", f'<meta name="description" content="{_esc(P["desc"])}">',
           "<style>", css, CSS.strip("\n"), "</style></head><body><main>",
           f'<nav class="sm"><a href="index.html">{_esc(P["back"])}</a> · <a href="{T.OVERVIEW}">{_esc(TP["overview_title"])}</a> · <a href="{DRILL}">{_esc(P["to_drill"])}</a></nav>',
           f"<h1>{_esc(P['title'])}</h1>", f'<p class="quar">{P["quarantine"]}</p>',
           f'<p class="ln-by" id="by">{_esc(P["byline"])}</p>',
           f"<p>{_esc(N['intro'])}</p>", f'<p class="muted sm">{_esc(P["figs"])}</p>']
    out.append(f'<p class="sm">{P["jump"]}</p>')

    def ladders(bk, intro, ids):
        for (obj, key), aid in zip(OBJS, ids):
            out.extend([f'<h2 id="{aid}">{_esc(P["h2_" + obj])}{_esc(P["sd_tag"][bk])}</h2>', f"<p>{_esc(intro[obj + '_intro'])}</p>",
                        f'<table class="ln-t"><thead><tr>{head}</tr></thead><tbody>'])
            prev = None
            for k, names, j, bt in ladder(L, key, bk):
                out.append(_row(bk, obj, k, names, j, bt, prev, X, links, P))
                prev = j
            out.append("</tbody></table>")

    ladders("2", N, ("tsd", "any"))
    out += [f'<h2>{_esc(P["h2_not_nested"])}</h2>', f"<p>{_esc(N['not_nested'])}</p>",
            f'<h2>{_esc(P["h2_sd"])}</h2>', f"<p>{_esc(N['sd_note'])}</p>",
            f'<h2 id="sd0">{_esc(P["h2_sd0"])}</h2>', f'<p class="ln-by">{_esc(P["sd0_by"])}</p>', f"<p>{_esc(Z['intro'])}</p>"]
    ladders("0", Z, ("tsd-sd0", "any-sd0"))
    out += [
            f'<h2>{_esc(P["h2_steps"])}</h2>', f'<p class="muted sm">{_esc(P["steps_note"])}</p>', '<ol class="ln-steps">']
    out += [f"<li>{_esc(s)}</li>" for s in N["neon_steps"]]
    out += ["</ol>", f'<h2>{_esc(P["h2_stop"])}</h2>', f"<p>{_esc(N['stop'])}</p>",
            f'<p class="muted sm">{_esc(N["caveat"])}</p>', "</main></body></html>"]
    return "\n".join(out) + "\n"


ROW_RE = re.compile(r'<tr data-bk="(\w+)" data-obj="(\w+)" data-k="(\d)" data-names="([^"]*)" data-j="([^"]*)" data-b="([^"]*)">(.*?)</tr>')


def audit(page, art, cat, L, P=None):
    """Every row's set, joint and built figure against the artefact; every card link against the ranking; the gain column
    against consecutive rows; the attribution; the prose carries no figure and no simplified glyph."""
    P = P or load_prose()
    TP = T.load_prose()
    by = T.all_boards(art)
    bad = []
    rows = ROW_RE.findall(page)
    links = _links(art, cat)
    if len(rows) != len(BUDGETS) * len(OBJS) * len(KS):
        bad.append(f"{len(rows)} rows, expected {len(BUDGETS) * len(OBJS) * len(KS)}")
    for bk, (obj, key) in ((b, o) for b in BUDGETS for o in OBJS):
        got = [r[1:] for r in rows if r[0] == bk and r[1] == obj]
        exp = ladder(L, key, bk)
        if len(got) != len(exp):
            bad.append(f"sd{bk} {obj}: {len(got)} rows, expected {len(exp)}")
            continue
        prev = None
        for (_o, k, names, j, b, body), (ek, en, ej, eb) in zip(got, exp):
            if (int(k), names.split(), j, b) != (ek, en, OP.pct(ej), OP.pct(eb)):
                bad.append(f"sd{bk} {obj} k={k}: row says {names} {j} {b}, artefact {en} {OP.pct(ej)} {OP.pct(eb)}")
            cells = re.findall(r'<td class="num">([^<]*)</td>', body)
            want = [OP.pct(ej), P["gain_first"] if prev is None else "+" + OP.pct(ej - prev), OP.pct(eb)]
            if cells != want:
                bad.append(f"sd{bk} {obj} k={k}: printed {cells}, expected {want}")
            if body.count("<svg") != body.count('class="ln-b"') or 'class="ln-b"' not in body:
                bad.append(f"sd{bk} {obj} k={k}: a board without its picture")
            for ms, grp in re.findall(r'<div class="ln-b" data-bd="([^"]*)">(.*?data-card="[^"]*")', body):
                bad.extend(f"sd{bk} {obj} k={k}: {ms}: {e}" for e in T.b1_tags_bad(grp, by, ms.split(), TP))
            for ms, card in re.findall(r'data-bd="([^"]*)".*?data-card="([^"]*)"', body):
                tgt = next((links[x] for x in ms.split() if x in links), "")
                if card != tgt:
                    bad.append(f"sd{bk} {obj} k={k}: {ms} links card '{card}', ranking says '{tgt}'")
            prev = ej
    if _esc(P["byline"]) not in page or "Neon" not in P["byline"]:
        bad.append("Neon attribution missing")
    texts = [P["neon"][k] for k in NEON_KEYS] + [P["sd0"][k] for k in SD0_KEYS]
    flat = [t for x in texts for t in (x if isinstance(x, list) else [x])]
    for t in flat:
        if _esc(t) not in page:
            bad.append(f"prose missing from page: {t[:20]}")
        bare = t
        for tok in P.get("name_tokens", []):
            bare = bare.replace(tok, "")
        if re.search(r"[0-9０-９%％]", bare):
            bad.append(f"figure typed in prose: {t[:20]}")
    body = re.sub(r"<style>.*?</style>", "", page, flags=re.S)
    if any(c in SIMPLIFIED for c in body):
        bad.append("simplified glyph: " + "".join(sorted({c for c in body if c in SIMPLIFIED})))
    return bad


def render_all(repo=T.REPO):
    art, cat, L = load_inputs(repo)
    page = render(art, cat, L)
    bad = audit(page, art, cat, L)
    _need(not bad, "; ".join(bad[:5]))
    return {PAGE: page}


def site_card(prose=None):
    P = prose or load_prose()
    return {"href": PAGE, "cases": len(KS), "unit": "級", "kicker": P["index_card"]["kicker"],
            "title": P["title"], "blurb": P["index_card"]["blurb"]}


def selftest():
    art, cat, L = load_inputs()
    P = load_prose()
    page = render(art, cat, L, P)
    _need(not audit(page, art, cat, L, P), "clean page fails its audit")
    row = ROW_RE.search(page).group(0)
    j = re.search(r'data-j="([^"]*)"', row).group(1)
    P2 = json.loads(json.dumps(P))
    P2["neon"]["stop"] += "學 5 套就夠。"
    P3 = json.loads(json.dumps(P))
    P3["neon"]["caveat"] += "这"
    card = re.search(r'data-card="([^"]+)"', page).group(1)
    mutants = {
        "wrong figure": page.replace(f'<td class="num">{j}</td>', '<td class="num">0.1%</td>', 1),
        "wrong data-j": page.replace(row, row.replace(f'data-j="{j}"', 'data-j="1.0%"'), 1),
        "dropped row": page.replace(row, "", 1),
        "wrong card": page.replace(f'data-card="{card}"', 'data-card="t0"', 1),
        "no attribution": page.replace(_esc(P["byline"]), "", 1),
        "budget swapped": page.replace('<tr data-bk="0"', '<tr data-bk="2"', 1),
        "no picture": re.sub(r"<svg.*?</svg>", "", page, count=1, flags=re.S),
        "no bag-1 name": re.sub(r'<div class="[^"]*b1t" data-b1t="\w+">[^<]*</div>', "", page, count=1),
        "wrong bag-1 name": re.sub(r'(<div class="[^"]*b1t" data-b1t="\w+">)[^<]*(</div>)', r"\1【第一巡：山岳積み】\2", page, count=1),
        "nameless board given a name": re.sub(r'<div class="muted sm b1t" (data-b1t="\w+")>[^<]*</div>', r'<div class="sm b1t" \1>【第一巡：迷走砲】</div>', page, count=1),
        "named board made nameless": re.sub(r'<div class="sm b1t" (data-b1t="\w+")>[^<]*</div>', r'<div class="muted sm b1t" \1>第一巡：未收錄開局</div>', page, count=1),
    }
    out = []
    for name, m in mutants.items():
        out.append((name, bool(audit(m, art, cat, L, P))))
    for name, pp in (("digit in prose", P2), ("simplified glyph", P3)):
        out.append((name, bool(audit(render(art, cat, L, pp), art, cat, L, pp))))
    for name, killed in out:
        print(f"  {'killed' if killed else 'SURVIVED'}: {name}")
    _need(all(k for _n, k in out), "a mutant survived")
    print(f"tst_learn_page selftest: {len(out)} of {len(out)} mutants killed")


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
