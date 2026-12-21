"""盤面習慣 — the board-habits section: T and I use, lasting holes, height and broken combos, per player.
The eighth quarantined section (yachi, 2026-12-21: 「1-4」, after reading the Hoiko AI's evaluation terms).

Source: the SESSION's `sim/habit-facts.json` (`pipeline/habits.py`), never facts.json (which supplies only
the player order). Every figure is a count read off the replay simulator's timeline, decoded the way every
replay page decodes it; the habits themselves have no second implementation, so the section mints no claim
ids, carries no ✓ and says so. `check_habits_section.py` is the gate that keeps those sentences in.

Every figure is an integer count, printed beside a floored one-decimal percentage (`fmt.pct1`).
"""
import html
import json
import os

from pipeline import fmt
from pipeline.claims.build_claims import SIMPLIFIED

FACTS_REL = os.path.join("sim", "habit-facts.json")
NAME = "board-habits"

QUARANTINE_MARKER = "呢節唔屬於信任鏈"
ANCHOR_MARKER = "同 replay 自己記低嘅數一樣"
SOURCE_MARKER = "冇抄佢任何 code"
RULE_MARKER = "一粒 I 只係喺板面有個四行深嘅開放坑而冇消四行，先計入「冇消四」"
REQUIRED = (QUARANTINE_MARKER, ANCHOR_MARKER, SOURCE_MARKER, RULE_MARKER)
TITLE = "盤面習慣（未經證明）"

CSS = """  <style>
    /* Scoped under #board-habits and every class carries the hb- prefix: a generated
       section's <style> lands in the body and beats the report's own stylesheet. */
    #board-habits h3 { margin: 2.2rem 0 .3rem; font-size: 1.05rem; }
    #board-habits h4 { margin: 1.2rem 0 .3rem; font-size: .95rem; }
    #board-habits .hb-dot { display: inline-block; width: .5rem; height: .5rem;
      border-radius: 50%; margin-right: .4rem; }
    #board-habits .hb-dot.is-p1, #board-habits .hb-b span.hb-new.is-p1 { background: var(--yachi); }
    #board-habits .hb-dot.is-p2, #board-habits .hb-b span.hb-new.is-p2 { background: var(--pinglamb); }
    #board-habits .hb-tab { border-collapse: collapse; margin: .4rem 0 .8rem; font-size: .9rem; }
    #board-habits .hb-tab th, #board-habits .hb-tab td { padding: .2rem .6rem;
      border-bottom: 1px solid var(--rule, rgba(127,127,127,.3)); text-align: left; }
    #board-habits .hb-tab td.hb-num { text-align: right; font-variant-numeric: tabular-nums; }
    #board-habits .hb-grid { display: grid; gap: .8rem;
      grid-template-columns: repeat(auto-fill, minmax(11rem, 1fr)); margin: .6rem 0 1rem; }
    #board-habits .hb-card { border: 1px solid var(--rule, rgba(127,127,127,.3));
      border-radius: .5rem; padding: .6rem .7rem; }
    #board-habits .hb-card p { margin: .2rem 0; font-size: .85rem; }
    #board-habits .hb-b { display: grid; grid-template-columns: repeat(10, 1fr);
      gap: 1px; margin: .4rem 0; max-width: 9rem; }
    #board-habits .hb-b span { aspect-ratio: 1; border-radius: 1px;
      background: rgba(127,127,127,.10); }
    #board-habits .hb-b span.hb-f { background: rgba(127,127,127,.55); }
    #board-habits .hb-b span.hb-g { background: rgba(127,127,127,.85); }
    #board-habits .hb-b span.hb-hole { background: transparent;
      box-shadow: inset 0 0 0 2px #d33; }
    #board-habits .hb-key { font-size: .8rem; opacity: .8; }
    #board-habits .hb-pct { display: inline-block; min-width: 3.6em; margin-left: .5em; opacity: .7; }
    #board-habits .hb-tab th { font-weight: 600; }
    #board-habits .hb-grp td { font-size: .8rem; opacity: .7; padding-top: .6rem; }
    #board-habits .hb-dim td { opacity: .55; }
    #board-habits .hb-cols { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr)); }
    #board-habits .hb-who { margin: .4rem 0 0; font-weight: 600; }
  </style>"""


