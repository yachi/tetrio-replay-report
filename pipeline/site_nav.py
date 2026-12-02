"""Site-wide navigation, added to every published page as the last render step.

`bin/build-docs` renders every page first, then hands each one to `apply` with a `Context` naming
every page the site publishes. `apply` adds one `<header id="site-nav">` at the top of the body:

* a breadcrumb: 戰報首頁 / the page's index section / its family's overview (on a family sub-page);
* a 目錄 menu (`<details>`, no script needed to open it) with the index's sections and, filled at
  run time from the page's own `<h2>`s, a 本頁目錄 jump list (not on reports, which have their tier
  nav, nor on pages with fewer than three `<h2>`);
* where the page belongs to a run of siblings (nights, replays, the opener and technique cards), a
  上一個 / 下一個 pair and a `<select>` of every sibling;
* the pages of its family (same prefix) as a row of pills, and a night's report <-> replay link.

It also adds a floating ↑ button and points the pages' own 「← 全部戰報」 links at the section
they belong to. Nothing else in a page changes, and the page's text outside the header and the
button is untouched (`--selftest` checks both). Page audits run inside each renderer before this
step, so they see the page without the header.
"""

from __future__ import annotations

import html
import re
import sys
from dataclasses import dataclass, field

SECTIONS = (
    ("reports", "戰報"),
    ("replays", "逐局重播"),
    ("openers", "定式路線"),
    ("midgame", "中盤手法"),
    ("games", "其他遊戲"),
    ("tools", "工具"),
)
SECTION_LABEL = dict(SECTIONS)
UNPROVED = "（未經證明）"
PRACTICE = "practice-cutcopy.html"
PRACTICE_PARENT = "cutcopy.html"


@dataclass
class Context:
    """What the whole site publishes, in index order. Lists hold (href, label)."""
    reports: list = field(default_factory=list)      # (href, date) newest first
    replays: list = field(default_factory=list)      # (href, date) newest first
    openers: list = field(default_factory=list)      # index cards of 定式路線
    techniques: list = field(default_factory=list)   # index cards of 中盤手法
    tools: list = field(default_factory=list)        # (href, label)
    prefixes: dict = field(default_factory=dict)     # prefix -> section id
    titles: dict = field(default_factory=dict)       # href -> page title


def title_of(page):
    m = re.search(r"<title>(.*?)</title>", page, re.S)
    t = html.unescape(m.group(1)).strip() if m else ""
    return t.replace(UNPROVED, "").strip()


def _family(name, ctx):
    """(prefix, section) of the longest prefix that names this page, or (None, None)."""
    best = None
    for p in ctx.prefixes:
        if name.startswith(p) and (best is None or len(p) > len(best)):
            best = p
    return (best, ctx.prefixes[best]) if best else (None, None)


def classify(name, ctx):
    """(section, run, family) for a page: `run` is the sibling list the page steps through (or
    None) and `family` the hrefs sharing its prefix, overview first."""
    rep = [h for h, _ in ctx.reports]
    if name in rep:
        return "reports", ctx.reports, []
    if name.endswith("-replay.html"):
        return "replays", ctx.replays, []
    if name in [h for h, _ in ctx.tools]:
        return "tools", ctx.tools, []
    if name == PRACTICE:
        name_for_family = PRACTICE_PARENT
    else:
        name_for_family = name
    prefix, sec = _family(name_for_family, ctx)
    if prefix is None:
        return None, None, []
    run = ctx.openers if sec == "openers" else ctx.techniques
    fam = sorted((h for h in ctx.titles if h.startswith(prefix) and not h.endswith("-replay.html")
                  and _family(h, ctx)[0] == prefix), key=lambda h: (h != _overview(prefix, run), h))
    return sec, run, fam


def _overview(prefix, run):
    for h, _ in run:
        if h.startswith(prefix):
            return h
    return None


