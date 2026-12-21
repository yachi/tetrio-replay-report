"""盤面習慣 — the board-habits section: T and I use, lasting holes, height and broken combos, per player.
The eighth quarantined section (yachi, 2026-12-21: 「1-4」, after reading the Hoiko AI's evaluation terms).

Source: the SESSION's `sim/habit-facts.json` (`pipeline/habits.py`), never facts.json (which supplies only
the player order). Every figure is a count read off the replay simulator's timeline, decoded the way every
replay page decodes it; the habits themselves have no second implementation, so the section mints no claim
ids, carries no ✓ and says so. `check_habits_section.py` is the gate that keeps those sentences in.

Every printed figure is an integer count; nothing is rounded.
"""
import html
import json
import os

from pipeline.claims.build_claims import SIMPLIFIED

FACTS_REL = os.path.join("sim", "habit-facts.json")
NAME = "board-habits"

QUARANTINE_MARKER = "呢節唔屬於信任鏈"
ANCHOR_MARKER = "同 replay 自己記低嘅數一樣"
SOURCE_MARKER = "冇抄佢任何 code"
RULE_MARKER = "一粒 I 只係喺板面有個四行深嘅開放坑而冇消四行先算浪費"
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


def _row(label, n, total=None):
    tail = f" / {total}" if total is not None else ""
    return f"<tr><td>{label}</td><td class=\"hb-num\">{n}{tail}</td></tr>"


def _tab(rows):
    return '    <table class="hb-tab"><tbody>' + "".join(rows) + "</tbody></table>"


def _hole_card(e, slot):
    where = f'm{e["match"]}r{e["round"]}'
    lab = f'{where} 第 {e["lock"]} 粒 {e["piece"]}，留低 {len(e["holes"])} 格窿'
    return "\n".join([
        '      <div class="hb-card">',
        f'        <p><strong>{where}</strong> 第 {e["lock"]} 粒（{html.escape(e["piece"])}）</p>',
        f'        {board(e["board"], e["from_row"], e["placed"], e["holes"], slot, lab)}',
        f'        <p>冚住 <strong>{len(e["holes"])}</strong> 格，兩個 bag 之後仲喺度'
        + (f'；下面有 {e["garbage_rows"]} 行垃圾' if e["garbage_rows"] else "") + '。</p>',
        '      </div>'])


def _combo_card(c, slot):
    where = f'm{c["match"]}r{c["round"]}'
    lab = f'{where} 由第 {c["start"]} 粒起 combo {c["length"]} 粒，第 {c["end_lock"]} 粒 {c["ended_by"]} 斷'
    return "\n".join([
        '      <div class="hb-card">',
        f'        <p><strong>{where}</strong> 由第 {c["start"]} 粒起連消 <strong>{c["length"]}</strong> 粒，'
        f'打出 {c["attack"]} 行</p>',
        f'        {board(c["board"], c["from_row"], c["placed"], [], slot, lab)}',
        f'        <p>第 {c["end_lock"]} 粒（{html.escape(c["ended_by"])}）冇消行，combo 斷；'
        f'嗰陣板面仲有 {c["garbage_rows"]} 行垃圾。</p>',
        '      </div>'])