def facts_path(report_dir):
    return os.path.join(os.path.dirname(os.path.abspath(report_dir)), FACTS_REL)


def load(report_dir):
    path = facts_path(report_dir)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _order(data, players):
    by = {p["user"]: p for p in data["players"]}
    if sorted(by) != sorted(players):
        raise SystemExit(f"habits_section: artefact players {sorted(by)} are not facts.json's "
                         f"{sorted(players)}")
    return [by[u] for u in players]


def _who(i, user):
    return f'<span class="hb-dot is-p{i + 1}"></span>{html.escape(user)}'


def board(rows, from_row, placed, holes, slot, label):
    """rows[0] is absolute row `from_row` (y up); placed and holes are absolute (x, y)."""
    new = {(x, y) for x, y in placed}
    hole = {(x, y) for x, y in holes}
    out = []
    for i in reversed(range(len(rows))):
        y = from_row + i
        for x, c in enumerate(rows[i]):
            if (x, y) in new:
                out.append(f'<span class="hb-new is-p{slot}"></span>')
            elif (x, y) in hole:
                out.append('<span class="hb-hole"></span>')
            elif c == "G":
                out.append('<span class="hb-g"></span>')
            elif c != ".":
                out.append('<span class="hb-f"></span>')
            else:
                out.append("<span></span>")
    return f'<div class="hb-b" role="img" aria-label="{html.escape(label)}">{"".join(out)}</div>'


def _rate(n, d):
    """`n / d` as a floored one-decimal percentage, or a dash when there is nothing to divide by."""
    if not d:
        return "–"
    return fmt.pct1(fmt.permille(n, d, site="habits_section.rate"), site="habits_section.rate")


def _apart(a, b):
    """True when one player's rate is at least twice the other's: a = (n, d), b = (n, d),
    cross-multiplied so no division and no rounding decides it. Two zeros are not apart."""
    (an, ad), (bn, bd) = a, b
    if not ad or not bd or (an == 0 and bn == 0):
        return False
    x, y = an * bd, bn * ad
    return x >= 2 * y or y >= 2 * x


def _cell(n, d, strong=False):
    txt = f"{n} / {d}<span class=\"hb-pct\">{_rate(n, d)}</span>" if d is not None else f"{n}"
    if strong:
        txt = f"<strong>{txt}</strong>"
    return f'<td class="hb-num">{txt}</td>'


def _vs(ps, label, get, cls=""):
    """One row, one cell per player; `get(p)` returns (n, d) or (n, None) for a bare count."""
    vals = [get(p) for p in ps]
    strong = all(v[1] is not None for v in vals) and _apart(vals[0], vals[1])
    attr = f' class="{cls}"' if cls else ""
    return f"<tr{attr}><td>{label}</td>" + "".join(_cell(n, d, strong) for n, d in vals) + "</tr>"


def _table(ps, rows):
    head = "<tr><th></th>" + "".join(f"<th>{_who(i, p['user'])}</th>" for i, p in enumerate(ps)) + "</tr>"
    return f'    <table class="hb-tab"><thead>{head}</thead><tbody>' + "".join(rows) + "</tbody></table>"


def _group(label, n=2):
    return f'<tr class="hb-grp"><td colspan="{n + 1}">{label}</td></tr>'


