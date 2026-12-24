"""docs/tst-openers-nessie{,-en,-ja}.html: the ネッシー砲 route page, in Cantonese, English and Japanese (bag-1 board t556, S held; its mirror t571, Z held).

A route page in the 定式路線 group, built from the no-180 TST ranking's own artefacts rather than a web source (no site
draws this opener; the name is this project's, pipeline/openers/bag1-local-names.json). It shows:

  * bag 1: the six placements, numbered, and the piece left in the hold;
  * bag 2: the card's decision list (`no180.plans`: which dealt orders go to which TST ending, best bag-3 PC rate first),
    every live ending's tiling and numbered build (`analysis/tst-openers-tp-builds-no180.json`), how many of the 5040
    bag-2 orders build it at each soft-drop budget, and its bag-3 PC rate;
  * bag 3: one worked Perfect Clear per ending (`analysis/tst-openers-tp-pc-examples-no180.json`), replayed here;
  * bags 3 and 4 (#tetris-pc-groups): the same route split by where the TSD goes and which column takes the Tetris,
    sampled (2000 deals per ending, `analysis/nessie-route-groups.json`, each deal checked against the exact count);
  * bags 3 and 4 (#tetris-pc): how often each picked ending can still make a 7-row Perfect Clear holding a full TSD and
    a Tetris (`analysis/nessie-route-exact.json`, counted exhaustively on CI), weighted by the decision list, and one
    worked route each, replayed here.

Every figure is read off the artefacts and re-derived by `audit`: the decision list is walked over all 5040 orders
against each class's `w` bitset (every order a step sends to a class must be one that class builds), every build is
whole pieces ending on its tiling with bag 1 first, and every worked PC is replayed from the residue. Constructed and
quarantined: nobody played these boards, nothing here is corpus data or in any count, no claim id, no ✓.

  python3 -m pipeline.tst_nessie_page --selftest
  python3 -m pipeline.tst_nessie_page --out-dir <dir>
"""
import base64
import hashlib
import json
import os
import re
import sys

from pipeline import tst_openers_page as OP
from pipeline import tst_openers_tp_page as T
from pipeline.check_runner_share import schedule_free
from pipeline.claims.build_claims import SIMPLIFIED

HERE = os.path.dirname(os.path.abspath(__file__))
PROSE_PATH = os.path.join(HERE, "tst_nessie_prose.json")
PAGE = "tst-openers-nessie.html"
BASE = "https://yachi.github.io/tetrio-replay-report/"
# (BCP 47 tag, file, Open Graph locale): one URL per language, every page listing all three as hreflang alternates.
LANGS = (("zh-HK", PAGE, "zh_HK"), ("en", "tst-openers-nessie-en.html", "en_US"), ("ja", "tst-openers-nessie-ja.html", "ja_JP"))
X_DEFAULT = "en"
STANDALONE = frozenset(f for lg, f, _o in LANGS if lg != "zh-HK")  # carry their own nav; bin/build-docs adds no Cantonese header
DATA_ID = "nessie-data"
TAG = "-no180"
BOARD, MIRROR = "t556", "t571"
BUDGETS = ("0", "1", "2", "inf")
ROUTE_REL = "analysis/nessie-route-exact.json"
ROUTE_H = 7
GROUPS_REL = "analysis/nessie-route-groups.json"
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
                    f' <span class="muted">{_esc(P["paren"].format(x=P["of_orders"].format(n=tot)))}</span></li>')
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


def lang_prose(P, lang):
    """One language's strings: the top level for Cantonese (its worked-PC strings are the ranking page's card), the
    `intl` entry otherwise. Every language must carry the same keys, so a page cannot fall back to another language."""
    if lang == "zh-HK":
        L = {k: v for k, v in P.items() if k not in ("intl", "lang_names", "index_card")}
        L["card"] = {**T.load_prose()["card"], **P.get("card", {})}
    else:
        L = dict(P["intl"][lang])
    return L


def load_route(repo=T.REPO):
    """The exact Tetris-PC route counts; stale (a hashed source changed since the run) is a build error."""
    with open(os.path.join(repo, ROUTE_REL), encoding="utf-8") as f:
        rt = json.load(f)
    _need(rt.get("schema") == "nessie-route/1" and rt.get("no180") is True and rt.get("report_eligible") is False,
          f"{ROUTE_REL}: not a no-180 nessie-route/1 marked report_eligible: false")
    for rel, md5 in rt["md5"].items():
        with open(os.path.join(repo, rel), "rb") as f:
            _need(hashlib.md5(schedule_free(f.read()) if rel.startswith(".github/workflows/") else f.read()).hexdigest() == md5, f"{ROUTE_REL}: stale, {rel} changed since the run")
    return rt


