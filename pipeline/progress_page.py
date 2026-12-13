"""兩個人點變 — every night's per-player figures, side by side, from the first 戰報 to the latest.

`docs/progress.html` (yachi, 2026-12-13: 「整個新page，加埋兩個人戰報嘅咁耐以嚟嘅變化」). For each
session under `sessions/*/report/facts.json` (filtered subsets are not sessions and are skipped) it
pools each player's rounds into one figure per night — round-win rate, APP, APM, PPS, VS, T-spin
Doubles and Triples per 100 pieces, finesse, topouts and All Clears per 100 rounds — and draws one
chart per figure, the two players as two lines, plus the first five nights against the last five and
a per-night table linking each night's report.

Trust tier: MEASURED, NOT PROVED. Every figure is computed here from facts.json (which the two
extractors agree on byte for byte), but no claim covers a cross-night series, so the page carries no
claim id, no ✓ badge and no `data-claim`, and says so. Rates are pooled over a night (sum of the
numerator over sum of the denominator), never a mean of per-round rates, and APM / PPS / VS divide by
the summed per-round `lifetime` (ms), so they can differ in the last digit from TETR.IO's frame-count
rates; nothing here is a record, so the QUALIFYING_MS rule (a record over rounds of 60 s or more)
does not apply. Every printed figure goes through `fmt` with a declared rule (`check_rounding`
covers this module); the page audit re-derives every `data-figure` from facts.json.

The x axis is the nights in date order, evenly spaced (the gaps between nights are not to scale),
and a dot's area follows the night's round count, because a 24-round night and a 150-round night are
not the same evidence.
"""
import argparse
import glob
import html
import json
import math
import os
import re
import sys

from pipeline import fmt
from pipeline import replay_page as RP
from pipeline.app_svg import coord, el, esc, svg, title
from pipeline.claims.build_claims import SIMPLIFIED

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREFIX = "progress"
OVERVIEW = "progress.html"
TITLE = "兩個人點變：每晚數據走勢"
KICKER = "CORPUS · 兩個玩家"
BLURB = "由第一晚戰報到最新一晚，兩個人每晚嘅回合勝率、APP、APM、PPS、VS、T-spin、finesse 同 topout 點樣變。"
DESC = "TETR.IO 1v1 兩個玩家由第一晚到最新一晚嘅每晚數據走勢。"
EDGE = 5  # how many nights the 「頭幾晚 vs 近幾晚」 table pools at each end

NOT_PROVED = "呢版每個數都係由每晚嘅 facts.json 計出嚟，但冇一條 claim 講跨晚走勢，所以冇 claim 編號、冇證明徽章"
POOLED = "每晚嘅數係將嗰晚所有局加埋先除（例如 APP = 攻擊總數 ÷ 粒數總數），唔係逐局平均"
AXIS = "橫軸係每一晚，平均排開，晚同晚之間隔幾耐冇按比例畫；點越大，嗰晚局數越多"
REQUIRED = (NOT_PROVED, POOLED, AXIS)


def _need(cond, msg):
    if not cond:
        raise SystemExit(f"progress_page: {msg}")


# ------------------------------------------------------------------ data

def load(repo=REPO):
    """[(date, facts)] in date order, one per session directory."""
    out = []
    for path in sorted(glob.glob(os.path.join(repo, "sessions", "*", "report", "facts.json"))):
        date = os.path.basename(os.path.dirname(os.path.dirname(path)))
        with open(path, encoding="utf-8") as f:
            out.append((date, json.load(f)))
    _need(out, "no sessions/*/report/facts.json")
    users = sorted(out[0][1]["players"])
    for date, facts in out:
        _need(sorted(facts["players"]) == users, f"{date} has players {facts['players']}, not {users}")
    return out


def players(nights):
    """The first session's player order, which is the reports' slot order (--p1, --p2)."""
    return list(nights[0][1]["players"])