def _overview_of(name, run):
    """The card in `run` this page belongs to (its family overview)."""
    hits = [h for h, _ in run if name == h or name.startswith(h[:-len(".html")])]
    if name == PRACTICE:
        hits = [h for h, _ in run if h == PRACTICE_PARENT]
    return max(hits, key=len) if hits else None


_BREAKS = " ：:，,（()）・·/—-"


def _short(title, overview_title):
    """A family pill's label: the page title less what it shares with the overview's."""
    n = 0
    while n < min(len(title), len(overview_title)) and title[n] == overview_title[n]:
        n += 1
    if n < len(title) and n < len(overview_title):  # stopped mid-word: back up to a break
        while n and title[n - 1] not in _BREAKS:
            n -= 1
    rest = title[n:].lstrip(" ：:，,・·/") if n >= 2 else title
    for o, c in (("（", "）"), ("(", ")")):
        while rest.endswith(c) and rest.count(c) > rest.count(o):
            rest = rest[:-1]
        if rest.startswith(o) and rest.endswith(c) and rest.count(o) == 1:
            rest = rest[1:-1]
    rest = rest.strip() or title
    return rest if len(rest) <= 16 else rest[:15] + "…"


def _a(href, text, cls=None, cur=False):
    c = f' class="{cls}"' if cls else ""
    a = ' aria-current="page"' if cur else ""
    return f'<a href="{html.escape(href)}"{c}{a}>{html.escape(text)}</a>'


STYLE = """<style id="sn-style">
#site-nav{--sn-bg:#f6f7f9;--sn-fg:#1f2328;--sn-mut:#59636e;--sn-bd:#d0d7de;--sn-ac:#0969da;
 font:13px/1.4 system-ui,-apple-system,"PingFang HK","Noto Sans HK",sans-serif;background:var(--sn-bg);
 color:var(--sn-fg);border-bottom:1px solid var(--sn-bd);padding:4px 12px;margin:0 0 6px;box-sizing:border-box;
 max-width:100%;overflow-wrap:anywhere;position:relative;z-index:100}
@media (prefers-color-scheme:dark){#site-nav{--sn-bg:#161b22;--sn-fg:#e6edf3;--sn-mut:#9198a1;--sn-bd:#30363d;--sn-ac:#4493f8}}
#site-nav a{color:var(--sn-ac);text-decoration:none}
#site-nav a:hover{text-decoration:underline}
#site-nav .sn-row{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px}
#site-nav .sn-crumb{flex:1 1 auto;min-width:0}
#site-nav .sn-crumb span{color:var(--sn-mut)}
#site-nav details.sn-menu{position:relative}
#site-nav details.sn-menu>summary{cursor:pointer;list-style:none;padding:2px 10px;border:1px solid var(--sn-bd);
 border-radius:14px;color:var(--sn-ac);user-select:none}
#site-nav details.sn-menu>summary::-webkit-details-marker{display:none}
#site-nav .sn-panel{position:absolute;right:0;top:calc(100% + 4px);background:var(--sn-bg);border:1px solid var(--sn-bd);
 border-radius:8px;padding:8px 12px;width:min(300px,calc(100vw - 24px));max-height:70vh;overflow:auto;
 box-shadow:0 6px 18px rgba(0,0,0,.18);z-index:40}
#site-nav .sn-panel b{display:block;color:var(--sn-mut);font-size:12px;margin:6px 0 2px}
#site-nav .sn-panel a{display:block;padding:3px 0}
#site-nav .sn-panel a.sn-sub{padding-left:12px;font-size:13px}
#site-nav .sn-step{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px 8px}
#site-nav details.sn-menu{margin-left:auto}
#site-nav .sn-step select{max-width:min(240px,48vw);font:inherit;color:var(--sn-fg);background:var(--sn-bg);
 border:1px solid var(--sn-bd);border-radius:6px;padding:1px 4px}
#site-nav .sn-off{color:var(--sn-mut)}
#site-nav .sn-pills{display:flex;gap:6px;overflow-x:auto;margin-top:3px;padding-bottom:2px;scrollbar-width:thin}
#site-nav .sn-pills a{flex:0 0 auto;border:1px solid var(--sn-bd);border-radius:14px;padding:1px 10px;font-size:13px}
#site-nav .sn-pills a[aria-current]{background:var(--sn-ac);border-color:var(--sn-ac);color:#fff}
#sn-top{position:fixed;right:14px;bottom:18px;z-index:20;width:42px;height:42px;border-radius:50%;
 border:1px solid #d0d7de;background:#fff;color:#0969da;font-size:20px;line-height:40px;text-align:center;
 box-shadow:0 2px 8px rgba(0,0,0,.2);cursor:pointer;display:none;padding:0}
@media (prefers-color-scheme:dark){#sn-top{background:#161b22;border-color:#30363d;color:#4493f8}}
#sn-top.sn-show{display:block}
#sn-prog{position:fixed;left:0;top:0;height:3px;width:100%;z-index:1000;pointer-events:none;
 background:var(--accent,#0969da);transform:scaleX(0);transform-origin:0 50%;display:none}
@media (prefers-color-scheme:dark){#sn-prog{background:var(--accent,#4493f8)}}
#sn-prog.sn-show{display:block}
nav.scp-top,nav.rpg-top{display:none!important}
details.sn-fold>summary{cursor:pointer;list-style:none;color:var(--accent,#0969da);font-size:.9em;margin:.3em 0}
details.sn-fold>summary::-webkit-details-marker{display:none}
details.sn-fold[open]>summary .sn-more{display:none}
details.sn-fold:not([open])>summary .sn-less{display:none}
@media print{#site-nav,#sn-top,#sn-prog{display:none!important}}
</style>"""