def _hole_card(e, slot):
    where = f'm{e["match"]}r{e["round"]}'
    lab = f'{where} 第 {e["lock"]} 粒 {e["piece"]}，留低 {len(e["holes"])} 格窿'
    return "\n".join([
        '      <div class="hb-card">',
        f'        <p><strong>{where}</strong> 第 {e["lock"]} 粒（{html.escape(e["piece"])}）</p>',
        f'        {board(e["board"], e["from_row"], e["placed"], e["holes"], slot, lab)}',
        f'        <p>冚住 <strong>{len(e["holes"])}</strong> 格，兩個 bag 之後仲喺度'
        + (f'；呢粒疊喺 {e["garbage_rows"]} 行垃圾上面' if e["garbage_rows"] else "") + '。</p>',
        '      </div>'])


def _combo_card(c, slot):
    where = f'm{c["match"]}r{c["round"]}'
    lab = f'{where} 由第 {c["start"]} 粒起 combo {c["length"]} 粒，第 {c["end_lock"]} 粒 {c["ended_by"]} 斷'
    return "\n".join([
        '      <div class="hb-card">',
        f'        <p><strong>{where}</strong> 連消 <strong>{c["length"]}</strong> 粒，打出 {c["attack"]} 行攻擊</p>',
        f'        {board(c["board"], c["from_row"], c["placed"], [], slot, lab)}',
        f'        <p>由第 {c["start"]} 粒起；第 {c["end_lock"]} 粒（{html.escape(c["ended_by"])}）停咗 combo，'
        f'嗰陣板面仲有 {c["garbage_rows"]} 行垃圾。</p>',
        '      </div>'])


def _cards(ps, key, card, how):
    out = [f'    <p class="hb-key">{how}</p>', '    <div class="hb-cols">']
    for i, p in enumerate(ps):
        items = p[key[0]][key[1]]
        out.append(f'     <div><p class="hb-who">{_who(i, p["user"])}</p><div class="hb-grid">')
        out += [card(e, i + 1) for e in items] or ['      <p class="hb-key">冇例子。</p>']
        out.append('     </div></div>')
    out.append('    </div>')
    return out


def _ti(p):
    T, I = p["waste"]["T"], p["waste"]["I"]
    return T, I, I["quad"] + I["well_not_quad"]