def totals(facts, u):
    """One player's integer sums over a night."""
    t = dict(rounds=0, won=0, matches=0, mwon=0, attack=0, cleared=0, pieces=0, ms=0,
             tsd=0, tst=0, perfect=0, topout=0, pc=0)
    for m in facts["matches"]:
        t["matches"] += 1
        t["mwon"] += m["winner"] == u
        for r in m["rounds"]:
            p = r["players"][u]
            t["rounds"] += 1
            t["won"] += r["winner"] == u
            t["attack"] += p["garbage_attack"]
            t["cleared"] += p["garbage_cleared"]
            t["pieces"] += p["pieces"]
            t["ms"] += p["lifetime"]
            t["tsd"] += p["clears"]["tspin_doubles"]
            t["tst"] += p["clears"]["tspin_triples"]
            t["perfect"] += p["finesse_perfect"]
            t["topout"] += p["gameoverreason"] == "topout"
            t["pc"] += p["clears"]["allclear"]
    return t


def _add(a, b):
    return {k: a[k] + b[k] for k in a}


#: (key, label, what it is, decimal places, (num, den) from a totals dict)
METRICS = (
    ("win", "回合勝率", "贏咗嘅局佔嗰晚局數幾多 %", 1, lambda t: (t["won"] * 100, t["rounds"])),
    ("app", "APP", "每粒方塊攻擊（攻擊 ÷ 粒數）", 3, lambda t: (t["attack"], t["pieces"])),
    ("apm", "APM", "每分鐘攻擊", 1, lambda t: (t["attack"] * 60000, t["ms"])),
    ("pps", "PPS", "每秒落幾多粒", 2, lambda t: (t["pieces"] * 1000, t["ms"])),
    ("vs", "VS", "（攻擊 + 清垃圾）× 100 ÷ 秒", 1, lambda t: ((t["attack"] + t["cleared"]) * 100000, t["ms"])),
    ("ds", "DS/粒", "每粒方塊清走幾多行垃圾（防守）", 3, lambda t: (t["cleared"], t["pieces"])),
    ("tspin", "TSD + TST", "每 100 粒有幾多個 T-spin Double 同 Triple", 2,
     lambda t: ((t["tsd"] + t["tst"]) * 100, t["pieces"])),
    ("finesse", "Finesse", "冇多餘按鍵嘅粒佔幾多 %（TETR.IO 自己嗰個數）", 1,
     lambda t: (t["perfect"] * 100, t["pieces"])),
    ("topout", "Topout", "每 100 局自己疊爆頂幾多次（唔計被垃圾頂死）", 1, lambda t: (t["topout"] * 100, t["rounds"])),
    ("pc", "全消", "每 100 局幾多次 All Clear", 1, lambda t: (t["pc"] * 100, t["rounds"])),
)


#: unit shown beside a metric's name in the 頭/近 table
UNIT = {"win": "%", "app": "攻擊／粒", "apm": "攻擊／分鐘", "pps": "粒／秒", "vs": "", "ds": "垃圾行／粒",
        "tspin": "每 100 粒", "finesse": "%", "topout": "每 100 局", "pc": "每 100 局"}


def x1000(metric, t):
    """The metric as an x1000 integer, floored (約 means floored)."""
    num, den = metric[4](t)
    return fmt.permille(num, den, "floor", site=f"progress.{metric[0]}")


def show(metric, v):
    return fmt.quant(v, metric[3], "floor", site=f"progress.{metric[0]}")


def compute(nights):
    """{(date, key, user): x1000} for every night, plus the edge pools under ('first'|'last', …)."""
    users = players(nights)
    per = {d: {u: totals(f, u) for u in users} for d, f in nights}
    fig = {}
    for d, _ in nights:
        for m in METRICS:
            for u in users:
                fig[(d, m[0], u)] = x1000(m, per[d][u])
    n = min(EDGE, len(nights))
    for edge, dates in (("first", [d for d, _ in nights[:n]]), ("last", [d for d, _ in nights[-n:]])):
        for u in users:
            pool = per[dates[0]][u]
            for d in dates[1:]:
                pool = _add(pool, per[d][u])
            for m in METRICS:
                fig[(edge, m[0], u)] = x1000(m, pool)
    return per, fig