SCRIPT = """<script id="sn-script">(function(){
var nav=document.getElementById('site-nav');if(!nav)return;
var sel=nav.querySelector('select.sn-jump');
if(sel)sel.addEventListener('change',function(){if(sel.value)location.href=sel.value;});
var top=document.getElementById('sn-top');
if(top){var f=function(){top.classList.toggle('sn-show',window.scrollY>600);};
 window.addEventListener('scroll',f,{passive:true});f();
 top.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'});});}
var pb=document.createElement('div');pb.id='sn-prog';pb.setAttribute('aria-hidden','true');
document.body.appendChild(pb);var pq=0;
var pf=function(){pq=0;var r=document.documentElement.scrollHeight-window.innerHeight;
 pb.classList.toggle('sn-show',r>200);if(r>0)pb.style.transform='scaleX('+Math.min(1,Math.max(0,window.scrollY/r))+')';};
var ps=function(){if(!pq){pq=1;requestAnimationFrame(pf);}};
window.addEventListener('scroll',ps,{passive:true});window.addEventListener('resize',ps);
document.addEventListener('toggle',ps,true);pf();
var KEEP=/模擬器|未經證明|信任鏈|證明鏈|claim|✓|示範|唔係 corpus|唔計入/;
[].forEach.call(document.querySelectorAll('.method-note'),function(m){
 var h=location.hash.slice(1),t=null;try{t=h&&document.getElementById(decodeURIComponent(h))}catch(e){}if(t&&m.contains(t))return;
 for(var k=0;k<m.childNodes.length;k++){var c=m.childNodes[k];if(c.nodeType===3&&c.textContent.trim())return;}
 var els=[].filter.call(m.children,function(c){return !/^(SCRIPT|STYLE)$/.test(c.tagName);});
 if(els.length!==m.children.length)return;
 var cut=0;while(cut<els.length&&/^H\\d$/.test(els[cut].tagName))cut++;
 for(var i=cut+1;i<els.length;i++)if(KEEP.test(els[i].textContent||''))cut=i;
 var rest=els.slice(cut+1),n=rest.reduce(function(a,c){return a+(c.textContent||'').length;},0);
 if(n<300)return;
 var d=document.createElement('details');d.className='sn-fold';
 d.innerHTML='<summary><span class="sn-more">睇晒方法說明 ▾</span><span class="sn-less">收埋方法說明 ▴</span></summary>';
 m.insertBefore(d,rest[0]);rest.forEach(function(c){d.appendChild(c);});});
var opened=[];
window.addEventListener('beforeprint',function(){opened=[].filter.call(document.querySelectorAll('details.sn-fold:not([open])'),function(d){d.open=true;return true;});});
window.addEventListener('afterprint',function(){opened.forEach(function(d){d.open=false;});opened=[];});
var toc=nav.querySelector('.sn-toc');if(!toc)return;
var hs=[].filter.call(document.querySelectorAll('h2'),function(h){return !nav.contains(h)&&h.offsetParent!==null});
if(hs.length<3)return;
var b=document.createElement('b');b.textContent='本頁目錄';toc.appendChild(b);
hs.forEach(function(h,i){if(!h.id)h.id='sn-h'+i;var a=document.createElement('a');
 a.href='#'+h.id;a.className='sn-sub';a.textContent=(h.textContent||'').trim().slice(0,40);
 a.addEventListener('click',function(){var d=nav.querySelector('details.sn-menu');if(d)d.open=false;});
 toc.appendChild(a);});
})();</script>"""