def _body(ps):
    W = lambda p: p["waste"]
    H = lambda p: p["holes"]
    G = lambda p: p["height"]
    C = lambda p: p["combos"]
    out = ['    <h3>一眼睇晒</h3>',
           '    <p class="hb-key">粗體 = 兩個人個比率差兩倍或以上，淨係話差得遠，唔代表邊個好邊個差。</p>',
           _table(ps, [
               _vs(ps, "有四行深坑嘅 I，冇用嚟消四", lambda p: (W(p)["I"]["well_not_quad"], _ti(p)[2])),
               _vs(ps, "T 打出 T-spin 消行", lambda p: (W(p)["T"]["full_tspin"], W(p)["T"]["pieces"])),
               _vs(ps, "新開窿嘅粒，兩個 bag（14 粒）後仲冚住", lambda p: (H(p)["locks_lasting"], H(p)["locks_scored"])),
               _vs(ps, "自己疊（唔計垃圾）過 10 行嘅局", lambda p: (G(p)["rounds_own_high"], p["rounds"])),
               _vs(ps, "成個板過 15 行之後，降返 10 行或以下", lambda p: (G(p)["rounds_danger_recovered"], G(p)["rounds_danger"])),
               _vs(ps, "連消 combo 停嗰陣，垃圾已經消晒", lambda p: (C(p)["clean"], C(p)["runs"])),
           ]),

           '    <h3>T 同 I 用咗喺邊？有四行坑，I 有冇消四？</h3>',
           '    <p>點睇：每粒 T 同 I 落咗之後做咗乜。I 嗰部份只睇板面有個四行深開放坑嗰陣，'
           '因為冇坑嗰陣根本冇得消四。'
           '冇消四唔一定係錯，例如為咗挖垃圾保命，所以差得遠就去睇嗰幾局。</p>',
           _table(ps, [
               _group("每粒 T"),
               _vs(ps, "打出 T-spin 消行", lambda p: (W(p)["T"]["full_tspin"], W(p)["T"]["pieces"])),
               _vs(ps, "mini T-spin 消行", lambda p: (W(p)["T"]["mini"], W(p)["T"]["pieces"])),
               _vs(ps, "普通消行", lambda p: (W(p)["T"]["plain_clear"], W(p)["T"]["pieces"])),
               _vs(ps, "冇消行", lambda p: (W(p)["T"]["no_clear"] + W(p)["T"]["spin_no_clear"], W(p)["T"]["pieces"])),
               _group("有四行深坑嗰陣落嘅 I"),
               _vs(ps, "消四行", lambda p: (W(p)["I"]["quad"], _ti(p)[2])),
               _vs(ps, "冇消四行", lambda p: (W(p)["I"]["well_not_quad"], _ti(p)[2])),
               _vs(ps, "（另外冇坑嗰陣落嘅 I，佔全部 I）", lambda p: (W(p)["I"]["no_well"], W(p)["I"]["pieces"]), "hb-dim"),
           ]),

           '    <h3>自己疊出嚟嘅窿，兩個 bag 之後清走未？</h3>',
           '    <p>點睇：一粒方塊落咗，喺自己疊嘅行（冇垃圾嗰啲行）冚住咗空格，就算「開窿」；'
           '兩個 bag（14 粒）之後仲冚住，就係長命窿。垃圾行入面嘅窿唔計。'
           '「冚住幾多格」係嗰粒方塊下面被佢蓋住嘅空格數，一粒長條可以一次蓋住幾行。</p>',
           _table(ps, [
               _vs(ps, "新開窿嘅粒數", lambda p: (H(p)["locks_scored"], None)),
               _vs(ps, "當中兩個 bag 後仲冚住", lambda p: (H(p)["locks_lasting"], H(p)["locks_scored"])),
               _vs(ps, "呢啲長命窿加埋幾多格", lambda p: (H(p)["lasting_cells"], None)),
           ]),
           *_cards(ps, ("holes", "worst"), _hole_card,
                   "例子：每人冚住最多格嘅三粒。盤面圖：有色格係嗰粒方塊，紅框係窿，深灰係垃圾。"),

           '    <h3>疊得幾高？上咗去降唔降得返？</h3>',
           '    <p>點睇：分開兩件事。自己疊嘅部份（唔計垃圾）過 10 行，係自己疊高咗；'
           '成個板連垃圾過 15 行，多數係食咗垃圾，要睇之後降唔降得返 10 行或以下。</p>',
           _table(ps, [
               _group("自己疊（唔計垃圾）過 10 行"),
               _vs(ps, "咁嘅局", lambda p: (G(p)["rounds_own_high"], p["rounds"])),
               _vs(ps, "　當中贏咗", lambda p: (G(p)["rounds_own_high"] - G(p)["rounds_own_high_lost"], G(p)["rounds_own_high"])),
               _vs(ps, "　當中輸咗", lambda p: (G(p)["rounds_own_high_lost"], G(p)["rounds_own_high"])),
               _group("成個板（連垃圾）過 15 行"),
               _vs(ps, "咁嘅局", lambda p: (G(p)["rounds_danger"], p["rounds"])),
               _vs(ps, "之後降返 10 行或以下", lambda p: (G(p)["rounds_danger_recovered"], G(p)["rounds_danger"])),
               _vs(ps, "　降返之後贏咗", lambda p: (G(p)["rounds_danger_recovered_won"], G(p)["rounds_danger_recovered"])),
               _vs(ps, "　降返之後輸咗", lambda p: (G(p)["rounds_danger_recovered"] - G(p)["rounds_danger_recovered_won"], G(p)["rounds_danger_recovered"])),
               _vs(ps, "冇降返", lambda p: (G(p)["rounds_danger"] - G(p)["rounds_danger_recovered"], G(p)["rounds_danger"])),
               _vs(ps, "　冇降返但贏咗", lambda p: (G(p)["rounds_danger_won"], G(p)["rounds_danger"] - G(p)["rounds_danger_recovered"])),
               _vs(ps, "　冇降返輸咗", lambda p: (G(p)["rounds_danger_lost"], G(p)["rounds_danger"] - G(p)["rounds_danger_recovered"])),
           ]),

           '    <h3>連消緊 combo，點樣停？</h3>',
           '    <p>點睇：淨係計連續 4 粒或以上都消行嘅 combo。停嗰陣板面仲有垃圾，'
           '即係 combo 未打完垃圾就斷咗；消晒垃圾先停就係打完先收。</p>',
           _table(ps, [
               _vs(ps, "連消 4 粒或以上嘅 combo", lambda p: (C(p)["runs"], None)),
               _vs(ps, "停嗰陣板面仲有垃圾", lambda p: (C(p)["broken"], C(p)["runs"])),
               _vs(ps, "消晒垃圾先停", lambda p: (C(p)["clean"], C(p)["runs"])),
               _vs(ps, "打到局尾", lambda p: (C(p)["round_end"], C(p)["runs"])),
           ])]
    for i, p in enumerate(ps):
        c = C(p)
        brk = "、".join(f"{html.escape(k)} {v}" for k, v in sorted(c["breakers"].items(), key=lambda kv: (-kv[1], kv[0])))
        if brk:
            out.append(f'    <p class="hb-key">{_who(i, p["user"])}：「仲有垃圾」嗰 {c["broken"]} 次，停 combo 嗰粒係 {brk}。</p>')
    out += _cards(ps, ("combos", "longest"), _combo_card, "例子：每人最長嘅三條 combo。")
    return out