# ------------------------------------------------------------------ chart

W, H = 640, 230
L, R, T, B = 50, 12, 14, 30


def chart(metric, nights, fig, per, users):
    key, label = metric[0], metric[1]
    dates = [d for d, _ in nights]
    vals = [fig[(d, key, u)] for d in dates for u in users]
    lo, hi = min(vals), max(vals)
    if lo == hi:
        hi = lo + 1
    mid = fmt.mean_x1000(lo + hi, 2, "floor", site=f"progress.{key}")
    n = len(dates)

    def X(i):
        return L + (W - L - R) * (i / (n - 1) if n > 1 else 0.5)

    def Y(v):
        return T + (H - T - B) * (1 - (v - lo) / (hi - lo))

    parts = []
    for v in (lo, mid, hi):  # gridlines and their labels
        parts.append(el("line", {"class": "pg-grid", "x1": L, "x2": W - R, "y1": Y(v), "y2": Y(v)}))
        parts.append(el("text", {"class": "pg-tick", "x": L - 6, "y": Y(v) + 4, "text-anchor": "end"},
                        text=show(metric, v)))
    step = next(s for s in range(1, n + 1) if s * 6 >= n)  # ticks: at most about six
    for i in sorted(set(list(range(0, n, step)) + [n - 1])):
        if i != n - 1 and n - 1 - i < step / 2:
            continue
        anchor = "start" if i == 0 else "end" if i == n - 1 else "middle"
        parts.append(el("text", {"class": "pg-tick", "x": X(i), "y": H - 8, "text-anchor": anchor},
                        text=dates[i][5:]))
    for j, u in enumerate(users):
        pts = " ".join(f"{coord(X(i))},{coord(Y(fig[(d, key, u)]))}" for i, d in enumerate(dates))
        parts.append(el("polyline", {"class": f"pg-line pg-p{j + 1}", "points": pts}))
        for i, d in enumerate(dates):
            r = 2 + math.sqrt(per[d][u]["rounds"]) / 3
            parts.append(el("circle", {"class": f"pg-dot pg-p{j + 1}", "cx": X(i),
                                       "cy": Y(fig[(d, key, u)]), "r": r},
                            title(f"{d} {u} {label} {show(metric, fig[(d, key, u)])}"
                                  f"（{per[d][u]['rounds']} 局）")))
    return svg(W, H, parts, f"{label}：兩個玩家每晚嘅走勢", cls="pg-svg")


# ------------------------------------------------------------------ page

CSS = """
#progress .pg-legend { display: flex; gap: 18px; flex-wrap: wrap; margin: .4rem 0 1rem; font-weight: 700; }
#progress .pg-unit { font-size: .75em; color: var(--muted, #6b7280); }
#progress .pg-legend span::before { content: ""; display: inline-block; width: 14px; height: 4px;
  border-radius: 2px; margin-right: 6px; vertical-align: middle; background: currentColor; }
#progress .pg-c1 { color: var(--p1); }
#progress .pg-c2 { color: var(--p2); }
#progress .pg-card { margin: 1.4rem 0 2rem; }
#progress .pg-card h3 { margin: 0 0 .1rem; font-size: 1.1rem; }
#progress .pg-card p { margin: 0 0 .4rem; color: var(--ink-secondary); font-size: .9rem; }
#progress .pg-svg { width: 100%; max-width: 760px; height: auto; display: block; }
#progress .pg-grid { stroke: var(--border); stroke-width: 1; }
#progress .pg-tick { fill: var(--muted); font-size: 12px; font-family: var(--font-mono); }
#progress .pg-line { fill: none; stroke-width: 2; stroke-linejoin: round; opacity: .85; }
#progress .pg-dot { stroke: var(--bg); stroke-width: 1; }
#progress .pg-line.pg-p1 { stroke: var(--p1); }
#progress .pg-line.pg-p2 { stroke: var(--p2); }
#progress .pg-dot.pg-p1 { fill: var(--p1); }
#progress .pg-dot.pg-p2 { fill: var(--p2); }
#progress .pg-wrap { overflow-x: auto; margin: .6rem 0 1.4rem; }
#progress table.pg-table { border-collapse: collapse; font-size: .88rem; white-space: nowrap; }
#progress .pg-table th, #progress .pg-table td { padding: 5px 9px; border-bottom: 1px solid var(--border);
  text-align: right; }
#progress .pg-table th:first-child, #progress .pg-table td:first-child { text-align: left; }
#progress .pg-table th { color: var(--muted); font-weight: 600; }
#progress .pg-num { font-family: var(--font-mono); }
"""


