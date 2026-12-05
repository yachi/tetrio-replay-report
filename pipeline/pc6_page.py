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


def picture(b, cs=11):
    """The board drawn with one tiling whose pieces leave out the held kind."""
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
h1{overflow-wrap:anywhere}
@media (max-width:620px){.p6-t td:nth-child(n+7),.p6-t th:nth-child(n+7),.p6-t td:nth-child(3),.p6-t th:nth-child(3){display:none}
.p6-b{flex-direction:column}.p6-t{font-size:.9em}.p6-t th,.p6-t td{padding:.3em .25em}}
"""

COLS = ("built", "joint", "pcb", "eatk", "apc", "single")


def row_id(b):
    """The inf table's row id for a board: its cells, so a link from the other tables lands on its picture."""
    return "b" + b["key"].split("|")[0].replace(",", "-") + "h" + b["key"].split("|")[1].replace(".", "n")


def _row(rank, b, o, bk, art, P, pic):
    s = strings(figures(b, bk, art))
    nm = names(b, o)
    label = " / ".join(_esc(x) for x in nm) if nm else f'<span class="muted">{_esc(P["unnamed"])}</span>'
    mir = P["mirror_self"] if o is None else P["mirror_pair"]
    attrs = " ".join(f'data-{k}="{s[k]}"' for k in COLS)
    rid = f' id="{row_id(b)}"' if pic else ""
    if not pic:
        label = f'<a href="#{row_id(b)}">{label}</a>'
    board = (f'<div class="p6-b">{picture(b) if pic else ""}<div><b>{label}</b>'
             f'<div class="sm muted">{_esc(_hold(b, P))} · {_esc(mir)}</div></div></div>')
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


def render(art, P=None):
    P = P or load_prose()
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
        out += [_row(r, b, o, bk, art, P, bk == "inf") for r, b, o in ranked(art, bk)]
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
    out += ["</ul>", "</main></body></html>"]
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


def audit(page, art, P=None):
    """Every row's rank, order and figures against the artefact; the zero list; the prose on the page, with no figure
    and no simplified glyph; the attribution."""
    P = P or load_prose()
    bad = invariants(art)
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
            if bk == "inf" and "<svg" not in body:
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