def section(data, players):
    if data is None:
        return None
    ps = _order(data, players)
    a = data["anchor"]
    rounds = "、".join(f'{html.escape(p["user"])} {p["rounds"]} 局' for p in ps)
    out = [
        f'<section id="{NAME}">',
        CSS,
        '  <div class="wrap-wide">',
        '    <div class="eyebrow">模擬器推導 · 唔屬於信任鏈</div>',
        f'    <h2 class="section-title">{TITLE}</h2>',
        '',
        '    <div class="method-note">',
        f'      <p><strong>{QUARANTINE_MARKER}</strong>：板面係模擬器由 replay 重建再數出嚟，冇經過證明，'
        '所以冇 claim 編號、冇 ✓ 標記；不過逐局粒數同 replay 自己嘅紀錄對得上（見節尾「點計」），數字可以照睇。'
        '呢節逐粒睇四樣習慣：T 同 I 點用、自己疊出嚟嘅窿、疊幾高、combo 點停。'
        f'數咗 {rounds}。T 同 I 由開局第 23 粒先開始計，因為頭 22 粒多數係砌定式。</p>',
        '    </div>',
        '',
        *_body(ps),
        '',
        '    <h3>點計</h3>',
        '    <div class="method-note">',
        '      <p>板面由 replay 模擬器重建，亦冇第二份實作對過。'
        f'逐局嘅粒數、消四行、T-spin 消行同最長 combo，<strong>{a["agree"]} / {a["player_rounds"]}</strong> '
        f'個 player-round {ANCHOR_MARKER}。</p>',
        f'      <p>呢幾樣嘢嘅諗法嚟自 Puyo Puyo Tetris AI「Hoiko」嘅評分項目；個 repo 冇 license，'
        f'所以{SOURCE_MARKER}，每條規則都係我哋自己寫。</p>',
        f'      <p>{RULE_MARKER}'
        '（一個 bag 七粒方塊得 28 格，即係 2.8 行，大部份 I 本來就冇得消四）。'
        '百分比向下捨去到一個小數位。</p>',
        '    </div>',
        '  </div>',
        '</section>',
    ]
    markup = "\n".join(out)
    bad = sorted(set(markup) & SIMPLIFIED)
    if bad:
        raise SystemExit(f"habits_section: simplified glyph(s) {bad} — this report is "
                         "traditional-character Cantonese")
    return markup


def build(facts, report_dir):
    return section(load(report_dir), facts["players"])