def render(nights):
    users = players(nights)
    per, fig = compute(nights)
    n = len(nights)
    k = min(EDGE, n)

    def F(key, text):
        return f'<span class="pg-num" data-figure="{esc(key)}">{text}</span>'

    def who(j, u):
        return f'<span class="pg-c{j + 1}">{esc(u)}</span>'

    rounds = sum(per[d][users[0]]["rounds"] for d, _ in nights)
    matches = sum(per[d][users[0]]["matches"] for d, _ in nights)
    mw = {u: sum(per[d][u]["mwon"] for d, _ in nights) for u in users}
    rw = {u: sum(per[d][u]["won"] for d, _ in nights) for u in users}
    series = {u: sum(per[d][u]["mwon"] > per[d][o]["mwon"] for d, _ in nights)
              for u, o in ((users[0], users[1]), (users[1], users[0]))}

    out = ["<!doctype html>", '<html lang="zh-HK">', "<head>", '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f"<title>{esc(TITLE)}</title>", f'<meta name="description" content="{esc(DESC)}">',
           "<style>", "  " + "\n".join([RP._tokens_css(), RP.BASE_CSS.strip("\n"), CSS.strip("\n")]),
           "</style>", "</head>", "<body>", '<div class="wrap-wide">',
           '  <nav class="scp-top" aria-label="返去"><a href="index.html">← 全部戰報</a></nav>',
           '<section id="progress">',
           f'    <div class="eyebrow">{esc(KICKER)}</div>',
           f'    <h1 class="section-title">{esc(TITLE)}</h1>',
           f"    <p>由 {esc(nights[0][0])} 到 {esc(nights[-1][0])}，"
           f"{F('nights', str(n))} 晚、{F('matches', str(matches))} 場、{F('rounds', str(rounds))} 局。"
           f"{who(0, users[0])} 贏咗 {F('series.' + users[0], str(series[users[0]]))} 晚、"
           f"{who(1, users[1])} 贏咗 {F('series.' + users[1], str(series[users[1]]))} 晚"
           f"（其餘打和）；場數 {F('mwon.' + users[0], str(mw[users[0]]))} 比 {F('mwon.' + users[1], str(mw[users[1]]))}，"
           f"局數 {F('rwon.' + users[0], str(rw[users[0]]))} 比 {F('rwon.' + users[1], str(rw[users[1]]))}。</p>",
           '    <div class="method-note">',
           f"      <p>{NOT_PROVED}。{POOLED}；APM、PPS 同 VS 用每局 lifetime 加埋做時間，"
           "所以同 TETR.IO 自己用 frame 計嘅數最尾一個位可能唔同。</p>",
           f"      <p>{AXIS}。全部數都係向下取（約 = 最少有咁多）。</p>",
           "    </div>"]

    # 1. first nights against the latest
    out += [f"    <h2>頭 {k} 晚 對 近 {k} 晚</h2>",
            f"    <p>兩頭各 {k} 晚加埋再計，即係睇成段時間點變，唔受一晚嘅運氣影響太多。</p>",
            '    <div class="pg-wrap"><table class="pg-table"><tr><th>數據</th>'
            + "".join(f"<th>{who(j, u)}<br>頭 {k} 晚</th><th>{who(j, u)}<br>近 {k} 晚</th>"
                      for j, u in enumerate(users)) + "</tr>"]
    for m in METRICS:
        unit = f'<br><span class="pg-unit">{esc(UNIT[m[0]])}</span>' if UNIT[m[0]] else ""
        out.append(f"    <tr><td>{esc(m[1])}{unit}</td>" + "".join(
            f'<td>{F(f"{e}.{m[0]}.{u}", show(m, fig[(e, m[0], u)]))}</td>'
            for u in users for e in ("first", "last")) + "</tr>")
    out.append("    </table></div>")

    # 2. one chart per metric
    out += ["    <h2>每晚走勢</h2>",
            '    <div class="pg-legend">' + "".join(f"<span class=\"pg-c{j + 1}\">{esc(u)}</span>"
                                                    for j, u in enumerate(users)) + "</div>"]
    for m in METRICS:
        out += [f'    <div class="pg-card" id="m-{m[0]}">', f"      <h3>{esc(m[1])}</h3>",
                f"      <p>{esc(m[2])}。最新一晚："
                + "，".join(f"{who(j, u)} {F(f'{nights[-1][0]}.{m[0]}.{u}', show(m, fig[(nights[-1][0], m[0], u)]))}"
                           for j, u in enumerate(users)) + "。</p>",
                "      " + chart(m, nights, fig, per, users), "    </div>"]

    # 3. per night
    cols = [m for m in METRICS if m[0] in ("win", "app", "apm", "pps", "vs")]
    out += ["    <h2>逐晚</h2>", "    <p>撳日子去嗰晚戰報。每格左邊係 "
            f"{who(0, users[0])}，右邊係 {who(1, users[1])}。</p>",
            '    <div class="pg-wrap"><table class="pg-table"><tr><th>日子</th><th>場</th><th>局</th>'
            + "".join(f"<th>{esc(m[1])}</th>" for m in cols) + "</tr>"]
    for d, _ in reversed(nights):
        a, b = per[d][users[0]], per[d][users[1]]
        cells = "".join("<td>" + "／".join(F(f"{d}.{m[0]}.{u}", show(m, fig[(d, m[0], u)])) for u in users)
                        + "</td>" for m in cols)
        out.append(f'    <tr><td><a href="{esc(d)}.html">{esc(d)}</a></td>'
                   f'<td>{F(d + ".mwon", f"{a["mwon"]}:{b["mwon"]}")}</td>'
                   f'<td>{F(d + ".rwon", f"{a["won"]}:{b["won"]}")}</td>{cells}</tr>')
    out += ["    </table></div>", "</section>", "</div>", "</body>", "</html>", ""]
    return "\n".join(out)