def route_figs(d, rt):
    """Per picked ending (class, route7 per-mille string, streams, taken) and the two weighted figures: over every
    bag-2 order (an order building no ending counts 0) and over the orders that build one. Refuses an artefact whose
    rows are not the ending's residue, or that misses an ending the decision list picks."""
    by = {e["class"]: e for e in rt["ends"]}
    rows = {e["i"]: ",".join(map(str, e["rows"])) for e in d["ends"]}
    out, num = [], 0
    for i, n in d["part"].items():
        if i == "None" or not n:
            continue
        r = by.get(int(i))
        _need(r is not None, f"{ROUTE_REL}: no counts for picked ending {i}")
        _need(r["rows"] == rows[int(i)] and r["streams"] == T.BAG * 2520 and r["disagree"] == 0
              and r["route7"] <= r["tsd7"] <= r["pc7"] <= r["streams"], f"{ROUTE_REL}: ending {i} does not hold together")
        out.append((int(i), _pct(r["route7"], r["streams"]), r, n))
        num += n * r["route7"]
    den = T.BAG * 2520
    built = T.BAG - d["part"].get("None", 0)
    return sorted(out), _pct(num, T.BAG * den), _pct(num, built * den)


def route_marks(plan):
    """1-based steps of the full TSD and of the Tetris in an example plan."""
    tsd = [n for n, st in enumerate(plan, 1) if st[4]]
    quad = [n for n, st in enumerate(plan, 1) if st[3] == 4]
    _need(len(tsd) >= 1 and len(quad) >= 1, "a route example without its TSD or Tetris")
    return tsd[0], quad[0]


def route_lines(d, rt, L):
    ends, alls, built = route_figs(d, rt)
    return ([L["rt_head"].format(all=alls, built=built)]
            + [L["rt_line"].format(name=L["end_name"].format(i=i), p=p, n=n) for i, p, _r, n in ends])