TOP_BUTTON = '<button id="sn-top" type="button" aria-label="返去頁頂">↑</button>'


def header(name, ctx):
    """The header's HTML for page `name`, or None for a page that gets none (the index)."""
    if name == "index.html":
        return None
    sec, run, fam = classify(name, ctx)
    if sec is None:
        raise ValueError(f"site_nav: no index section for {name}")
    crumb = [_a("index.html", "戰報首頁"), "<span>›</span>",
             _a(f"index.html#{sec}", SECTION_LABEL[sec])]
    over = _overview_of(name, run) if sec in ("openers", "midgame") else None
    if over and over != name:
        crumb += ["<span>›</span>", _a(over, title_of_ctx(over, ctx))]
    menu = ['<details class="sn-menu"><summary>目錄 ▾</summary><div class="sn-panel">',
            "<b>成個網站</b>", _a("index.html", "戰報首頁")]
    menu += [_a(f"index.html#{sid}", lab) for sid, lab in SECTIONS]
    menu.append('<div class="sn-toc"></div></div></details>' if sec != "reports"
                else "</div></details>")
    step = _step(name, sec, run, ctx) or ""
    rows = [f'<div class="sn-row"><div class="sn-crumb">{" ".join(crumb)}</div>{step}{"".join(menu)}</div>']
    if len(fam) > 1:
        ot = title_of_ctx(fam[0], ctx)
        pills = [_a(h, "總覽" if i == 0 else _short(title_of_ctx(h, ctx), ot), cur=(h == name))
                 for i, h in enumerate(fam)]
        if name == PRACTICE:
            pills.append(_a(PRACTICE, "練習場", cur=True))
        rows.append('<nav class="sn-pills" aria-label="同一頁組">' + "".join(pills) + "</nav>")
    return f'<header id="site-nav" class="sn">{"".join(rows)}</header>'


def title_of_ctx(href, ctx):
    return ctx.titles.get(href) or href