# ------------------------------------------------------------------ audit

def expected(nights):
    """Every data-figure the page must carry, re-derived without the renderer."""
    users = players(nights)
    per, fig = compute(nights)
    exp = {"nights": str(len(nights)),
           "matches": str(sum(per[d][users[0]]["matches"] for d, _ in nights)),
           "rounds": str(sum(per[d][users[0]]["rounds"] for d, _ in nights))}
    for u, o in ((users[0], users[1]), (users[1], users[0])):
        exp[f"series.{u}"] = str(sum(per[d][u]["mwon"] > per[d][o]["mwon"] for d, _ in nights))
        exp[f"mwon.{u}"] = str(sum(per[d][u]["mwon"] for d, _ in nights))
        exp[f"rwon.{u}"] = str(sum(per[d][u]["won"] for d, _ in nights))
    mk = {m[0]: m for m in METRICS}
    for (a, key, u), v in fig.items():
        exp[f"{a}.{key}.{u}"] = show(mk[key], v)
    for d, _ in nights:
        exp[f"{d}.mwon"] = ":".join(str(per[d][u]["mwon"]) for u in users)
        exp[f"{d}.rwon"] = ":".join(str(per[d][u]["won"]) for u in users)
    return exp


FIG_RE = re.compile(r'data-figure="([^"]+)">([^<]*)<')