def route_frames(rows, plan, L, C):
    """The worked route as frames for the player: each a board (ROUTE_H strings bottom first, one letter or "." per cell,
    "G" the residue), the full rows to flash, and a caption. Simulated from the residue: a step's cells are on the board
    as it stands (the solver's frame), full rows flash on the placement frame and are gone on the next."""
    board = [["G" if r >> x & 1 else "." for x in range(10)] for r in rows]
    board += [["."] * 10 for _ in range(ROUTE_H - len(board))]
    snap = lambda: ["".join(r) for r in board] + ["." * 10] * (ROUTE_H - len(board))
    frames = [{"b": snap(), "f": [], "c": L["rt_f0"]}]
    for n, st in enumerate(plan, 1):
        p, cells, held, lines, tsd = st
        for c in cells:
            _need(board[c // 10][c % 10] == ".", f"route frame: step {n} on a filled cell")
            board[c // 10][c % 10] = p
        full = [y for y, r in enumerate(board) if "." not in r]
        _need(len(full) == lines, f"route frame: step {n} clears {len(full)}, the plan says {lines}")
        cap = L["rt_fstep"].format(n=n, m=len(plan), p=p, h=C["pcx_hold"] if held else "")
        tags = ([L["rt_ftsd"]] if tsd else []) + ([L["rt_fquad"]] if lines == 4 else [])
        if lines:
            tags.append(L["rt_fclear"].format(n=lines))
        frames.append({"b": snap(), "f": full, "c": " · ".join([cap] + tags), "n": [c for c in cells]})
        board = [r for y, r in enumerate(board) if y not in full]
        if lines:
            frames.append({"b": snap(), "f": [], "c": L["rt_fpc"] if not any(x != "." for r in board for x in r) else cap})
    _need(all(set(r) == {"."} for r in frames[-1]["b"]), "route frame: the board does not end empty")
    return frames


RT_JS = r"""
(()=>{const COL=JSON.parse(document.getElementById('rt-col').textContent),NS='http://www.w3.org/2000/svg',cs=18;
for(const fig of document.querySelectorAll('figure.rt-anim')){
 const F=JSON.parse(fig.dataset.frames),T=JSON.parse(fig.dataset.t),H=F[0].b.length;
 const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','board');svg.setAttribute('width',10*cs);svg.setAttribute('height',H*cs);
 svg.setAttribute('viewBox',`0 0 ${10*cs} ${H*cs}`);const R=[];
 for(let y=0;y<H;y++)for(let x=0;x<10;x++){const r=document.createElementNS(NS,'rect');r.setAttribute('x',x*cs+.5);r.setAttribute('y',(H-1-y)*cs+.5);
  r.setAttribute('width',cs-1);r.setAttribute('height',cs-1);svg.append(r);R.push(r);}
 const cap=document.createElement('figcaption'),bar=document.createElement('div');bar.className='rt-bar';
 const mk=(t,f)=>{const b=document.createElement('button');b.type='button';b.textContent=t;b.onclick=f;bar.append(b);return b;};
 let i=0,tm=null;
 const draw=()=>{const fr=F[i],nw=new Set(fr.n||[]);for(let y=0;y<H;y++)for(let x=0;x<10;x++){const k=fr.b[y][x],r=R[y*10+x];
   r.setAttribute('fill',k==='.'?'var(--grid)':k==='G'?'#8a8f9c':COL[k]);r.setAttribute('opacity',fr.f.includes(y)&&!nw.has(y*10+x)?.55:1);
   r.setAttribute('stroke',nw.has(y*10+x)?'#fff':'none');}
  cap.textContent=fr.c;};
 const stop=()=>{clearTimeout(tm);tm=null;pl.textContent=T.play;};
 const tick=()=>{if(i>=F.length-1){stop();return;}i++;draw();tm=setTimeout(tick,F[i].f.length?900:600);};
 mk(T.prev,()=>{stop();i=Math.max(0,i-1);draw();});
 const pl=mk(T.play,()=>{if(tm){stop();return;}if(i>=F.length-1)i=0;draw();pl.textContent=T.pause;tm=setTimeout(tick,600);});
 mk(T.next,()=>{stop();i=Math.min(F.length-1,i+1);draw();});
 fig.append(svg,bar,cap);draw();}})();
"""


def route_anim(frames, L):
    t = json.dumps({"play": L["rt_play"], "pause": L["rt_pause"], "prev": L["rt_prev"], "next": L["rt_next"]}, ensure_ascii=False)
    f = json.dumps(frames, ensure_ascii=False, separators=(",", ":"))
    return f'<figure class="rt-anim" data-frames="{_esc(f)}" data-t="{_esc(t)}"></figure>'


def load_groups(repo=T.REPO):
    """The sampled per-group counts; stale is a build error."""
    with open(os.path.join(repo, GROUPS_REL), encoding="utf-8") as f:
        gr = json.load(f)
    _need(gr.get("schema") == "nessie-route-groups/1" and gr.get("no180") is True and gr.get("report_eligible") is False,
          f"{GROUPS_REL}: not a no-180 nessie-route-groups/1 marked report_eligible: false")
    for rel, md5 in gr["md5"].items():
        with open(os.path.join(repo, rel), "rb") as f:
            _need(hashlib.md5(schedule_free(f.read()) if rel.startswith(".github/workflows/") else f.read()).hexdigest() == md5, f"{GROUPS_REL}: stale, {rel} changed since the run")
    return gr


def slot_cells(rows):
    """The ending's own TSD slot: the four empty cells of its bottom two rows."""
    c = sorted(y * 10 + x for y in (0, 1) for x in range(10) if not rows[y] >> x & 1)
    _need(len(c) == 4, f"the ending's bottom two rows hold {len(c)} empty cells, not a TSD slot")
    return c


def _wilson_pm(k, n, z=1.96):
    """Wilson score 95% interval for k of n, per mille, the low end floored and the high end ceiled."""
    p = k / n
    dd = 1 + z * z / n
    c = (p + z * z / (2 * n)) / dd
    h = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / dd
    return int(max(0.0, c - h) * 1000), -int(-min(1.0, c + h) * 1000 // 1)


def group_lines(d, gr, L):
    """Per picked ending: (class, heading line, [(group line, example group record)]). The artefact's groups are merged
    by what a player sees: the TSD in the ending's own slot or another, the lines cleared before it, the Tetris column;
    a merged group's count is the streams reaching ANY member (re-counted from the per-stream lists), its example the
    most frequent member's. Refuses an ending the decision list picks that the artefact lacks, rows that are not the
    ending's, or counts that do not hold together."""
    by = {e["class"]: e for e in gr["ends"]}
    rows = {e["i"]: e["rows"] for e in d["ends"]}
    out = []
    for i, _n in sorted(((int(k), v) for k, v in d["part"].items() if k != "None" and v)):
        e = by.get(i)
        _need(e is not None and e["rows"] == ",".join(map(str, rows[i])), f"{GROUPS_REL}: ending {i} missing or on another board")
        _need(e["route7"] == sum(1 for s in e["streams"] if s[2]) and len(e["streams"]) == e["sample"], f"{GROUPS_REL}: ending {i} counts")
        slot = slot_cells(rows[i])
        vis = lambda t, cl, q: (sorted(t) == slot, cl, q)
        merged = {}
        for g in e["groups"]:
            k = sum(1 for s in e["streams"] if [g["tsd"], g["cleared_before"], g["tetris_col"]] in s[2])
            _need(k == g["streams"], f"{GROUPS_REL}: ending {i} group count {g['streams']} is not its streams' {k}")
            merged.setdefault(vis(g["tsd"], g["cleared_before"], g["tetris_col"]), []).append(g)
        rowsout = []
        for key, gs in merged.items():
            k = sum(1 for s in e["streams"] if any(vis(*x) == key for x in s[2]))
            rowsout.append((-k, key, max(gs, key=lambda g: g["streams"]), k))
        rowsout.sort(key=lambda r: (r[0], r[1]))
        name = L["end_name"].format(i=i)
        head = L["rt_g_end"].format(name=name, n=e["sample"], k=e["route7"])
        gl = []
        for _k, (own, cl, q), g, k in rowsout:
            tsd = (L["rt_g_slot"] if own else L["rt_g_other"]) if cl == 0 else \
                (L["rt_g_slot_after"] if own else L["rt_g_other_after"]).format(k=cl)
            lo, hi = _wilson_pm(k, e["sample"])
            pk = _pct(k, e["sample"])
            gl.append((L["rt_g_line"].format(tsd=tsd, col=q + 1, p="<0.1%" if k and pk == "0.0%" else pk, lo=f"{lo / 10:.1f}%",
                                            hi=f"{hi / 10:.1f}%"), g))
        out.append((i, head, gl))
    return out


def groups_html(d, gr, L, C):
    parts = [f'<h3 id="tetris-pc-groups"><a class="self" href="#tetris-pc-groups">{_esc(L["rt_g_h"])}</a></h3>',
             f'<p class="sm">{_esc(L["rt_g_intro"].format(n=gr["ends"][0]["sample"]))}</p>']
    rows = {e["i"]: e["rows"] for e in d["ends"]}
    for i, head, gl in group_lines(d, gr, L):
        parts.append(f'<h4>{_esc(head)}</h4>')
        for j, (line, g) in enumerate(gl):
            ex = g["example"]
            anim = route_anim(route_frames(rows[i], ex["plan"], L, C), L)
            parts.append(f'<details class="pcx" id="tetris-pc-g{i}-{j + 1}"><summary>{_esc(line)}</summary><div class="pcxb">'
                         f'<p class="muted sm">{_esc(L["rt_g_ex"].format(b3=ex["b3"], b4=ex["b4p"]))}</p>{anim}</div></details>')
    return "".join(parts)


def route_html(d, rt, L, C, gr=None):
    ends, _a, _b = route_figs(d, rt)
    ls = route_lines(d, rt, L)
    link = f'<a href="mountainous2.html#video-route" hreflang="zh-HK">{_esc(L["rt_link"])}</a>'
    figs = []
    for i, _p, r, _n in ends:
        ex = r["example"]
        deal = ex["b3"] + ex["b4p"]
        plan = [[st[0], st[1], st[2]] for st in ex["plan"]]
        rows = [int(x) for x in r["rows"].split(",")]
        name = L["end_name"].format(i=i)
        fig = OP.pcx_block(rows, "", deal, {"h": ROUTE_H, "plan": plan}, L["rt_ex_title"].format(name=name),
                           L["rt_ex_deal"].format(d=deal), C)
        tsd, quad = route_marks(ex["plan"])
        anim = route_anim(route_frames(rows, ex["plan"], L, C), L)
        figs.append(f'<details class="pcx" id="tetris-pc-end{i}"{" open" if not figs else ""}><summary>'
                    f'{_esc(L["rt_ex"].format(b3=ex["b3"], b4=ex["b4p"]))} · {_esc(name)}</summary><div class="pcxb">{anim}{fig}'
                    f'<p class="muted sm">{_esc(L["rt_marks"].format(tsd=tsd, quad=quad))}</p></div></details>')
    return (f'<section id="tetris-pc"><h2><a class="self" href="#tetris-pc">{_esc(L["h_route"])}</a></h2>'
            f'<p>{_esc(L["rt_intro"]).format(link=link)}</p><p><b>{_esc(ls[0])}</b></p>'
            f'<ul class="sm">{"".join(f"<li>{_esc(x)}</li>" for x in ls[1:])}</ul>'
            f'<p class="muted sm">{_esc(L["rt_caveat"])}</p>{"".join(figs)}'
            f'{groups_html(d, gr, L, C) if gr else ""}<script type="application/json" id="rt-col">{json.dumps(OP.COL)}</script><script>{RT_JS}</script></section>')


def summary_lines(d, L):
    """The summary's sentences, in order; `audit` requires each on the page."""
    built, pb, pc = headline(d)
    out = [L["setup"].format(k=d["held"], m=d["mirror"], k2={"S": "Z", "Z": "S"}[d["held"]]),
           L["summary"].format(b=built, pb=pb, pc=pc)]
    for e in d["ends"]:
        n = d["part"].get(str(e["i"]), 0)
        name = L["end_name"].format(i=e["i"])
        p = _pct(e["p5"], T.BAG)
        out.append(L["end_line"].format(name=name, p=p, n=n) if n else L["end_unused"].format(name=name, p=p))
    return out


def summary_html(d, L):
    ls = summary_lines(d, L)
    ends = "".join(f"<li>{_esc(x)}</li>" for x in ls[2:])
    return (f'<section class="summary" id="summary"><h2>{_esc(L["h_summary"])}</h2>'
            f'<p>{_esc(ls[0])}</p><p><b>{_esc(ls[1])}</b></p><ul class="sm">{ends}</ul></section>')


def game_holds(left, deal, plan):
    """Where hold is pressed as the game sees it. The solver's model (`OP.start`) makes a single leftover the current
    piece with an empty hold; in the game that leftover sits IN hold and the bag's first piece is current, so the press
    falls on another piece. Walk the plan in game terms: a piece that is not the current one must be the held one,
    swapped out. Returns None when the two views agree (no leftover)."""
    if len(left) != 1:
        return None
    hold, cur, q = left[0], deal[0], list(deal[1:])
    out = []
    for n, st in enumerate(plan, 1):
        p = st[0]
        if p == cur:
            out.append(False)
        else:
            _need(p == hold, f"step {n}: {p} is neither the current piece {cur} nor the held {hold}")
            hold = cur
            out.append(True)
        cur = q.pop(0) if q else ""
    return out


def pcx3(rows, left, ex, C):
    """The ranking page's folded worked PC (`T.pcx3`) with the hold marks in game terms (`game_holds`)."""
    lf = C["pcx_left"].format(left=left) if left else ""
    if ex["b3"] is None:
        part = f'<p class="muted sm">{_esc(C["pcx_none3"])}</p>'
    else:
        b3 = ex["b3"]
        d = b3["deal"]
        part = OP.pcx_block(rows, left, d, b3, C["pcx_b3"], lf + C["pcx_deal3"].format(d=d), C,
                            holds=game_holds(left, d, b3["plan"]))
    return (f'<details class="pcx" data-line="{_esc(ex["line"])}"><summary>{_esc(C["pcx"])}</summary>'
            f'<p class="muted sm">{_esc(C["pcx_note"])}</p><div class="pcxb">{part}</div></details>')


def end_html(e, d, C, P, rt=None):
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
    pcx = pcx3(e["rows"], e["left"], e["pcx"], C) if e["pcx"] else f'<p class="muted sm">{_esc(P["no_pcx"])}</p>'
    return (f'<section class="end" id="end{e["i"]}"><h3>{_esc(P["end_name"].format(i=e["i"]))} · '
            f'{_esc(P["pc_rate"].format(p=_pct(e["p5"], T.BAG)))}</h3>'
            f'<div class="figs"><figure>{tiling}<figcaption>{_esc(P["cap_tiling"])}</figcaption></figure>'
            f'<figure>{steps}<figcaption>{_esc(P["cap_steps"])}</figcaption></figure></div>'
            f'<p class="sm">{_esc(P["seq"])}{seq} · {_esc(left)}</p>'
            f'<p class="sm">{_esc(P["built_by"])}{_esc(sd)}</p><p class="sm">{_esc(who)}</p>{route_end(e, d, rt, P)}{pcx}</section>')


def route_end(e, d, rt, P):
    if rt is None:
        return ""
    for i, p, _r, _n in route_figs(d, rt)[0]:
        if i == e["i"]:
            return f'<p class="sm"><a href="#tetris-pc-end{i}">{_esc(P["rt_end"].format(p=p))}</a></p>'
    return ""


def _file(lang):
    return next(f for lg, f, _o in LANGS if lg == lang)


def head_meta(lang, L):
    """The international-SEO head: a self canonical, every language as a reciprocal hreflang alternate (absolute URLs)
    plus x-default, and Open Graph / Twitter tags in the page's own language."""
    me = next(x for x in LANGS if x[0] == lang)
    alt = [f'<link rel="alternate" hreflang="{lg}" href="{BASE}{f}">' for lg, f, _o in LANGS]
    alt.append(f'<link rel="alternate" hreflang="x-default" href="{BASE}{_file(X_DEFAULT)}">')
    og = [f'<meta property="og:type" content="article">', f'<meta property="og:title" content="{_esc(L["og_title"])}">',
          f'<meta property="og:description" content="{_esc(L["desc"])}">', f'<meta property="og:url" content="{BASE}{me[1]}">',
          f'<meta property="og:locale" content="{me[2]}">']
    og += [f'<meta property="og:locale:alternate" content="{o}">' for lg, _f, o in LANGS if lg != lang]
    og.append('<meta name="twitter:card" content="summary">')
    return [f'<link rel="canonical" href="{BASE}{me[1]}">'] + alt + og


def switcher(lang, L, names):
    """Each language named in itself, with lang and hreflang on its link; the current page is marked, not linked."""
    out = []
    for lg, f, _o in LANGS:
        if lg == lang:
            out.append(f'<span aria-current="page" lang="{lg}">{_esc(names[lg])}</span>')
        else:
            out.append(f'<a href="{f}" hreflang="{lg}" lang="{lg}">{_esc(names[lg])}</a>')
    return f'<nav class="langs sm" aria-label="{_esc(L["switch"])}">{" · ".join(out)}</nav>'


def render(art, cat, od, bd, pcx, P=None, lang="zh-HK", rt=None, gr=None):
    P = P or load_prose()
    rt = rt or load_route()
    gr = gr or load_groups()
    L = lang_prose(P, lang)
    C = L["card"]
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
    rest = "".join(end_html(e, d, C, L, rt) for e in d["ends"])
    back_lang = "" if lang == "zh-HK" else ' hreflang="zh-HK"'
    return "\n".join([
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{_esc(L['title'])}</title>", f'<meta name="description" content="{_esc(L["desc"])}">',
        *head_meta(lang, L),
        "<style>", css, N_CSS.strip("\n"), "</style></head><body><main>",
        f'<nav class="sm"><a href="index.html"{back_lang}>{_esc(L["back"])}</a> · '
        f'<a href="{T.OVERVIEW}#c{BOARD}"{back_lang}>{_esc(L["to_card"])}</a></nav>',
        switcher(lang, L, P["lang_names"]),
        f'<div class="eyebrow">{_esc(L["eyebrow"])}</div>', f"<h1>{_esc(L['title'])}</h1>",
        "".join(f'<p class="quar">{_esc(s)}</p>' for s in L["page_sentences"]),
        summary_html(d, L),
        f'<h2>{_esc(L["h_b1"])}</h2>',
        f'<div class="figs"><figure>{b1steps}<figcaption>{_esc(L["cap_b1"].format(name=name, b=BOARD))}</figcaption></figure>'
        f'<figure>{mir}<figcaption>{_esc(L["cap_mirror"].format(b=MIRROR))}</figcaption></figure></div>',
        f'<p>{_esc(L["b1_note"].format(k=d["held"]))}</p>',
        f'<h2>{_esc(L["h_b2"])}</h2><p>{_esc(L["b2_note"])}</p>', plan_html(d, L),
        f'<p class="muted sm">{_esc(L["plan_note"])}</p>',
        f'<h2>{_esc(L["h_ends"])}</h2><p>{_esc(L["ends_note"])}</p>', rest,
        route_html(d, rt, L, C, gr),
        f'<script type="application/json" id="{DATA_ID}">{blob}</script>',
        "</main></body></html>"]) + "\n"


N_CSS = """
.rt-anim{margin:0 0 10px}.rt-bar{display:flex;gap:6px;margin:6px 0}.rt-bar button{font:inherit;padding:4px 12px;border-radius:6px;border:1px solid #8886;background:transparent;color:inherit}
#tetris-pc a.self{color:inherit;text-decoration:none}#tetris-pc a.self::after{content:" #";opacity:.35}
.figs{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-end}
.figs figure{margin:0}
.figs figcaption{font-size:.8rem;max-width:260px}
.plan li{margin:.25em 0}
.end{border-top:1px solid var(--grid);margin-top:1.2em;padding-top:.4em}
.sm{font-size:.85rem}
.summary{border:1px solid var(--grid);border-radius:6px;padding:.2em .9em;margin:1em 0}
.langs [aria-current]{font-weight:600}
:root:lang(ja){--sans:system-ui,-apple-system,"Segoe UI","Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP","Yu Gothic",Meiryo,sans-serif}
:root:lang(en){--sans:system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,"Noto Sans JP",sans-serif}
"""

ISLAND_RE = re.compile(r'<script type="application/json" id="' + DATA_ID + r'">(.*?)</script>', re.S)
# Cantonese-only characters: none may reach the Japanese page.
CANTONESE = set("嘅喺咗唔冇啲佢嗰係噉㗎嚟")
# The only CJK text the English page may carry: the opener's own name and the other languages' self-names.
EN_ALLOWED_CJK = ("ネッシー砲", "中文（粵語）", "日本語")
CJK_RE = re.compile(r"[　-ヿ㐀-鿿＀-￯]")


def _text(page):
    """Visible text: no style, script or tags."""
    body = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S)
    return re.sub(r"<[^>]+>", " ", body)


def audit_head(page, lang, L):
    bad = []
    me = next(x for x in LANGS if x[0] == lang)
    if not page.startswith(f'<!doctype html><html lang="{lang}">'):
        bad.append(f"{lang}: html lang is not {lang}")
    alts = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', page))
    want = {lg: BASE + f for lg, f, _o in LANGS}
    want["x-default"] = BASE + _file(X_DEFAULT)
    if alts != want:
        bad.append(f"{lang}: hreflang alternates are not the reciprocal set with x-default")
    if re.findall(r'<link rel="canonical" href="([^"]+)">', page) != [BASE + me[1]]:
        bad.append(f"{lang}: no single self canonical")
    if f'<meta property="og:locale" content="{me[2]}">' not in page:
        bad.append(f"{lang}: og:locale is not {me[2]}")
    if f'<meta property="og:url" content="{BASE}{me[1]}">' not in page:
        bad.append(f"{lang}: og:url is not the page")
    if sorted(re.findall(r'og:locale:alternate" content="([^"]+)"', page)) != sorted(o for lg, _f, o in LANGS if lg != lang):
        bad.append(f"{lang}: og:locale:alternate is not the other two")
    exact = {"title": f"<title>{_esc(L['title'])}</title>",
             "desc": f'<meta name="description" content="{_esc(L["desc"])}">',
             "og_title": f'<meta property="og:title" content="{_esc(L["og_title"])}">'}
    for k, tag in exact.items():
        if page.count(tag) != 1:
            bad.append(f"{lang}: {k} not in its own language")
    sw = re.search(r'<nav class="langs[^"]*"[^>]*>(.*?)</nav>', page, re.S)
    if not sw:
        bad.append(f"{lang}: no language switcher")
    else:
        links = dict((h, f) for f, h in re.findall(r'<a href="([^"]+)" hreflang="([^"]+)" lang="\2">', sw.group(1)))
        if links != {lg: f for lg, f, _o in LANGS if lg != lang} or f'<span aria-current="page" lang="{lang}">' not in sw.group(1):
            bad.append(f"{lang}: the switcher does not link the other two and mark this page")
    return bad


def audit_lang(page, lang):
    t = _text(page)
    if lang == "zh-HK":
        return ["zh-HK: simplified glyph"] if any(c in SIMPLIFIED for c in t) else []
    if lang == "ja":
        return ["ja: Cantonese text on the Japanese page"] if any(c in CANTONESE for c in t) else []
    for a in EN_ALLOWED_CJK:
        t = t.replace(a, "")
    hit = CJK_RE.search(t)
    return [f"en: CJK text on the English page: {t[max(0, hit.start() - 10):hit.end() + 10]!r}"] if hit else []


def audit(page, art, cat, od, bd, pcx, P=None, lang="zh-HK", rt=None, gr=None):
    P = P or load_prose()
    rt = rt or load_route()
    gr = gr or load_groups()
    L = lang_prose(P, lang)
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
        if _esc(L["pc_rate"].format(p=_pct(e["p5"], T.BAG))) not in page:
            bad.append(f"class {e['i']}: its PC rate is not printed")
    for x in summary_lines(want, L):
        if _esc(x) not in page:
            bad.append(f"{lang} summary sentence missing: {x[:24]}")
    if 'id="tetris-pc"' not in page:
        bad.append("no Tetris-PC route section")
    try:
        for x in route_lines(want, rt, L):
            if _esc(x) not in page:
                bad.append(f"{lang} route figure missing: {x[:24]}")
        for i, p, r, _n in route_figs(want, rt)[0]:
            if f'id="tetris-pc-end{i}"' not in page or _esc(L["rt_end"].format(p=p)) not in page:
                bad.append(f"class {i}: its route example or route rate is not on the page")
            _p, rb = OP.replay([int(x) for x in r["rows"].split(",")], "", r["example"]["b3"] + r["example"]["b4p"],
                               ROUTE_H, [st[:3] for st in r["example"]["plan"]])
            if rb:
                bad.append(f"class {i}: the route example does not replay: {rb[0]}")
            route_marks(r["example"]["plan"])
            want_f = route_anim(route_frames([int(x) for x in r["rows"].split(",")], r["example"]["plan"], L, L["card"]), L)
            if want_f not in page:
                bad.append(f"class {i}: its route animation is not the simulated frames")
    except SystemExit as e:
        bad.append(str(e))
    try:
        rows = {e["i"]: e["rows"] for e in want["ends"]}
        for i, head, gl in group_lines(want, gr, L):
            if _esc(head) not in page:
                bad.append(f"class {i}: its group heading is missing")
            for j, (line, g) in enumerate(gl):
                if _esc(line) not in page or f'id="tetris-pc-g{i}-{j + 1}"' not in page:
                    bad.append(f"class {i}: group line {j + 1} missing")
                ex = g["example"]
                _p, rb = OP.replay(rows[i], "", ex["b3"] + ex["b4p"], ROUTE_H, [st[:3] for st in ex["plan"]])
                if rb:
                    bad.append(f"class {i} group {j + 1}: its example does not replay: {rb[0]}")
                tsd = [st for st in ex["plan"] if st[4]]
                quad = [st for st in ex["plan"] if st[3] == 4]
                if not tsd or sorted(tsd[0][1]) != sorted(g["tsd"]) or not quad or quad[0][1][0] % 10 != g["tetris_col"]:
                    bad.append(f"class {i} group {j + 1}: its example is not that group")
                if route_anim(route_frames(rows[i], ex["plan"], L, L["card"]), L) not in page:
                    bad.append(f"class {i} group {j + 1}: its animation is not the simulated frames")
    except SystemExit as e:
        bad.append(str(e))
    if _esc(L["rt_caveat"]) not in page:
        bad.append(f"{lang} route caveat missing")
    if f'href="{T.OVERVIEW}#c{BOARD}"' not in page:
        bad.append("no link to the ranking card")
    for s in L["page_sentences"]:
        if _esc(s) not in page:
            bad.append(f"quarantine sentence missing: {s[:16]}")
    bad += audit_head(page, lang, L) + audit_lang(page, lang)
    if re.search(r"data-claim|✓|innerHTML|outerHTML|insertAdjacentHTML|document\.write", page):
        bad.append("a badge, claim or markup sink")
    return bad


def check_keys(P):
    """Every language carries the same keys, so no string falls back to another language."""
    zh = set(lang_prose(P, "zh-HK"))
    for lg in ("en", "ja"):
        L = lang_prose(P, lg)
        _need(set(L) == zh, f"{lg} keys differ from zh-HK: {sorted(set(L) ^ zh)}")
        _need(set(L["card"]) >= {"pcx", "pcx_note", "pcx_left", "pcx_none3", "pcx_b3", "pcx_deal3", "pcx_step_cost",
                                 "pcx_hold", "pcx_total", "pcx_not_exact"}, f"{lg}: worked-PC strings missing")
        _need(set(L["bk"]) == set(BUDGETS), f"{lg}: soft-drop budget names")
    _need(set(P["lang_names"]) == {lg for lg, _f, _o in LANGS}, "lang_names does not name every language")


def render_all(repo=T.REPO):
    ins = load_inputs(repo)
    P = load_prose()
    check_keys(P)
    out = {}
    for lg, f, _o in LANGS:
        page = render(*ins, P, lg)
        bad = audit(page, *ins, P, lg)
        _need(not bad, "; ".join(bad[:5]))
        out[f] = page
    return out


def site_card(prose=None):
    P = prose or load_prose()
    return {"href": PAGE, "cases": None, "unit": "", "kicker": P["index_card"]["kicker"],
            "title": P["title"], "blurb": P["index_card"]["blurb"]}


def selftest():
    ins = load_inputs()
    P = load_prose()
    check_keys(P)
    pages = {lg: render(*ins, P, lg) for lg, _f, _o in LANGS}
    for lg, page in pages.items():
        bad = audit(page, *ins, P, lg)
        _need(not bad, f"clean {lg} page fails its audit: " + "; ".join(bad[:3]))
    page = pages["zh-HK"]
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
    en, ja = pages["en"], pages["ja"]
    Len, Lja = lang_prose(P, "en"), lang_prose(P, "ja")
    ja1 = _esc(summary_lines(d, Lja)[1])
    mutants = {
        "a build moved a cell": ("zh-HK", with_island(move_cell)),
        "a plan count changed": ("zh-HK", with_island(plan_count)),
        "a PC rate deleted": ("zh-HK", page.replace(rate0, "", 1)),
        "the ranking link dropped": ("zh-HK", page.replace(f'href="{T.OVERVIEW}#c{BOARD}"', 'href="#"', 1)),
        "quarantine sentence deleted": ("zh-HK", page.replace(P["page_sentences"][0], "", 1)),
        "a markup sink": ("zh-HK", page.replace("</main>", '<i onclick="x.innerHTML=1"></i></main>', 1)),
        "a simplified glyph": ("zh-HK", page.replace(_esc(P["b2_note"]), _esc(P["b2_note"]) + "这", 1)),
        "a section dropped": ("zh-HK", page.replace(f'id="end{d["ends"][-1]["i"]}"', 'id="gone"', 1)),
        "an English quarantine sentence deleted": ("en", en.replace(_esc(Len["page_sentences"][0]), "", 1)),
        "the Japanese headline figure changed": ("ja", ja.replace(ja1, ja1.replace("%", "0%"), 1)),
        "the English page says html lang zh-HK": ("en", en.replace('<html lang="en">', '<html lang="zh-HK">', 1)),
        "a hreflang alternate dropped": ("ja", re.sub(r'<link rel="alternate" hreflang="en"[^>]*>', "", ja, count=1)),
        "x-default dropped": ("zh-HK", re.sub(r'<link rel="alternate" hreflang="x-default"[^>]*>', "", page, count=1)),
        "a relative hreflang URL": ("en", en.replace(f'hreflang="ja" href="{BASE}', 'hreflang="ja" href="', 1)),
        "the canonical points at another language": ("ja", ja.replace(f'rel="canonical" href="{BASE}{_file("ja")}"',
                                                                       f'rel="canonical" href="{BASE}{_file("en")}"', 1)),
        "og:locale wrong": ("en", en.replace('og:locale" content="en_US"', 'og:locale" content="zh_HK"', 1)),
        "the English title left in Cantonese": ("en", en.replace(f"<title>{_esc(Len['title'])}</title>", f"<title>{_esc(P['title'])}</title>", 1)),
        "the switcher loses its link to 中文": ("en", en.replace(f'<a href="{PAGE}" hreflang="zh-HK" lang="zh-HK">', '<a href="#">', 1)),
        "Cantonese leaked into the English page": ("en", en.replace(_esc(Len["b2_note"]), _esc(Len["b2_note"]) + "睇", 1)),
        "a Cantonese character on the Japanese page": ("ja", ja.replace(_esc(Lja["b2_note"]), _esc(Lja["b2_note"]) + "嘅", 1)),
        "full-width brackets on the English page": ("en", en.replace(_esc(Len["paren"].format(x=Len["of_orders"].format(n=d["plan"]["steps"][0][2]))),
                                                                       "（" + _esc(Len["of_orders"].format(n=d["plan"]["steps"][0][2])) + "）", 1)),
    }
    out = []
    for name, (lg, mm) in mutants.items():
        out.append((name, mm != pages[lg] and bool(audit(mm, *ins, P, lg))))
    out.append(("the steps reordered in the artefact", bool(audit(page, art, cat, od2, bd, pcx, P))))
    rt = load_route()
    rt2 = json.loads(json.dumps(rt))
    rt2["ends"][0]["route7"] += 2520 * 60  # the printed rate moves by at least 0.1 %
    out.append(("a route count changed in the artefact", bool(audit(page, *ins, P, "zh-HK", rt2))))
    rt3 = json.loads(json.dumps(rt))
    rt3["ends"][0]["rows"] = rt3["ends"][1]["rows"]
    out.append(("a route count on another ending's board", bool(audit(page, *ins, P, "zh-HK", rt3))))
    rt4 = json.loads(json.dumps(rt))
    rt4["ends"][0]["example"]["plan"][0][1] = [c + 1 for c in rt4["ends"][0]["example"]["plan"][0][1]]
    out.append(("a route example cell moved", bool(audit(page, *ins, P, "zh-HK", rt4))))
    am = re.search(r'data-frames="([^"]*)"', page).group(1)
    out.append(("a route animation frame changed", bool(audit(page.replace(am, am.replace("G", "Z", 1), 1), *ins, P))))
    gr = load_groups()
    gr2 = json.loads(json.dumps(gr))
    gr2["ends"][0]["groups"][0]["streams"] += 1
    out.append(("a group count changed in the artefact", bool(audit(page, *ins, P, "zh-HK", None, gr2))))
    gr3 = json.loads(json.dumps(gr))
    gr3["ends"][0]["groups"][0]["example"]["plan"][0][1] = [c + 1 for c in gr3["ends"][0]["groups"][0]["example"]["plan"][0][1]]
    out.append(("a group example cell moved", bool(audit(page, *ins, P, "zh-HK", None, gr3))))
    out.append(("the route caveat deleted", bool(audit(page.replace(_esc(P["rt_caveat"]), "", 1), *ins, P))))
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