def _step(name, sec, run, ctx):
    """上一個 / 下一個 and a select over the page's run of siblings."""
    if not run or len(run) < 2:
        return None
    hrefs = [h for h, _ in run]
    if sec in ("openers", "midgame"):
        cur = _overview_of(name, run)
    else:
        cur = name
    if cur not in hrefs:
        return None
    i = hrefs.index(cur)
    if sec in ("reports", "replays"):   # newest first, as on the index: the earlier night is the next card
        older, newer = (hrefs[i + 1] if i + 1 < len(hrefs) else None), (hrefs[i - 1] if i else None)
        prev_t, next_t, lab = "← 上一晚", "下一晚 →", "揀一晚"
    else:
        older, newer = (hrefs[i - 1] if i else None), (hrefs[i + 1] if i + 1 < len(hrefs) else None)
        prev_t, next_t, lab = "← 上一個", "下一個 →", "揀一個"
    p = _a(older, prev_t) if older else f'<span class="sn-off">{prev_t}</span>'
    n = _a(newer, next_t) if newer else f'<span class="sn-off">{next_t}</span>'
    opts = "".join(f'<option value="{html.escape(h)}"{" selected" if h == cur else ""}>'
                   f'{html.escape(t)}</option>' for h, t in run)
    pair = ""
    if sec == "reports":
        date = dict(ctx.reports)[name]
        rp = f"{date}-replay.html"
        if rp in dict(ctx.replays):
            pair = " " + _a(rp, "▶ 逐局重播")
    elif sec == "replays":
        date = dict(ctx.replays)[name]
        rp = [h for h, d in ctx.reports if d == date]
        if rp:
            pair = " " + _a(rp[0], "📄 戰報")
    return (f'<div class="sn-step">{p}<select class="sn-jump" aria-label="{lab}">{opts}</select>'
            f'{n}{pair}</div>')


_BODY = re.compile(r"<body\b[^>]*>", re.I)
_BLANK = re.compile(r"<(style|script|title|head)\b.*?</\1>", re.I | re.S)


def _insert_at(page):
    """Where the header goes: after `<body…>`, else before the first tag that belongs in a body."""
    m = _BODY.search(page)
    if m:
        return m.end()
    blanked = _BLANK.sub(lambda m: " " * len(m.group(0)), page)
    head_tags = r"(?:!doctype|html|head|/head|meta|link|title|style|script|base|!--)"
    for t in re.finditer(r"<(/?[!a-zA-Z][^\s>/]*)", blanked):
        if not re.fullmatch(head_tags, t.group(1), re.I):
            return t.start()
    raise ValueError("site_nav: no place for the header")


def _section_link(sec):
    return f'<a href="index.html#{sec}">← {SECTION_LABEL[sec]}</a>'


def apply(name, page, ctx):
    """`page` with the site header, the ↑ button and its back links pointed at its section."""
    if 'id="site-nav"' in page:
        raise ValueError(f"site_nav: {name} already has a header")
    if name == "index.html":
        return page
    h = header(name, ctx)
    sec = classify(name, ctx)[0]
    page = page.replace('<a href="index.html">← 全部戰報</a>', _section_link(sec))
    page = page.replace('<a href="index.html">← All reports</a>', _section_link(sec))
    page = page.replace('<a href="index.html">定式路線頁同中盤手法頁</a>',
                        '<a href="index.html#openers">定式路線頁同中盤手法頁</a>')
    at = _insert_at(page)
    extra = "" if name == PRACTICE else TOP_BUTTON
    page = page[:at] + STYLE + h + page[at:]
    end = page.rfind("</body>")
    if end < 0:
        end = page.rfind("</html>")
    tail = extra + SCRIPT
    return page[:end] + tail + page[end:] if end >= 0 else page + tail


def _text(page):
    """Visible text outside the nav, with the retargeted links' hrefs ignored."""
    page = re.sub(r'<style id="sn-style">.*?</style>|<header id="site-nav".*?</header>|'
                  r'<script id="sn-script">.*?</script>|' + re.escape(TOP_BUTTON), "", page, flags=re.S)
    page = re.sub(r'href="index\.html#[a-z]+"', 'href="index.html"', page)
    for label in ["全部戰報", "All reports", *(lab for _, lab in SECTIONS)]:
        page = page.replace("← " + label, "")
    return re.sub(r"<[^>]+>", "", page)