def audit(page, nights):
    bad = []
    exp = expected(nights)
    seen = {}
    for k, v in FIG_RE.findall(page):
        k = html.unescape(k)
        if k in seen and seen[k] != v:
            bad.append(f"figure {k} printed as both {seen[k]} and {v}")
        seen[k] = v
        if k not in exp:
            bad.append(f"figure {k} is not one the page computes")
        elif exp[k] != v:
            bad.append(f"figure {k} reads {v}, facts.json gives {exp[k]}")
    users = players(nights)
    last = nights[-1][0]
    for k in ["nights", "matches", "rounds", *(f"{e}.{m[0]}.{u}" for e in ("first", "last") for m in METRICS
                                                for u in users),
              *(f"{last}.{m[0]}.{u}" for m in METRICS for u in users)]:
        if k not in seen:
            bad.append(f"figure {k} is missing")
    for d, _ in nights:
        if f'href="{d}.html"' not in page:
            bad.append(f"no link to {d}.html")
    for s in REQUIRED:
        if s not in page:
            bad.append(f"required sentence missing: {s[:20]}…")
    if "data-claim" in page or "✓" in page:
        bad.append("a claim id or ✓ on a page no claim covers")
    if re.search(r"innerHTML|<script", page):
        bad.append("script on a static page")
    glyphs = sorted(set(page) & SIMPLIFIED)
    if glyphs:
        bad.append(f"simplified glyphs: {''.join(glyphs)}")
    if page.count("<svg") != len(METRICS):
        bad.append(f"{page.count('<svg')} charts, not {len(METRICS)}")
    return bad


def render_all(repo=REPO, nights=None):
    nights = nights or load(repo)
    page = render(nights)
    bad = audit(page, nights)
    _need(not bad, "; ".join(bad))
    return {OVERVIEW: page}


def site_card(repo=REPO, nights=None):
    nights = nights or load(repo)
    return {"href": OVERVIEW, "kicker": KICKER, "title": TITLE, "blurb": BLURB,
            "nights": len(nights)}


def selftest(repo=REPO):
    nights = load(repo)
    page = render(nights)
    fails = []
    if audit(page, nights):
        fails.append("clean page fails its audit: " + "; ".join(audit(page, nights)))
    if render(nights) != page:
        fails.append("two renders differ")
    first = FIG_RE.search(page)
    plants = {
        "a figure changed": page.replace(first.group(0), first.group(0).replace(">" + first.group(2) + "<", ">9" + first.group(2) + "<"), 1),
        "an edge figure dropped": re.sub(r'<span class="pg-num" data-figure="last\.app\.[^"]+">[^<]*</span>', "", page, count=1),
        "a night link dropped": page.replace(f'href="{nights[0][0]}.html"', 'href="x.html"', 1),
        "a required sentence dropped": page.replace(POOLED, "", 1),
        "a badge": page.replace("</section>", '<span data-claim="C001">✓</span></section>', 1),
        "a simplified glyph": page.replace("每晚走勢", "每晚走勢这", 1),
        "a chart dropped": page.replace("<svg", "<div", 1),
        "a figure the page does not compute": page.replace("</section>", '<span data-figure="bogus">1</span></section>', 1),
    }
    # renaming the players must give the same page with the names swapped and no name typed
    ren = [(d, json.loads(json.dumps(f).replace('"yachi"', '"AAA"').replace('"pinglamb"', '"BBB"')))
           for d, f in nights]
    rpage = render(ren)
    if audit(rpage, ren):
        fails.append("renamed players fail the audit")
    body = re.sub(r"<style>.*?</style>", "", rpage, flags=re.S)  # the shared tokens alias --yachi
    if "yachi" in body or "pinglamb" in body:
        fails.append("a player name is typed into the renderer")
    for name, bad_page in plants.items():
        if bad_page == page:
            fails.append(f"plant {name!r} changed nothing")
        elif not audit(bad_page, nights):
            fails.append(f"SURVIVOR: {name}")
    for f in fails:
        print(f"FAIL {f}")
    print(f"progress_page selftest: {len(plants)} mutants, {len(fails)} failures")
    return 1 if fails else 0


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
    sys.exit(main())