def _player(i, p):
    slot = i + 1
    T, I = p["waste"]["T"], p["waste"]["I"]
    H, Hh, C = p["holes"], p["height"], p["combos"]
    out = [f'    <h3>{_who(i, p["user"])}</h3>',
           f'    <p>{p["rounds"]} 局，開局 22 粒之後計。</p>',
           '    <h4>T 同 I 點用</h4>',
           _tab([_row("T：打出 T-spin 消行", T["full_tspin"], T["pieces"]),
                 _row("T：mini T-spin 消行", T["mini"], T["pieces"]),
                 _row("T：普通消行", T["plain_clear"], T["pieces"]),
                 _row("T：冇消行", T["no_clear"] + T["spin_no_clear"], T["pieces"]),
                 _row("I：消四行", I["quad"], I["pieces"]),
                 _row("I：<strong>有四行深坑但冇消四行</strong>", I["well_not_quad"], I["pieces"]),
                 _row("I：冇坑，冇得消四行", I["no_well"], I["pieces"])]),
           '    <h4>長命窿</h4>',
           f'    <p>{H["locks_scored"]} 粒喺自己疊嘅部份新開窿，其中 <strong>{H["locks_lasting"]}</strong> 粒'
           f'嘅窿兩個 bag（14 粒）之後仲冚住，加埋 {H["lasting_cells"]} 格。（垃圾行入面嘅窿唔計。）</p>']
    if H["worst"]:
        out.append('    <div class="hb-grid">')
        out += [_hole_card(e, slot) for e in H["worst"]]
        out.append('    </div>')
    out += ['    <h4>太高</h4>',
            _tab([_row("自己疊嘅部份（唔計垃圾）高過 10 行嘅局", Hh["rounds_own_high"], p["rounds"]),
                  _row("　當中輸咗", Hh["rounds_own_high_lost"], Hh["rounds_own_high"]),
                  _row("成個板（連垃圾）高過 15 行嘅局", Hh["rounds_danger"], p["rounds"]),
                  _row("　之後降返 10 行或以下", Hh["rounds_danger_recovered"], Hh["rounds_danger"]),
                  _row("　降返之後贏咗", Hh["rounds_danger_recovered_won"], Hh["rounds_danger_recovered"]),
                  _row("　冇降返但贏咗", Hh["rounds_danger_won"], Hh["rounds_danger"]),
                  _row("　冇降返輸咗", Hh["rounds_danger_lost"], Hh["rounds_danger"])]),
            '    <h4>斷 combo</h4>']
    brk = "、".join(f"{html.escape(k)} {v}" for k, v in sorted(C["breakers"].items(), key=lambda kv: (-kv[1], kv[0])))
    out.append(f'    <p>連消 4 粒或以上嘅 combo 有 {C["runs"]} 次：<strong>{C["broken"]}</strong> 次斷嗰陣板面仲有垃圾，'
               f'{C["clean"]} 次消晒垃圾先停，{C["round_end"]} 次打到局尾。'
               + (f'斷 combo 嗰粒：{brk}。' if brk else "") + '</p>')
    if C["longest"]:
        out.append('    <div class="hb-grid">')
        out += [_combo_card(c, slot) for c in C["longest"]]
        out.append('    </div>')
    return out


def section(data, players):
    if data is None:
        return None
    ps = _order(data, players)
    a = data["anchor"]
    body = []
    for i, p in enumerate(ps):
        body += _player(i, p)
    out = [
        f'<section id="{NAME}">',
        CSS,
        '  <div class="wrap-wide">',
        '    <div class="eyebrow">模擬器推導 · 唔屬於信任鏈</div>',
        f'    <h2 class="section-title">{TITLE}</h2>',
        '',
        '    <div class="method-note">',
        f'      <p><strong>同其他模擬器推導嘅幾節一樣，{QUARANTINE_MARKER}。</strong>'
        '呢節由 replay 模擬器重建嘅板面，逐粒睇四樣習慣：T 同 I 點用、留低嘅窿、疊幾高、combo 點斷。'
        '冇 claim 編號、冇 ✓ 標記，亦冇第二份實作對過。</p>',
        f'      <p>呢幾樣嘢嘅諗法嚟自 Puyo Puyo Tetris AI「Hoiko」嘅評分項目；個 repo 冇 license，'
        f'所以{SOURCE_MARKER}，每條規則都係我哋自己寫。'
        f'逐局嘅粒數、消四行、T-spin 消行同最長 combo，<strong>{a["agree"]} / {a["player_rounds"]}</strong> '
        f'個 player-round {ANCHOR_MARKER}。</p>',
        f'      <p>規則：T 同 I 淨係計開局 22 粒之後；{RULE_MARKER}（一個 bag 七粒方塊得 28 格，即係 2.8 行，大部份 I 本來就冇得消四）。'
        '長命窿 = 一粒落咗之後喺自己疊嘅行（冇垃圾嘅行）新冚住嘅窿，14 粒之後仍然冚住。'
        '斷 combo 淨係計連消 4 粒或以上、停嗰陣板面仍有垃圾。'
        '盤面圖：有色格係嗰粒方塊，紅框係窿，深灰係垃圾。</p>',
        '    </div>',
        '',
        *body,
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