def _hdr(page):
    return page.split('<header id="site-nav"', 1)[1].split("</header>", 1)[0]


def selftest():
    ctx = Context(
        reports=[("b.html", "2026-02-02"), ("a.html", "2026-01-01")],
        replays=[("2026-02-02-replay.html", "2026-02-02"), ("2026-01-01-replay.html", "2026-01-01")],
        openers=[("x.html", "X 全路線"), ("y.html", "Y")],
        techniques=[("cutcopy.html", "千鳥格子"), ("z.html", "Z")],
        tools=[("tool.html", "工具")],
        prefixes={"x": "openers", "y": "openers", "cutcopy": "midgame", "z": "midgame",
                  "practice-cutcopy": "midgame"},
    )
    pages = {
        "a.html": "<html><head><title>A</title></head><section>hi</section></html>",
        "x.html": "<!doctype html><html><head><title>X 全路線（未經證明）</title></head><body>"
                  '<a href="index.html">← 全部戰報</a><h2>one</h2></body></html>',
        "x-ideal.html": "<html><head><title>X 理想形（未經證明）</title><style>p{}</style></head>"
                        "<body><p>t</p></body></html>",
        "cutcopy.html": "<html><head><title>千鳥格子</title></head><body></body></html>",
        PRACTICE: "<html><head><title>練習</title></head><body><p>p</p></body></html>",
        "2026-01-01-replay.html": "<html><head><title>R</title></head><body></body></html>",
        "tool.html": "<html><head><title>T</title><script>var a='<div>';</script></head><div class=t>q</div></html>",
    }
    for h, p in pages.items():
        ctx.titles[h] = title_of(p)
    fails = []
    out = {h: apply(h, p, ctx) for h, p in pages.items()}
    for h, p in pages.items():
        o = out[h]
        if o.count('id="site-nav"') != 1:
            fails.append(f"{h}: header count")
        if _text(o) != _text(p):
            fails.append(f"{h}: page text changed")
        if o.index('id="site-nav"') < o.find("</head>"):
            fails.append(f"{h}: header inside head")
    if "index.html#openers" not in out["x.html"] or "x-ideal.html" not in out["x.html"]:
        fails.append("x.html: section link or family pill missing")
    if "y.html" not in out["x.html"]:
        fails.append("x.html: next sibling missing")
    if 'href="x.html"' not in _hdr(out["x-ideal.html"]).split('class="sn-pills"')[0]:
        fails.append("x-ideal.html: overview crumb missing")
    if "2026-01-01-replay.html" not in out["a.html"]:
        fails.append("a.html: replay pair link missing")
    if 'class="sn-toc"' in _hdr(out["a.html"]):
        fails.append("a.html: report got a page toc")
    if TOP_BUTTON in out[PRACTICE]:
        fails.append("practice: ↑ button present")
    if "千鳥格子" not in out[PRACTICE].split("</header>")[0]:
        fails.append("practice: parent crumb missing")
    if out["tool.html"].index('id="site-nav"') > out["tool.html"].index("<div class=t>"):
        fails.append("tool.html: header after body content")
    # mutants: each must be caught by the checks above
    caught = 0
    bad = out["x.html"].replace("<h2>one</h2>", "<h2>two</h2>")
    caught += _text(bad) != _text(pages["x.html"])
    try:
        apply("x.html", out["x.html"], ctx)
    except ValueError:
        caught += 1
    try:
        apply("nowhere.html", "<html><body></body></html>", ctx)
    except ValueError:
        caught += 1
    if caught != 3:
        fails.append(f"mutants: {caught} of 3 caught")
    for f in fails:
        print(f"FAIL {f}", file=sys.stderr)
    print("ok  site_nav selftest" if not fails else f"{len(fails)} failures")
    return 1 if fails else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        raise SystemExit(selftest())
    print("usage: python3 -m pipeline.site_nav --selftest", file=sys.stderr)
    raise SystemExit(2)
