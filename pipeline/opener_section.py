"""C-Spin 同 DT 砲 — 模擬器推導區，同 forecast 一樣刻意排喺信任鏈之外。

Renders `sim/opener-facts.json`. Everything the forecast section's docstring says about
quarantine applies here word for word and is not repeated: one simulator, no second
independent implementation, therefore no claim ids, no ✓ badges, and nothing merged into
facts.json. `check_opener_section.py` is this section's drift gate.

WHAT THIS SECTION IS FOR. Two openers that the report kept gesturing at without measuring:

    DT 砲 (DT Cannon, 開幕DT砲)  = a T-spin Double THEN a T-spin Triple
    C-Spin                       = a T-spin Triple THEN a T-spin Double

They are the same pair of events in the two orders, which is why one section covers both and
why the ordering table is the section's spine. Order is a property only the simulator knows —
`facts.json` counts `tspin_doubles` and `tspin_triples` but not which came first — so this is
exactly the kind of question the quarantined tier exists to answer.

SIX TABLES, EACH WITH ITS CONTROL. Each table is paired with the thing that says what it is
NOT, because each of these metrics has a way of looking like a finding when it is an artefact:

  ordering      control = exposure. Scored only on rounds holding BOTH spins, so a zero is over
                rounds that had the material for either order — and re-run over the whole
                simulated round as well, so the verified-prefix window cannot manufacture it.
                Its SECOND control is the opener window itself (`_mid_game_note`): every ordering
                count is over spins at lock <= `window_pieces`, which made the unanimity a claim
                about OPENINGS that read exactly like a claim about how these two throw T-spins at
                any point in a round. Scored again after the window they come apart, and the counts
                stay counts — the corpus holds nine such rounds, so a rate there would be a
                percentage over three.
  first bag     control = set choice. The C-Spin name set is genuinely doubtful (`isCSpin`
                selects `Fake C-Spin`, `Secspin` and an `SDPC-Spin` compound), so the answer is
                shown over a narrow and a widest reading of BOTH openers. What is reportable is
                that it does not move.
  slot geometry control = the cross-tab by lines. ~9 in 10 Triples match the wiki window and
                ~1 in 10 Doubles do, which is what a Triple-shaped slot looks like rather than
                what an opener looks like. The section must state that in the same breath as
                the number; rendering the share alone would publish a C-Spin count this data
                cannot support.
  named openers control = the baseline column. Six openers the report names, each against its
                own drawings. `<=N 格` is reached about as often by the openers a player is NOT
                playing, so it discriminates nothing and only an exact match does — the table
                prints both, and the paragraph saying which one to read is load-bearing.
                Openers drawn into the SAME first-bag shape (Mountainous Stacking 1 and 2) keep
                their own rows and carry a warning that they are the same rounds twice.
  donation      control = where the well came from. Every donation in this corpus sits on a
                GARBAGE-derived well, and the oracle board source keeps the engine's own seeded-RNG
                hole columns, which the replay does not record (see oracle-source.ts). So the
                count says the board offered this SHAPE that often and never says which column any
                one donation used. The metric also refuses the naive reading of the technique
                ("the well was filled through the cleared rows"), which is forced by arithmetic —
                a full row needs every column filled — and would fire on most T-spin clears.
                It also splits by the opener window, which is what turns harddrop's filing of the
                technique under `Mid-game T-Spin setups` from a citation into a measurement — and
                on 2026-07-28 the measurement disagrees with the filing, which is why the verdict
                is worded from the numbers.
  STMB cave     control = the two cross-tabs, and neither may be dropped. By DEPTH: a 3-wide gap
                one row deep is a dimple, not a cave. By LINES: the same gap appears under T-spin
                TRIPLES at a HIGHER rate, where it is ordinary TST residue nobody calls a cave.
                A shape that fires more often under the spin the technique is not about is a shape
                test. Its class note is the third: harddrop's own page says the cave "is just Sky
                Prop but with 3 columns wide hole" and shares a variation's shape with Shachiku
                Train, so the count names a family and never STMB Cave. Its window split is the
                section's one POSITIVE result: not one wide gap in the corpus falls inside the
                opener window, so harddrop's `Mid-game T-Spin setups` filing is measured here rather
                than quoted.

The ordering table gained a control of its own when this section grew its fourth: harddrop
files 38 openers under `Triple Double openers`, C-Spin and Honey Cup among them, so
「先 Triple 後 Double」 names a CLASS and never a member. `_class_note` says so directly under
the table that could otherwise be read as a C-Spin count.

`_no_simplified` runs over the finished markup. The prose here is authored in this module
rather than in `prose/*.json`, so it is not covered by any of the loaders' glyph checks, and
reviews have repeatedly caught 净/实/约 slipping into hand-written Cantonese in this repo.
"""
import html
import json
import os

from pipeline import fmt
from pipeline.claims.build_claims import SIMPLIFIED

# Session-scoped, exactly like forecast_section.FACTS_REL: a session with no simulator output
# has no such section, and a hardcoded path would graft one session's numbers into another's
# report — the bug that produced DRIFT on three sessions when the forecast section was added.
FACTS_REL = os.path.join("sim", "opener-facts.json")

# The order the first-bag table's rows are drawn in, narrowest reading first within each opener.
# `any` heads the table because a distance to the C-Spin set means nothing until you know how
# close these boards get to ANY catalogued opener — without it, "6 cells away" reads as a
# statement about the C-Spin when it is mostly a statement about the players.
#
# `any`'s label carries the catalogue's opener COUNT, which is why it is a format string rather
# than a literal: 360 is a property of the pinned upstream commit, and vendoring a newer catalogue
# must move the label with the data instead of leaving a stale number in the one row whose job is
# to say how big the comparison set is.
SET_ROWS = [
    ("any", "全部 {openers} 個定式"),
    ("cspin", "C-Spin（照名揀）"),
    ("cspin_or_tki", "C-Spin 或者 TKI"),
    ("dt_cannon", "DT 砲"),
    ("dt_family", "DT 家族（最闊）"),
]


def facts_path(report_dir):
    """`<session>/sim/opener-facts.json` for the session owning `report_dir`."""
    return os.path.join(os.path.dirname(os.path.abspath(report_dir)), FACTS_REL)


def load(report_dir):
    """The session's opener facts, or None when it has none."""
    path = facts_path(report_dir)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _pct(x1000):
    """x1000 integer -> one-decimal percent string, or an absence.

    None means the quantity had no denominator. It renders as 「—」 and never as 0.0%: a rate
    over nothing is an ABSENCE, and printing zero for it would publish "measured, and the
    effect is exactly nothing" — which this data cannot say. Same rule as `forecast_section._stat`.
    """
    return "—" if x1000 is None else fmt.pct1(x1000, site="opener_section._pct")


def _share(num, den):
    """A floored per-mille share for `_pct`, or None when there is no denominator.

    FLOORS, like `pipeline/fmt.py`, because a printed rate in this report always means "at least
    this much". Returns None rather than 0 for an empty denominator: a breakdown of nothing is an
    ABSENCE and renders as 「—」, while a real zero over a real denominator (a player who scored
    T-spins and donated on none of them) is a measurement and keeps its 0.0%.
    """
    return None if not den else fmt.permille(num, den, "floor", site="opener_section._share")


def _cells(n):
    """A Hamming distance in cells, or an absence when no page shares the board's cell count."""
    return "—" if n is None else f"{n} 格"


def _players(data):
    """Players in a stable order — most C-Spin-ordered rounds first, then by name.

    Sorted rather than taken as emitted, because `emit-opener-facts.ts` walks `loadCases`, and
    the order players appear in the replay files is NOT stable across sessions (the same trap
    `facts.json` documents for `users` / `leaderboard`). An unsorted table would reorder its own
    columns between sessions for no reason a reader could see.
    """
    return sorted(data["ordering"]["players"],
                  key=lambda p: (-p["cspin_order"], p["user"]))


def _mid_game(data):
    """`{user: mid_game}` for the ordering block, or None for an artifact predating the control.

    All-or-nothing on purpose: a table with the post-window trio for one player and 「—」 for the
    other would look like a measured absence when it is a half-upgraded artifact.
    """
    ps = data["ordering"]["players"]
    if not all(isinstance(p.get("mid_game"), dict) for p in ps):
        return None
    return {p["user"]: p["mid_game"] for p in ps}


def _mid_game_note(data):
    """THE control the ordering table never had: the same two orderings scored AFTER the window.

    Every ordering count above it is taken over spins at lock <= `window_pieces`, so 「兩種都有嘅
    回合全部先 Triple 後 Double」 was a statement about OPENINGS that the report gave the reader no
    way to check. It reads identically to a statement about how these two throw T-spins at any point
    in a round, and those mean completely different things about the C-Spin. This paragraph is the
    only thing that separates them, which is why `check_opener_section` demands it beside the table.

    Everything is derived from THIS session — a five-session total here would print the same
    sentence in five reports and be a property of none of them — and everything is a COUNT. The
    post-window denominator is a handful of rounds per session (the corpus has nine), and a
    percentage over three rounds reads far more confident than the data is: the rule 全消 already
    follows for its 3-12 round denominators.
    """
    mg = _mid_game(data)
    if mg is None:
        return ""
    ps = data["ordering"]["players"]
    w = data["window_pieces"]
    dt_in = sum(p["dt_order"] for p in ps)
    both_out = sum(m["rounds_with_both"] for m in mg.values())
    cs_out = sum(m["cspin_order"] for m in mg.values())
    dt_out = sum(m["dt_order"] for m in mg.values())

    lead = (f"<strong>次序表嗰啲數，淨係開局窗入面嘅嘢。</strong>"
            f"次序呢一項數嘅係頭 {w} 手之內落嘅 T-spin，"
            f"所以「先 Triple 後 Double」講嘅係<em>開局</em>點行，"
            f"唔係講呢兩位成個回合掟 T-spin 嘅習慣——兩樣嘢意思差好遠，"
            f"而分得開佢哋嘅方法就係攞同一個次序，去計第 {w} 手<em>之後</em>嗰啲 T-spin，"
            f"即係表入面後面嗰三欄。"
            f"（上面段講「攤開成個模擬回合」係另一回事：嗰個淨係唔要求可核，"
            f"個窗一樣係頭 {w} 手，所以佢答唔到「後尾點」呢條問題。）")

    if not both_out:
        body = (f"呢場第 {w} 手之後，<strong>冇一個回合</strong>同時有 T-spin Double 同 "
                f"T-spin Triple——打到咁後面兩種都齊嘅回合本來就少，可核嗰段又再斬短咗——"
                f"所以呢場<strong>對唔到</strong>：後面兩欄係「量唔到」，唔係 0。")
    else:
        body = (f"呢場第 {w} 手之後有 <strong>{both_out}</strong> 個回合兩種都有："
                f"出現過先 Triple 後 Double 嘅 <strong>{cs_out}</strong> 個，"
                f"出現過先 Double 後 Triple 嘅 <strong>{dt_out}</strong> 個"
                f"（同一個回合可以兩樣都出現過，所以兩個數加埋可以多過個回合數）。")
        if dt_out and not dt_in:
            body += ("窗入面 DT 砲次序係 <strong>0</strong> 個，出咗窗<strong>就唔再係 0</strong>"
                     "——即係話嗰個一面倒係<strong>開局</strong>先有嘅嘢，"
                     "唔係呢兩位打 T-spin 嘅一般習慣。")
        elif dt_out:
            body += ("窗入面同窗外面都有 DT 砲次序，"
                     "所以呢場<strong>分唔出</strong>個次序係咪開局獨有。")
        else:
            body += ("窗外面一樣<strong>冇一個</strong>先 Double 後 Triple，"
                     "所以呢場淨係得一個方向嘅證據——要更多咁樣嘅回合先講得到「開局同中盤唔同」。")

    rate = ("後面嗰三欄<strong>淨係報個數，唔會報比率</strong>："
            + (f"分母得 {both_out} 個回合，" if both_out else "呢場連分母都冇，")
            + "而三幾個回合嘅百分比，睇落會比啲數撐得住嘅自信好多——"
              "同 全消 嗰節唔肯報率係同一個規矩。")
    return lead + body + rate


def _ordering_note(data):
    """The ordering result in words, with the exposure control and the full-round agreement.

    Everything here is DERIVED. An earlier draft of this paragraph said "not one round in any
    session ran the DT order" as prose; that is the kind of sentence that stays in the document
    after the data stops supporting it, so it is computed and the wording follows the numbers.
    """
    ps = data["ordering"]["players"]
    full = data["ordering_full_round"]["players"]
    both = sum(p["rounds_with_both"] for p in ps)
    cs = sum(p["cspin_order"] for p in ps)
    dt = sum(p["dt_order"] for p in ps)
    scored = sum(p["rounds_scored"] for p in ps)
    both_f = sum(p["rounds_with_both"] for p in full)
    dt_f = sum(p["dt_order"] for p in full)
    cs_f = sum(p["cspin_order"] for p in full)

    if not both:
        return ("呢個 session 冇任何一個回合<em>同時</em>有 T-spin Double 同 T-spin Triple，"
                "所以次序呢一項<strong>量唔到</strong>——冇材料就唔會有次序，"
                "而唔係話兩個定式都冇出現過。")

    lead = (f"可核嗰段入面，有 <strong>{both}</strong> 個回合"
            f"（全部 {scored} 個入面）同時有 T-spin Double 同 T-spin Triple，"
            "即係話呢啲回合本身有足夠材料行任何一個次序。")
    if dt == 0 and cs == both:
        body = (f"而 <strong>{both} 個全部都係先 Triple 後 Double</strong>，"
                f"即係 C-Spin 嗰個次序；行 DT 砲次序嘅係 <strong>0</strong> 個。"
                "呢個唔係「差唔多」，係完全冇重疊。")
    else:
        body = (f"其中先 Triple 後 Double（C-Spin 次序）有 <strong>{cs}</strong> 個，"
                f"先 Double 後 Triple（DT 砲次序）有 <strong>{dt}</strong> 個。")

    # The window is the obvious confound: the verified prefix is short, so an ordering result
    # could be an artefact of only ever seeing the first ~20 locks. Re-running over the whole
    # simulated round is the check.
    #
    # What has to agree is the SPLIT, not the counts. Dropping the verification requirement adds
    # exposure — more rounds qualify — so the counts SHOULD move, and an earlier version of this
    # branch read that expected growth as a disagreement and printed "so how long you look
    # matters", which is the opposite of what the wider window shows. The question the control
    # asks is whether the separation survives more exposure.
    if both_f == both and cs_f == cs and dt_f == dt:
        window = ("攤開成個模擬回合（唔限可核嗰段）計多次，逐個數都一模一樣，"
                  "所以呢個結果唔係「可核嗰段太短、睇唔到後面」整出嚟嘅。")
    elif dt_f == 0 and cs_f == both_f:
        window = (f"攤開成個模擬回合（唔限可核嗰段）再計一次，就有 {both_f} 個回合兩種都有——"
                  f"睇長咗自然多咗回合入圍——但係<strong>分家嘅方式一模一樣</strong>："
                  f"C-Spin 次序 {cs_f} 個、DT 砲次序<strong>依然係 0</strong> 個。"
                  "即係話呢個零唔係可核嗰段太短睇漏咗後面，睇多啲反而更加乾淨。")
    else:
        window = (f"攤開成個模擬回合（唔限可核嗰段）計多次：{both_f} 個回合兩種都有，"
                  f"C-Spin 次序 {cs_f} 個、DT 砲次序 {dt_f} 個。"
                  "同可核嗰段唔一樣，所以睇幾長本身有影響，兩組數要一齊睇。")
    return lead + body + window


def _first_bag_note(data):
    """Whether the first-bag answer moves between the narrow and the widest name set."""
    sets = data["catalogue"]["sets"]
    players = data["first_bag"]["players"]

    def agg(key):
        mins = [p["nearest"][key]["min_cells"] for p in players
                if p["nearest"][key]["min_cells"] is not None]
        return (min(mins) if mins else None,
                sum(p["nearest"][key]["within_threshold"] for p in players))

    near = data["near_cells"]
    c_min, c_in = agg("cspin")
    ct_min, ct_in = agg("cspin_or_tki")
    d_min, d_in = agg("dt_cannon")
    df_min, df_in = agg("dt_family")

    # Reported per opener, not as one verdict. Collapsing them hid the interesting case: on
    # 2026-07-22 the C-Spin answer is identical across both readings while the DT answer moves
    # (one board lands 4 cells from a DT-family page that the narrow set does not contain), and
    # a single "the answer moved" sentence made the stable half look unstable too.
    # The verdict tracks the REPORTABLE quantity — how many rounds land within the threshold —
    # not the minimum distance. The minimum legitimately moves when a wider set simply contains
    # more pages to be near; judging on it made 2026-08-09 read as "the answer moved" when both
    # readings put zero rounds inside the threshold, i.e. when nothing reportable had changed.
    # A moved minimum that leaves the count alone is said as the smaller thing it is.
    def verdict(subject, n_in, w_in, n_min, w_min):
        if n_in != w_in:
            return f"{subject}闊咗之後個答案有郁，所以要連住佢係邊個集出嚟先講得通"
        if n_min != w_min:
            return f"{subject}窄定闊都係同一個答案（最近嗰版遠近唔同咗，但 {near} 格以內嘅回合數一樣）"
        return f"{subject}窄定闊都係同一個答案"

    stable = (verdict("C-Spin ", c_in, ct_in, c_min, ct_min) + "；"
              + verdict("DT ", d_in, df_in, d_min, df_min))
    return (
        f"「最近」係<strong>逐格數唔同</strong>（Hamming），"
        f"淨係同格數一樣嘅定式頁比，正著同反轉都比。"
        f"揀邊啲頁做「C-Spin」同「DT 砲」本身就係一個判斷，所以呢度<strong>窄同闊兩種讀法都報</strong>："
        f"C-Spin 照名揀得 {sets['cspin']['openers']} 個定式（{sets['cspin']['pages']} 頁），"
        f"加埋 TKI 就 {sets['cspin_or_tki']['openers']} 個（{sets['cspin_or_tki']['pages']} 頁）；"
        f"DT 砲照名揀 {sets['dt_cannon']['openers']} 個（{sets['dt_cannon']['pages']} 頁），"
        f"闊到「個名有 DT」就 {sets['dt_family']['openers']} 個（{sets['dt_family']['pages']} 頁）。"
        f"{stable}——C-Spin 最近 {_cells(c_min)}／{_cells(ct_min)}，"
        f"DT 最近 {_cells(d_min)}／{_cells(df_min)}，"
        f"{near} 格以內嘅回合數係 {c_in}／{ct_in} 同 {d_in}／{df_in}。"
    )


def _coverage_note(data):
    """The caveat that bounds every first-bag null, stated as a limit of the DATA."""
    sets = data["catalogue"]["sets"]
    names = sets["cspin"]["names"]
    listed = "、".join(html.escape(n.split("{")[0].strip()) for n in names) if names else "冇"
    return (
        "<strong>呢個零係俾定式庫嘅覆蓋率封住嘅，唔係俾比對程式封住。</strong>"
        f"照個名揀出嚟嘅所謂「C-Spin」頁得 {sets['cspin']['openers']} 個定式，"
        f"而且個個都可疑：{listed}——"
        "第一個自己個名就叫「假」（偽TKI），第二個係名尾啱啱好有嗰幾個字母，"
        "第三個係一版夾埋八個名嘅合併頁。"
        "所以呢一格數講得出嘅係「唔係<em>呢啲</em>頁」，"
        "<strong>永遠唔係「冇打過 C-Spin」</strong>。"
        "要講到後者，要嘅係更闊嘅定式庫（或者由 J、L 搭蓋冚單格井去<em>窮舉</em>成個家族），"
        "唔係更好嘅比對程式——比對程式已經逐頁餵返自己、認得返鏡像、"
        "亂砌嘅板認唔出、差一行嘅板一定更遠。"
    )


def _slot_note(data):
    """THE control. This paragraph is why the share may be printed at all."""
    rows = {r["lines"]: r for r in data["slot_geometry"]["rows"]}
    three, two = rows.get(3), rows.get(2)
    total = sum(r["n"] for r in data["slot_geometry"]["rows"])
    if not three or three["share_x1000"] is None or not two or two["share_x1000"] is None:
        return ("呢個 session 可核嘅 T-spin 唔夠，砌唔到對照，所以呢個表只係列數，"
                "唔可以攞嚟講定式。")
    return (
        f"<strong>睇個對照，唔好淨係睇 {_pct(three['share_x1000'])}。</strong>"
        f"消三行嘅 T-spin 有 {_pct(three['share_x1000'])} 撞到 wiki 個槽位，"
        f"但消兩行嘅只有 {_pct(two['share_x1000'])}。"
        f"兩個數擺埋一齊講嘅係：呢個測試分得出「三行定兩行」，分唔出「係咪 C-Spin 開局」——"
        "T-Spin Triple 本來就要一隻直放嘅 T 塞入一條有蓋單格井，"
        "個形就係咁，同用邊個開局打出嚟冇關係。"
        f"所以呢 {total} 個可核 T-spin 入面撞到槽位嗰啲，"
        "<strong>唔可以當成 C-Spin 嘅次數</strong>，只可以當成「個窿位嘅形同 wiki 畫嘅一樣」。"
    )


def _class_note(data):
    """THE control on the ordering table, and the reason its zero may not be read as a C-Spin count.

    `cspin_order` counts "a T-spin Triple before a T-spin Double in the opener". harddrop keeps a
    category for exactly that shape, and C-Spin is one member of it — so the number identifies the
    CLASS and cannot name which member was played. Every figure is read out of the artifact, so
    widening the category upstream moves this paragraph with it.
    """
    cls = data.get("ordering_class")
    if not cls:
        return ""      # an artifact predating the control: no box, rather than an empty one
    members = cls["members"]
    named = [n for n in ("C-Spin", "Honey Cup", "Stray Cannon", "Mountainous Stacking")
             if n in members]
    return (
        "<strong>上面個數講嘅係一個「類」，唔係一個定式。</strong>"
        f"harddrop 自己有個分類叫 <code>{html.escape(cls['name'])}</code>，"
        f"入面有 <strong>{cls['openers']}</strong> 個定式，"
        f"全部都係<em>先 Triple 後 Double</em> 開局——"
        f"{'、'.join(html.escape(n) for n in named)} 都喺入面。"
        "所以「先 Triple 後 Double」呢個次序<strong>分得出呢一類同 DT 砲</strong>，"
        "但係<strong>分唔出呢一類入面邊個定式</strong>："
        "如果成晚打嘅係 Honey Cup，上面個表一模一樣會咁樣寫。"
        "下面第四個表就係用開局個板嘅形去分呢一類入面邊個。"
        # BOTH directions, because stating only the over-count is a sentence stronger than its
        # evidence. THE UNDER-COUNT RESTS ON ONE DOCUMENTED CONTINUATION, NOT SIX. An earlier
        # revision of this sentence said harddrop lists six continuations that are not a Double;
        # reading the page's wikitext (oldid 42266) rather than its table of contents, that is
        # false. 「T-Spin Triple and Imperial Cross」 does say you 「replace the T-Spin Double with
        # a T-Spin Triple or Imperial Cross」 — that one is real. But 「LST Stacking」 and 「T-Spin
        # Triple Tower」 both describe what happens AFTER a T-Spin Double, and 「Trinity / STSD」
        # branches on whether the TSD was done beforehand, so all three still fire this column.
        # The honest under-count is that one continuation plus the article's own 「usually」.
        "反過嚟講都要講清楚：harddrop 嗰版 C-Spin 自己寫個 Triple「<em>usually</em> followed by a "
        "T-Spin Double」——即係個 Double 唔係定義嘅一部分；"
        "而佢列嘅接法入面，「T-Spin Triple and Imperial Cross」係明寫住"
        "「<em>replace the T-Spin Double with</em> a T-Spin Triple or Imperial Cross」。"
        "所以呢個次序<strong>兩邊都唔準</strong>——"
        "數多咗（成類定式都會中），亦都數少咗（行呢個接法就永遠唔會出到個 Double）。"
    )


def _named_note(data):
    """The named-opener table's own controls: the baseline, the lock counts, and the aliases."""
    no = data.get("named_openers")
    if not no:
        return ""
    boards = no["boards"]
    by = boards["by_locks"]
    locks = "、".join(f"{k} 手 {v} 個" for k, v in sorted(by.items()))

    # The baseline is the whole reason `exact` may be printed and `≤N 格` may not be read as a hit
    # rate. Summed over players so the paragraph states the comparison it is making.
    tot_exact = sum(p["exact"] for o in no["openers"] for p in o["players"])
    tot_within = sum(p["within_threshold"] for o in no["openers"] for p in o["players"])
    base_within = sum(p["baseline"]["within_threshold"] for o in no["openers"]
                      for p in o["players"])
    aliases = [o for o in no["openers"] if o["occupancy_aliases"]]
    alias_line = ""
    if aliases:
        pairs = "、".join(
            f"{html.escape(o['wiki'])} 同 {html.escape('、'.join(o['occupancy_aliases']))}"
            for o in aliases[:1])
        alias_line = (
            f"另外要留意：{pairs} 開局個形<strong>一模一樣</strong>——"
            "佢哋分別喺邊隻棋擺入 hold，而「有格／冇格」嘅圖睇唔到呢樣嘢，"
            "所以嗰兩行嘅數<strong>係同一批回合</strong>，唔可以加埋一齊。")

    return (
        f"開局落到第 6 手同第 7 手都會影相：留一隻棋喺 hold 嘅定式，成個 bag 行完得 <strong>6</strong> "
        f"手落咗地（24 格），冇留嘅就 <strong>7</strong> 手（28 格）。"
        f"呢個 session 影到 {boards['total']} 個乾淨開局板（{locks}）。"
        f"每個定式淨係同<em>佢自己畫嗰個手數</em>嘅板比——"
        f"用 28 格嘅板去撞一版 24 格嘅圖，點都撞唔到，"
        f"嗰個唔係「冇打過」，係<strong>由頭到尾冇比過</strong>。"
        f"<strong>睇「一模一樣」嗰欄，唔好睇「≤{data['near_cells']} 格」。</strong>"
        f"括號入面係<em>對照</em>：同一批板去撞<em>其他</em>定式嘅結果"
        f"（對照嗰堆圖多好多，所以要比嘅係<em>有冇分別</em>，唔係比大細）。"
        f"逐格數唔同 ≤{data['near_cells']} 格嘅有 {tot_within} 次，對照有 {base_within} 次——"
        f"即係話呢個門檻<strong>撞邊個定式都撞得到</strong>，分唔到嘢；"
        f"一模一樣嘅有 {tot_exact} 次，而對照喺好多行都係 <strong>0</strong>，"
        f"所以「一模一樣」先至係分得到嘢嗰欄。"
        f"「兌現」係指嗰啲形撞啱嘅回合，後來喺可核嗰段真係打出咗個定式應許嘅嘢。"
        + alias_line
    )


def _named_table(data):
    """One row per named opener; per player, the exact-match count with its baseline, and the
    delivered count. `—` where an opener has no outcome this pipeline can verify (PCO's payoff is
    a perfect clear, and only `facts.json` may be trusted for that — see `_pco_note`)."""
    no = data["named_openers"]
    ps = _players(data)
    head = ["<th>定式</th>", "<th>畫喺第幾手</th>", "<th>圖出處</th>"]
    for p in ps:
        u = html.escape(p["user"])
        head.append(f"<th>{u} 一模一樣（對照）</th>")
        head.append(f"<th>{u} 兌現</th>")
    rows = []
    for o in no["openers"]:
        per = {p["user"]: p for p in o["players"]}
        drawn = "、".join(f"{n} 手" for n in o["drawn_at_locks"]) or "—"
        src = o["pages"]
        # says WHICH source could have produced a hit, so a null is attributable
        if src["catalogue_clean"]:
            where = f"wiki {src['wiki_fields']} + 定式庫 {src['catalogue_clean']}"
        elif src["catalogue_named"]:
            where = f"wiki {src['wiki_fields']}（定式庫有 {src['catalogue_named']} 版，冇一版用得）"
        else:
            where = f"wiki {src['wiki_fields']}（定式庫冇收）"
        label = html.escape(o["wiki"])
        if o["occupancy_aliases"]:
            label += ' <span class="mono">＝</span> ' + html.escape(
                "、".join(o["occupancy_aliases"]))
        cells = [f"<td>{label}</td>",
                 f'<td class="mono">{drawn}</td>',
                 f"<td>{where}</td>"]
        for p in ps:
            q = per.get(p["user"])
            if q is None:
                cells.append('<td class="mono">—</td><td class="mono">—</td>')
                continue
            got = q["matched_and_delivered"]
            deliver = "—" if got is None else f"{got}／{q['matched_rounds']}"
            cells.append(f'<td class="mono">{q["exact"]}（{q["baseline"]["exact"]}）</td>'
                         f'<td class="mono">{deliver}</td>')
        rows.append("          <tr>" + "".join(cells) + "</tr>")
    return head, rows


def _pco_note(data):
    """PCO is the one opener defined by an EVENT rather than a picture, so it splits into two
    questions with two different sources — and the note's job is to keep them apart.

    HOW MANY perfect clears is `facts.json`, twice-extracted and Dafny-proved (the report's own 全消
    section). WHEN each one landed is this simulator, and the only thing that licenses printing it
    is that its per-round COUNT was checked against the replay's own counter, every round. That
    check is printed here rather than asserted, because a timing figure whose count nobody compared
    is a number with nothing behind it.

    The note renders whatever it has: a session whose artifact predates `perfect_clear_timing` still
    gets the count and the ceiling, and one whose check failed gets the count and a sentence saying
    the timing is not established — never a quiet omission.
    """
    spc = data.get("session_perfect_clears")
    if not spc:
        return ""
    per = spc["per_player"]
    total = sum(per.values())
    pco = next((o for o in data["named_openers"]["openers"] if o["key"] == "pco"), None)
    matched = sum(p["exact"] for p in pco["players"]) if pco else 0
    delivered = sum(p["matched_and_delivered"] or 0 for p in pco["players"]) if pco else 0
    counts = "、".join(f"{html.escape(u)} <strong>{n}</strong> 次" for u, n in per.items())

    if total == 0:
        verdict = ("即係話<strong>今晚一個 Perfect Clear 都冇出過</strong>——"
                   f"所以就算開局個形撞啱 {matched} 次，"
                   "都<strong>冇一次真係做成個 PCO</strong>。形似唔等於打得成。")
    else:
        verdict = (f"開局個形撞啱 {matched} 次，而成晚 Perfect Clear 有 {total} 次——"
                   "呢兩個數係上限同下限嘅關係，唔可以當成同一件事。")

    timing = data.get("perfect_clear_timing")
    when = ""
    if timing and total:
        chk = timing["check"]
        win = timing["pco_window_locks"]
        if not chk["agrees"]:
            when = ("至於<strong>幾時</strong>出到——呢個 session 模擬器數到嘅次數同 "
                    f"<code>.ttrm</code> 本身嗰個數<strong>對唔上</strong>"
                    f"（{chk['rounds_agreeing']}／{chk['checked']} 個回合啱），"
                    "所以呢度<strong>唔會登住個時間</strong>。")
        else:
            inwin = sum(p["within_pco_window"] or 0 for p in timing["players"])
            spread = "、".join(
                f"{html.escape(p['user'])} 落喺第 "
                + "、".join(f"{k}" for k in sorted((p["by_piece"] or {}), key=int)) + " 手"
                for p in timing["players"] if p["by_piece"])
            when = (
                "「有冇」同「幾時」係兩個問題，兩個來源。<strong>幾時</strong>要靠模擬器答，"
                "而佢喺呢度講得出聲，係因為佢<strong>逐個回合</strong>嘅全消次數同 "
                f"<code>.ttrm</code> 本身嗰個數對過：{chk['rounds_agreeing']}／{chk['checked']} "
                f"個回合啱，全場 {chk['perfect_clears_sim']} 對 {chk['perfect_clears_replay']} 次。"
                f"對到之後見到嘅係：{spread}。harddrop 畫 PCO 嘅死線係<strong>頭 {win} 手</strong>，"
                f"而呢 {total} 次入面得 <strong>{inwin}</strong> 次趕得切——"
                + ("即係話呢啲全消<strong>基本上係中盤打出嚟</strong>，唔係開局定式嘅成果。"
                   if not inwin else
                   f"其中形又撞啱、時間又趕得切嘅有 <strong>{delivered}</strong> 次，"
                   "淨係嗰啲先算真係行完個 PCO。"))

    return (
        "<strong>Perfect Clear Opener 同其他五個唔同：佢係用「結果」定義嘅</strong>，"
        "唔係用個形——harddrop 自己寫嘅係「頭 4 行（10 手）之內清空個板」。"
        "而「有冇 Perfect Clear」呢樣嘢<strong>唔使靠模擬器</strong>："
        "兩個獨立 parser 都係直接由 <code>.ttrm</code> 讀 <code>clears.allclear</code> 入 "
        f"<code>facts.json</code>。今個 session 讀到嘅係：{counts}。{verdict}{when}"
    )


def _note_block(text):
    """A method-note paragraph, or nothing when the note has nothing to say.

    A note that renders as an empty box reads as "we looked and found nothing"; a note that is
    absent reads as "this session's artifact predates the check", which is the truth for an
    opener-facts.json written before these controls existed.
    """
    return [] if not text else ['    <div class="method-note"><p>' + text + '</p></div>']


def _named_block(data):
    """The fourth table, or nothing at all when the artifact predates it.

    Returned as a list so an older `opener-facts.json` renders the three original tables and no
    empty heading — the same rule the section already follows for a session with no simulator
    output. A heading with no table under it reads as "we measured this and found nothing".
    """
    if not data.get("named_openers"):
        return []
    no = data["named_openers"]
    prov = no.get("provenance") or []
    pages = "、".join(html.escape(p["page"]) for p in prov)
    pco = _pco_note(data)
    return [
        '',
        '    <h3>四 · 六個具名定式，逐個對開局個板</h3>',
        '    <div class="method-note">',
        f'      <p>上面三個表講嘅係 C-Spin 同 DT 砲。呢個表問嘅係另一條問題：'
        f'<strong>開局個板究竟同邊個定式一模一樣</strong>。'
        f'比對用嘅圖有兩個出處——社群定式庫（{no["catalogue_pages"]} 版），'
        f'同埋 harddrop wiki 自己畫嗰啲（{pages}）。'
        f'兩個都要，因為定式庫入面得 {no["catalogue_pages_clean"]} 版'
        f'（{no["catalogue_pages"]} 版入面）冇整行滿嘅——'
        f'一行滿咗嘅圖係「教學圖」，真實開局<em>消過行就唔會係開局</em>，'
        f'所以嗰啲圖同真板<strong>永遠撞唔到</strong>。TKI-3 就係咁：'
        f'定式庫收咗佢 12 版，冇一版用得。</p>',
        '      <p>' + _named_note(data) + '</p>',
        '    </div>',
        *_table(*_named_table(data)),
        *_note_block(pco),
    ]


def _anchor_note(data):
    """THE DENOMINATOR ANCHOR — the one control in this section that reaches outside the simulator,
    and the only reason these two tables' 「全局」 columns may be printed at all.

    Every other note here narrows what a count may be READ as. This one changes where a number came
    FROM: the replay keeps its own per-kind T-spin counters, both extractors read them into
    facts.json, and `emit-opener-facts.ts` compares them per player-round against what the oracle
    derived. So 可核 T-spin 消行 stops being a simulator-only figure and becomes a subset of a total
    the trust chain already carries.

    The paragraph must keep BOTH halves. Printing the agreement without "分子照舊隔離" would read as
    the whole section having been verified, which is exactly what has not happened — the numerators
    (which clear was a donation, which was a cave) still have one implementation and no second
    source. `check_opener_section` fails when either half goes missing.

    Empty when the artifact predates the anchor, and when the check did NOT hold: a coverage figure
    over a denominator no counter agrees with is a ratio with nothing behind it, and the columns it
    would explain are emitted as null in that case anyway.
    """
    dn = data.get("donation") or {}
    ck = dn.get("counter_anchor")
    if not ck or not ck.get("agrees"):
        return ""
    cov = _pct(_share(ck["tspin_clears_scored"], ck["tspin_clears_replay"]))
    return (
        "<strong>個分母而家有第二個來源，分子冇。</strong>"
        "呢兩個表數嘅係「可核嗰段」入面嘅 T-spin 消行，而「全局」嗰欄係"
        "<em>replay 自己數</em>嘅——<code>tspindoubles</code> 同佢七個兄弟，"
        "<code>extract.py</code> 同 <code>extract2.ts</code> 兩個抽取器各自讀入 "
        "<code>facts.json</code>，所以嗰個數本身已經喺信任鏈入面。"
        f"逐個玩家回合、逐種消行對過："
        f"<strong>{ck['rounds_agreeing']}／{ck['checked']}</strong> 個回合全中，"
        f"全場 <strong>{ck['tspin_clears_sim']}</strong> 個對 "
        f"<strong>{ck['tspin_clears_replay']}</strong> 個。"
        f"即係話個分母唔再係模擬器自己講嘅數，可核嗰段覆蓋咗其中 <strong>{cov}</strong>。"
        "<strong>但係分子照舊隔離</strong>——邊一次算捐窿、邊一次算窿，"
        "依然淨係得呢一個模擬器講，所以呢一節仍然冇 claim id、冇 ✓ 章。"
    )


def _dual_engine_note(data, metric):
    """THE SECOND ENGINE, and the reason its headline rate is never the sentence.

    A quarantined metric's other route into the trust chain is a second independent implementation.
    Two engines exist and share no code, so their verdicts on the same lock are compared — but both
    verdicts are RARE, so the overall agreement rate is negatives agreeing with negatives and
    measures the substrate rather than the metric. Split by the oracle's own verdict and the two
    tables come apart completely: the cave agrees on every positive in range, the donation on a
    quarter of them. Both sentences are written from `agreement_on_positives`, and the overall rate
    is quoted beside it only so a reader who has seen 96.7% somewhere knows what it was.

    Neither result takes anything out of quarantine, and the paragraph says so: the comparison
    reaches under half the scored clears, because the hand-port verifies a far shorter prefix.

    Empty when the artifact predates the check, and when nothing positive is in range — a check with
    no positive to agree about is decorative and must not be printed as perfect agreement.
    """
    blk = (data.get(metric) or {}).get("dual_engine")
    if not blk:
        return ""
    m = blk["cave" if metric == "stmb_cave" else "donation"]
    pos = m["agreement_on_positives"]
    if not pos:
        return ""
    hit, n = pos
    reach = _pct(_share(blk["locks_comparable"], blk["locks_scored"]))
    scope = (f"呢個對照淨係去到 <strong>{blk['locks_comparable']}／{blk['locks_scored']}</strong>"
             f"（{reach}）個可核 T-spin —— hand-port 自己可核嗰段短好多，"
             "去唔到嘅位就冇得對。")
    if hit == n:
        head = (f"<strong>呢個數係全節唯一一個俾第二個獨立實作對過嘅。</strong>"
                f"兩個引擎（vendored Triangle 同手寫嗰個 hand-port）完全冇共用過 code，"
                f"逐個 lock 各自睇自己塊板：認得出嘅 <strong>{n}</strong> 次，"
                f"<strong>兩邊全部一樣</strong>，一個分歧都冇。")
        tail = (f"所以呢個唔係「已經核實」，係「有 {n} 次俾人對過」——"
                "數目細，而且淨係得一半範圍，所以呢個表一樣留喺隔離區。")
    else:
        head = (f"<strong>第二個引擎對唔上。</strong>"
                f"兩個引擎逐個 lock 對過，oracle 話係嘅 <strong>{n}</strong> 次入面，"
                f"另一個引擎<strong>得 {hit} 次同意</strong>"
                f"（另一邊反過來多認 {m['other_only']} 次）。")
        tail = ("所以呢個表<strong>冇</strong>第二個實作撐住，"
                "同上面錨咗嘅分母唔同級數 —— 分歧落喺邊，同垃圾窿嗰條欄係同一個問題。")
    overall = m["agreement_overall"]
    warn = (f"<strong>唔好睇「成體 {_pct(_share(overall[0], overall[1]))} 啱」嗰個數</strong>"
            f"——嗰 {overall[0]} 次入面有 {m['both_no']} 次係兩邊都話「唔係」，"
            "咁樣量緊嘅係塊板嘅底，唔係呢個 metric。")
    return head + warn + scope + _board_split_note(blk, metric) + tail


def _board_split_note(blk, metric):
    """WERE THE TWO ENGINES LOOKING AT THE SAME BOARD? — the sentence that makes the figure above
    readable, and it says a different thing for each table.

    `agreement_on_positives` states that the two engines disagree about seven donations in ten. It
    does not say whether they disagree about what a donation IS or about what was on the board. Split
    the oracle's positives by cell-for-cell board equality and the donation resolves completely —
    every positive on an identical board agrees, almost none of the rest — so the disagreement is the
    board, which is `oracle-source.ts`'s garbage-hole problem showing through rather than a wobble in
    the predicate. That is a materially different (and more useful) statement than the raw 9/43.

    The cave's split says something else and MUST NOT be worded like the donation's: its verdict
    survives boards that differ, which is robustness, not correctness. Printing "13 of 13 agreed"
    without saying the boards differed would read as thirteen independent confirmations.

    Empty when the artifact predates the split, or when the metric has no positive in range.
    """
    split = (blk.get("board_split") or {}).get("cave" if metric == "stmb_cave" else "don")
    if not split or "locks_same_board" not in blk:
        return ""
    same, cmp_ = blk["locks_same_board"], blk["locks_comparable"]
    ps, pd = split["positives_same_board"], split["positives_diff_board"]
    as_, ad = split["agree_same_board"], split["agree_diff_board"]
    if ps + pd == 0:
        return ""
    base = (f"<strong>兩個引擎有冇睇緊同一塊板？</strong>"
            f"可比嘅 {cmp_} 個 lock 入面，"
            f"淨係 <strong>{same}</strong> 個（{_pct(_share(same, cmp_))}）兩邊逐格一模一樣，"
            "上面每個數都要放喺呢個前提入面睇。")
    if metric == "stmb_cave":
        return base + (f"呢個表嘅 {ps + pd} 次入面，板一樣嗰 {ps} 次兩邊同意 {as_} 次，"
                       f"板唔一樣嗰 {pd} 次<strong>照樣同意 {ad} 次</strong>——"
                       "即係呢個判斷<strong>頂得住</strong>塊板有差異，"
                       "咁係穩陣，唔等於啱：唔好當佢係多咗幾次獨立確認。")
    return base + (f"而呢個表嘅分歧，拆開嚟就見到係<strong>塊板</strong>唔係個定義："
                   f"板一樣嗰 {ps} 次，兩邊同意 <strong>{as_}</strong> 次；"
                   f"板唔一樣嗰 {pd} 次，就淨係同意 {ad} 次。"
                   "兩個引擎唔係對「乜嘢先算捐窿」有分歧，"
                   "係對塊板有分歧——同垃圾窿嗰條欄同一個源頭。")


def _cave_anchor_note(data):
    """The same anchor, restated at the table that also carries the columns.

    Short rather than a repeat of `_anchor_note`, because the two tables sit in one section and the
    long form is three paragraphs up — but it may not be dropped, and it may not lose either half.
    A reader who reaches table six first would otherwise see 「全局 TSD（replay 自己數）」 with no
    statement of what is anchored and what is not.
    """
    sc = data.get("stmb_cave") or {}
    ck = sc.get("counter_anchor")
    if not ck or not ck.get("agrees"):
        return ""
    tc = sc.get("triple_control") or {}
    rep = tc.get("tspin_triples_replay")
    triples = ("" if rep is None else
               f"下面消三行嗰個對照組一樣："
               f"{tc['tspin_triples_scored']} 個可核，replay 自己數係 {rep} 個。")
    return (
        "<strong>呢個表個分母同樣錨咗 replay 自己數嘅 counter</strong>"
        f"（逐個回合對過，{ck['rounds_agreeing']}／{ck['checked']} 全中，"
        "詳情見上面捐窿表下面嗰段）。" + triples
        + "<strong>分子一樣照舊隔離</strong>——「底下有幾闊」係呢個模擬器自己睇塊板睇返嚟嘅，"
        "冇第二個實作對得住，所以呢個表一樣冇 claim id、冇 ✓ 章。"
    )


def _donation_note(data):
    """THE control on the donation table: where the well came from, and what the board source
    cannot say about it.

    Every figure is read out of THIS session's artifact. The one constant is a property of the
    board source and not of any session: the garbage hole columns are the engine's seeded-RNG
    ones, which the replay does not record (see `oracle-source.ts`). Until 2026-12-04 this
    paragraph quoted a 97-of-103 disagreement with 「ige-recorded」 columns, which compared
    against the sender's piece position, not a hole.

    Returns "" when the session donated nothing: a caveat about which column a donation used has
    nothing to bound when there are no donations, and `check_opener_section` asks for this
    paragraph under exactly the same condition.
    """
    dn = data.get("donation")
    if not dn:
        return ""
    total = sum(p["donations"] for p in dn["players"])
    if not total:
        return ""
    gb = sum(p["garbage_derived_well"] for p in dn["players"])
    sb = sum(p["self_built_well"] for p in dn["players"])
    # Worded from the numbers, never asserted: "all of them are garbage-derived" is the finding on
    # this corpus, and the sentence has to follow the data the day a self-built well appears.
    if sb == 0 and gb == total:
        prov = (f"呢場 {total} 次捐窿，條井<strong>全部都係垃圾行留低嘅窿</strong>，"
                "冇一次係自己砌返嚟嘅 Tetris 井。")
    else:
        prov = (f"呢場 {total} 次捐窿入面，{gb} 次條井係垃圾行留低嘅，"
                f"{sb} 次係自己砌返嚟嘅。")
    return (
        "<strong>呢個數要連「條井邊度嚟」一齊睇。</strong>" + prov
        + "而<strong>垃圾窿嗰條欄係模擬器用遊戲自己嘅種子計返出嚟，replay 本身冇記低</strong>"
        "（見 <code>oracle-source.ts</code>）。"
        "所以呢個數講得出「有捐窿呢個形」，<strong>講唔出「捐嗰條井係邊條」</strong>。"
    )


def _donation_window_note(data):
    """WHERE in the round the donations fell — harddrop's own filing of the technique, measured.

    harddrop keeps Donation under `Mid-game T-Spin setups`. That is a citation, and a citation is
    not a measurement: until the lock index was carried out of the simulator, this table could not
    say whether the corpus agreed with the page it came from. It now can, per session — and on
    2026-07-28 it does NOT, which is the reason the verdict is worded from the numbers instead of
    written down once.

    Empty when the session donated nothing (a split of nothing is an absence, and `check_opener_
    section` asks for this paragraph under the same condition) and when the artifact predates the
    split.
    """
    dn = data.get("donation")
    if not dn or dn.get("opener_window_pieces") is None:
        return ""
    w = dn["opener_window_pieces"]
    ino = sum(p["in_opener"] for p in dn["players"])
    mid = sum(p["mid_game"] for p in dn["players"])
    if not ino + mid:
        return ""
    if not ino:
        verdict = ("即係話呢場<strong>冇一次</strong>係開局打出嚟嘅，全部都係中盤先出現，"
                   "同 harddrop 收佢入嗰個分類啱。")
    elif mid > ino:
        verdict = "大部分都係開局之後先出現，同 harddrop 收佢入嗰個分類啱。"
    else:
        verdict = ("呢場反而係<strong>開局嗰邊多</strong>——所以 harddrop 個分類係一個「通常」，"
                   "唔係一條定律，而呢一格數就係度返佢啱唔啱嘅嘢。")
    return (
        "<strong>捐窿係開局招定係中盤招，呢度係度出嚟嘅，唔係抄返個分類。</strong>"
        "harddrop 自己將捐窿收喺 <code>Mid-game T-Spin setups</code> 入面，"
        f"而呢場 {ino + mid} 次捐窿，落喺頭 {w} 手（開局窗）之內嘅有 <strong>{ino}</strong> 次，"
        f"之後嘅有 <strong>{mid}</strong> 次。{verdict}"
        "（呢兩欄同上面次序表最後嗰幾欄用嘅係同一條界，所以兩個表講緊同一個「開局」。）"
    )


def _donation_table(data):
    """One row per player: how many verified T-spin clears were scored, how many of them were
    donations, and the two splits — whose well it was, and what the plug cost.

    A player with no donation gets 「—」 across the whole breakdown rather than a row of zeros: the
    split of nothing is an absence, and five columns of 0 read as five measured results.
    """
    dn = data["donation"]
    per = {p["user"]: p for p in dn["players"]}
    w = dn.get("opener_window_pieces")
    # The anchored column is emitted only when the artifact carries it AND the per-round check held
    # — see `_anchor_note`. Its absence is what an older opener-facts.json renders as.
    anchored = bool((dn.get("counter_anchor") or {}).get("agrees"))
    head = ["<th>玩家</th>", "<th>可核 T-spin 消行</th>"]
    if anchored:
        head += ["<th>全局（replay 自己數）</th>", "<th>可核覆蓋</th>"]
    head += ["<th>捐窿</th>", "<th>佔可核 T-spin</th>"]
    if w is not None:
        head += [f"<th>頭 {w} 手內</th>", f"<th>第 {w} 手之後</th>"]
    head += ["<th>自己砌嘅井</th>", "<th>垃圾行留低嘅井</th>",
             "<th>塞嗰手冇消行（Natural）</th>", "<th>塞嗰手消咗行（斷 B2B）</th>",
             "<th>塞嗰手查唔到</th>"]
    split = 5 if w is None else 7
    lead = 3 + (2 if anchored else 0)
    rows = []
    for p in _players(data):
        q = per.get(p["user"])
        cells = [f"<td>{html.escape(p['user'])}</td>"]
        if q is None:
            cells.append('<td class="mono">—</td>' * (lead + split))
        else:
            cells.append(f'<td class="mono">{q["tspin_clears_scored"]}</td>')
            if anchored:
                rep = q["tspin_clears_replay"]
                cells.append(f'<td class="mono">{"—" if rep is None else rep}</td>'
                             f'<td class="mono">'
                             f'{_pct(_share(q["tspin_clears_scored"], rep) if rep else None)}</td>')
            cells.append(f'<td class="mono">{q["donations"]}</td>'
                         f'<td class="mono">'
                         f'{_pct(_share(q["donations"], q["tspin_clears_scored"]))}</td>')
            if q["donations"]:
                if w is not None:
                    cells.append(f'<td class="mono">{q["in_opener"]}</td>'
                                 f'<td class="mono">{q["mid_game"]}</td>')
                cells.append(f'<td class="mono">{q["self_built_well"]}</td>'
                             f'<td class="mono">{q["garbage_derived_well"]}</td>'
                             f'<td class="mono">{q["natural"]}</td>'
                             f'<td class="mono">{q["b2b_breaking"]}</td>'
                             f'<td class="mono">{q["plug_unknown"]}</td>')
            else:
                cells.append('<td class="mono">—</td>' * split)
        rows.append("          <tr>" + "".join(cells) + "</tr>")
    return head, rows


def _donation_block(data):
    """The fifth table, or nothing at all when the artifact predates it — same rule as
    `_named_block`, and for the same reason: an older `opener-facts.json` must still render."""
    dn = data.get("donation")
    if not dn:
        return []
    chk = dn["check"]
    return [
        '',
        '    <h3>五 · 捐窿（Donation）</h3>',
        '    <div class="method-note">',
        f'      <p><strong>捐窿</strong>係 harddrop 收嘅一招：'
        f'落一嚿棋<em>暫時</em>塞住條井，等隻 T 打個 T-spin 連條井嗰幾行一齊消，'
        f'消完之後條井<strong>由面到底再打返開</strong>——嗰嚿棋係借出去嘅，唔係一堵牆。'
        f'呢度數嘅係可核嗰段入面，塞住條井嗰啲格全部都喺消嗰幾行入面、'
        f'嗰條欄最低嗰格填咗嘅嘢下面仲有最少 {dn["cavity_cells"]} 格空、'
        f'最深嗰 {dn["walled_deepest_rows"]} 行兩邊都有牆嘅 T-spin 消行；'
        f'塞住條井嗰啲格可以係隻 T 自己（harddrop 都係咁畫），'
        f'唔係 T 嘅就要屬於一粒四格齊晒喺板上面嘅方塊，垃圾行同消行剩低嘅碎都唔計。'
        f'仲有，塞喺最底嗰粒落定嗰陣，條井下面<strong>已經</strong>有最少 {dn["cavity_cells"]} 格空：'
        f'先塞住、之後先有垃圾行升上嚟喺嗰條欄開個窿，咁唔係捐窿，因為塞嗰陣個窿未出現。'
        f'重砌返嘅板同引擎自己記低嘅消行逐個對過：'
        f'<strong>{chk["reconstruction_agreed"]}／{chk["tspin_clears"]}</strong> 個對得上，'
        f'對唔上嗰 {chk["reconstruction_disagreed"]} 個<strong>直接唔計</strong>。</p>',
        # 「——一行」 sets as three dashes in a row at report body size, so the clause is joined with
        # 因為 rather than a bare em-dash. Seen in the rendered page, not in the source.
        '      <p>淨係睇「條井喺消嘅行度有冇填」係冇意義嘅——因為一行要滿，嗰格本來就一定要填，'
        '咁樣數會數到絕大部分嘅 T-spin。'
        '分得出嘅係<strong>清完之後條井有冇再打返開</strong>。</p>',
        '    </div>',
        *_table(*_donation_table(data)),
        *_note_block(_anchor_note(data)),
        *_note_block(_dual_engine_note(data, "donation")),
        *_note_block(_donation_note(data)),
        *_note_block(_donation_window_note(data)),
    ]


def _cave_note(data):
    """THE control on the STMB Cave table: the two cross-tabs, by depth and by lines.

    The depth clause only exists when there is a wide gap to be shallow, so it is emitted under the
    same condition the gate asks for it. The lines clause is emitted whenever there is anything to
    cross-tab, including the case of zero Doubles hits and a pile of Triples ones — that reading is
    the control working, not the control being unnecessary.
    """
    sc = data.get("stmb_cave")
    if not sc:
        return ""
    w = sc["min_width"]
    n = sum(p["width_ge_3"] for p in sc["players"])
    doubles = sum(p["tspin_doubles_scored"] for p in sc["players"])
    tc = sc["triple_control"]
    triples = tc["tspin_triples_scored"]
    if not doubles and not triples:
        return ""

    d_rate, t_rate = _share(n, doubles), _share(tc["width_ge_3"], triples)
    parts = [f"<strong>睇埋深度同消三行嗰欄，唔好淨係睇個數。</strong>"]
    if n:
        hist = sc["min_depth_histogram"]
        shallow = hist.get("1", 0)
        deep = sum(p["min_depth_ge_2"] for p in sc["players"])
        # The two histograms are printed only when they say something the sentence has not: a
        # single-bucket histogram is the sentence again in table form, and a reader who has just
        # been told "all 7 are one row deep" learns nothing from 「深 1 行 7 次」.
        widths = ("" if set(sc["width_histogram"]) == {str(w)} else
                  "闊度分佈：" + "、".join(
                      f"{k} 格 {v} 次" for k, v in
                      sorted(sc["width_histogram"].items(), key=lambda kv: int(kv[0]))) + "。")
        depths = ("" if set(hist) <= {"1"} else
                  "深度分佈：" + "、".join(
                      f"深 {k} 行 {v} 次" for k, v in
                      sorted(hist.items(), key=lambda kv: int(kv[0]))) + "。")
        parts.append(
            f"呢場消兩行嗰邊有 {n} 次 ≥{w} 格闊嘅窿，"
            + (f"<strong>全部都淨係深一行</strong>——即係塊面凹咗一格，唔係一個窿；"
               if shallow == n else
               f"其中 {shallow} 次<strong>淨係深一行</strong>——即係塊面凹咗一格，唔係一個窿；"
               if shallow else "<strong>冇一次淨係深一行</strong>；")
            + (f"深兩行或者以上嘅得 <strong>{deep}</strong> 次。" if deep else
               "<strong>冇一次</strong>深到兩行。")
            + widths + depths)
    else:
        parts.append(f"呢場消兩行嗰邊<strong>一次 ≥{w} 格闊嘅窿都冇</strong>。")
    same = ("<strong>密過</strong>消兩行嗰邊" if d_rate is not None and t_rate is not None
            and t_rate > d_rate else "同消兩行嗰邊一樣有")
    parts.append(
        f"而同一個形喺<strong>消三行</strong>嘅 T-spin 底下出現咗 {tc['width_ge_3']} 次"
        f"（{triples} 個入面，{_pct(t_rate)}），{same}"
        f"（{n}／{doubles}，{_pct(d_rate)}）——"
        "嗰啲係 TST 本身嘅殘形，冇人會叫佢做 STMB Cave。"
        "一個喺「唔關佢事」嗰種 T-spin 底下出得仲密嘅形，係個形狀測試，唔係個技術測試。")
    return "".join(parts)


def _cave_class_note(data):
    """The cave table's second control: the shape names a family, and harddrop says so itself.

    Same rule as `_class_note` on the ordering table — a metric that matches a SHAPE may never be
    printed as the count of one named technique when the source page lists the neighbours it shares
    that shape with.
    """
    sc = data.get("stmb_cave")
    if not sc:
        return ""
    return (
        "<strong>呢個形唔淨止 STMB Cave 一個。</strong>"
        "harddrop 篇文自己就話「STMB Cave is just Sky Prop but with 3 columns wide hole」，"
        "又話有個變化「has the same shape and steps as Shachiku Train」。"
        f"所以呢個數認得出嘅係「浮空 TSD 喺一個 ≥{sc['min_width']} 格闊嘅窿上面」呢一類，"
        "<strong>唔係邊一個定式</strong>。"
    )


def _cave_window_note(data):
    """The cave's cleanest result, and the one place in this section where a citation became a
    measurement.

    harddrop files STMB Cave under `Mid-game T-Spin setups`. Every other control in this section
    narrows what a count may be read as; this one is a POSITIVE finding, and it is only available
    because the lock index is now carried through: not one wide gap in the corpus falls inside the
    opener window. A zero over a real denominator is a measurement and keeps its place in the table
    — what would be an absence is the split of a player who has no wide gap at all, and that renders
    as 「—」 one function up.

    Empty when nothing was scored (a split of nothing says nothing) and when the artifact predates
    the field; `check_opener_section` asks for the paragraph under exactly those conditions.
    """
    sc = data.get("stmb_cave")
    if not sc or sc.get("opener_window_pieces") is None:
        return ""
    lock = sc["opener_window_pieces"]
    ino = sum(p["in_opener"] for p in sc["players"])
    mid = sum(p["mid_game"] for p in sc["players"])
    if not ino + mid:
        return ""
    if not ino:
        found = (f"呢場 {ino + mid} 次 ≥{sc['min_width']} 格闊嘅窿，"
                 f"<strong>冇一次</strong>落喺頭 {lock} 手之內，全部都喺開局窗之後。"
                 "即係話呢個形<strong>真係中盤先出</strong>——"
                 "harddrop 收佢入中盤嗰個分類，喺呢場係度返嚟嘅結果，唔係照抄。")
    else:
        found = (f"呢場 {ino + mid} 次 ≥{sc['min_width']} 格闊嘅窿入面，"
                 f"有 <strong>{ino}</strong> 次落喺頭 {lock} 手之內，"
                 f"<strong>{mid}</strong> 次喺之後——"
                 "所以呢場<strong>唔可以</strong>講佢淨係中盤嘅嘢。")
    return ("<strong>harddrop 將 STMB Cave 收喺 <code>Mid-game T-Spin setups</code> 呢個分類，"
            "而呢一格數係度出嚟嘅，唔係一句引述。</strong>" + found
            + f"（呢兩欄同上面次序表、捐窿表用嘅係同一條界：第 {lock} 手。）")


def _cave_table(data):
    """One row per player: verified T-spin Doubles, how many sat over a wide gap, and how many of
    those were deep enough to be a cave rather than a dimple."""
    sc = data["stmb_cave"]
    per = {p["user"]: p for p in sc["players"]}
    w = sc["min_width"]
    lock = sc.get("opener_window_pieces")
    # Same anchored pair as the donation table, over the T-spin DOUBLE counters — see `_anchor_note`.
    anchored = bool((sc.get("counter_anchor") or {}).get("agrees"))
    head = ["<th>玩家</th>", "<th>可核 T-spin Double</th>"]
    if anchored:
        head += ["<th>全局 TSD（replay 自己數）</th>", "<th>可核覆蓋</th>"]
    head += [f"<th>底下有 ≥{w} 格闊嘅窿</th>",
             "<th>佔可核 TSD</th>", "<th>其中深 ≥2 行</th>"]
    if lock is not None:
        head += [f"<th>其中喺頭 {lock} 手內</th>", f"<th>其中喺第 {lock} 手之後</th>"]
    rows = []
    for p in _players(data):
        q = per.get(p["user"])
        cells = [f"<td>{html.escape(p['user'])}</td>"]
        if q is None:
            cells.append('<td class="mono">—</td>'
                         * ((4 if lock is None else 6) + (2 if anchored else 0)))
        else:
            deep = q["min_depth_ge_2"] if q["width_ge_3"] else None
            cells.append(f'<td class="mono">{q["tspin_doubles_scored"]}</td>')
            if anchored:
                rep = q["tspin_doubles_replay"]
                cells.append(f'<td class="mono">{"—" if rep is None else rep}</td>'
                             f'<td class="mono">'
                             f'{_pct(_share(q["tspin_doubles_scored"], rep) if rep else None)}</td>')
            cells.append(f'<td class="mono">{q["width_ge_3"]}</td>'
                         f'<td class="mono">'
                         f'{_pct(_share(q["width_ge_3"], q["tspin_doubles_scored"]))}</td>'
                         f'<td class="mono">{"—" if deep is None else deep}</td>')
            if lock is not None:
                # A player with no wide gap has nothing to split; 「—」 rather than two zeros, the
                # same rule the 深 ≥2 行 column beside it already follows.
                cells.append('<td class="mono">—</td>' * 2 if not q["width_ge_3"] else
                             f'<td class="mono">{q["in_opener"]}</td>'
                             f'<td class="mono">{q["mid_game"]}</td>')
        rows.append("          <tr>" + "".join(cells) + "</tr>")
    return head, rows


def _cave_block(data):
    """The sixth table, or nothing at all when the artifact predates it."""
    sc = data.get("stmb_cave")
    if not sc:
        return []
    return [
        '',
        '    <h3>六 · STMB Cave（浮空 T-spin Double）</h3>',
        '    <div class="method-note">',
        f'      <p><strong>STMB Cave</strong> 係一個<em>浮空</em>嘅 T-spin Double：'
        f'隻 T 唔係坐喺實地上面，而係架喺一個最少 <strong>{sc["min_width"]}</strong> 格闊嘅窿之上。'
        f'個窿仲要係<em>側埋一邊</em>——佢同隻 T 得兩欄重疊，所以個測試係「有冇重疊」，'
        f'唔係「包唔包得住」。呢度數嘅係可核嗰段入面，消兩行嗰啲 T-spin 落地嗰一刻，'
        f'緊貼消嗰兩行下面嗰行有幾闊嘅空位。</p>',
        '      <p>' + _cave_class_note(data) + '</p>',
        '    </div>',
        *_table(*_cave_table(data)),
        *_note_block(_cave_anchor_note(data)),
        *_note_block(_dual_engine_note(data, "stmb_cave")),
        *_note_block(_cave_note(data)),
        *_note_block(_cave_window_note(data)),
    ]


def _ordering_table(data):
    """The ordering counts inside the opener window and — since the window became a measured thing
    rather than an assumed one — the same two orderings outside it, in the same row.

    Side by side rather than in a table of their own: the whole point of the second trio is the
    CONTRAST with the first, and a reader comparing two tables three paragraphs apart is a reader
    who will quote one of them alone. The headers carry the lock number instead of a 窗內／窗外
    legend, because a legend defined in the paragraph below is not there when the table is
    screenshotted.

    An artifact predating `mid_game` renders the original six columns, same rule as `_named_block`.
    """
    ps = _players(data)
    mg = _mid_game(data)
    w = data["window_pieces"]
    # THE HEADER NAMES THE ORDER, NEVER AN OPENER. It used to read 「C-Spin 次序（先 Triple）」,
    # which asserts an identity this same section refutes one table down: `openers/README.md`
    # records 0 of 358 clean first bags within 4 cells of any catalogued C-Spin, and the opener
    # these players actually run most is Honey Cup — a different member of the same category. The
    # opener names stay, in `_class_note` and in the section's own preamble, where the caveat that
    # governs them is; they do not belong in a column head that survives being screenshotted.
    head = ["<th>玩家</th>", "<th>可核回合</th>", "<th>兩種 T-spin 都有</th>",
            "<th>先 Triple 後 Double</th>", "<th>先 Double 後 Triple</th>"]
    if mg is not None:
        head = ["<th>玩家</th>", "<th>可核回合</th>",
                f"<th>頭 {w} 手內：兩種都有</th>",
                f"<th>頭 {w} 手內：先 Triple 後 Double</th>",
                f"<th>頭 {w} 手內：先 Double 後 Triple</th>",
                f"<th>第 {w} 手之後：兩種都有</th>",
                f"<th>第 {w} 手之後：先 Triple</th>",
                f"<th>第 {w} 手之後：先 Double</th>"]
    head.append("<th>第一個 Triple 喺第幾手（min／中位／max）</th>")
    rows = []
    for p in ps:
        ft = p["first_triple_lock"]
        span = "—" if ft["min"] is None else f"{ft['min']}／{ft['median']}／{ft['max']}"
        cells = [f"<td>{html.escape(p['user'])}</td>",
                 f'<td class="mono">{p["rounds_scored"]}</td>',
                 f'<td class="mono">{p["rounds_with_both"]}</td>',
                 f'<td class="mono">{p["cspin_order"]}</td>',
                 f'<td class="mono">{p["dt_order"]}</td>']
        if mg is not None:
            m = mg[p["user"]]
            # `rounds_with_both` is a measurement even at zero — we looked at every round and none
            # held both spins that late. The ORDER of nothing is not: it renders 「—」, the same
            # rule `_donation_table` follows for a player who donated nothing.
            cells.append(f'<td class="mono">{m["rounds_with_both"]}</td>')
            if m["rounds_with_both"]:
                cells.append(f'<td class="mono">{m["cspin_order"]}</td>'
                             f'<td class="mono">{m["dt_order"]}</td>')
            else:
                cells.append('<td class="mono">—</td>' * 2)
        cells.append(f'<td class="mono">{span}</td>')
        rows.append("          <tr>" + "".join(cells) + "</tr>")
    return head, rows


def _per_match(data):
    """`{(file, user): row}` for the per-match block, or None for an artifact predating it."""
    pm = data.get("ordering", {}).get("per_match")
    return pm or None


def _per_match_table(data):
    """One row per match per player: how many of that match's rounds ran Triple-then-Double.

    WHY A SECOND TABLE RATHER THAN A COLUMN IN THE FIRST. The table above is one row per player per
    SESSION, which cannot show a match where one player ran the order six times out of seven and the
    other once. On 2026-08-19 that is exactly what happens twice (m6 6:1, m10 6:2) and the session
    totals 43 and 30 say nothing about it.

    WHY NOT ONE ROW PER ROUND. Measured over 900 player-rounds, the per-round count never reaches 2 —
    it is the boolean the table above already aggregates, so 900 rows would buy a reader nothing but
    the chance to misread three differently-scoped columns side by side.

    THE DENOMINATOR TRAVELS WITH THE COUNT. `rounds_scored` is 4-8 per match, which is why this is
    counts and never a rate, and why 「可核」 is its own column rather than a footnote: k alone
    invites a reader to supply their own denominator.
    """
    pm = _per_match(data)
    order = {p["user"]: i for i, p in enumerate(_players(data))}
    rows = []
    # Sort by match NUMBER, then by the ordering table's own player order so the two tables scan
    # alike. The number has to be parsed out: a lexicographic sort on `file` puts 第 10 場 second,
    # right after 第 1 場, which reads as a data error rather than as a sort.
    for r in sorted(pm, key=lambda r: (_match_no(r["file"]), r["file"], order.get(r["user"], 99))):
        unscored = r["rounds_unscored"]
        rows.append(
            "          <tr>"
            f'<td class="mono">{html.escape(_match_label(r["file"]))}</td>'
            f"<td>{html.escape(r['user'])}</td>"
            f'<td class="mono">{r["cspin_order"]}</td>'
            f'<td class="mono">{r["rounds_scored"]}</td>'
            # 0 unscorable rounds is a measurement (every round reached the window); rendering it as
            # 「—」 would lose that. A NULL CELL and a zero are different claims — see `_null_note`.
            f'<td class="mono">{unscored if unscored else "—"}</td>'
            f'<td class="mono">{r["dt_order"]}</td>'
            # The two T-spin columns are a DIFFERENT scope from the two beside them, and the header
            # says so in every cell's column name rather than only in the note below: a reader
            # scanning a row does not read the note first. null is UNKNOWN — a match holding a round
            # with no counter — and renders 「?」, never 0.
            f'<td class="mono">{r["tspin_doubles"] if r.get("tspin_doubles") is not None else "?"}</td>'
            f'<td class="mono">{r["tspin_triples"] if r.get("tspin_triples") is not None else "?"}</td>'
            "</tr>")
    w = data["window_pieces"]
    head = ["<th>場</th>", "<th>玩家</th>",
            f"<th>先 Triple 後 Double（頭 {w} 手內）</th>",
            "<th>可核回合</th>", "<th>答唔到</th>",
            f"<th>先 Double 後 Triple（頭 {w} 手內）</th>",
            "<th>成功 TSD（成場、每個回合）</th>", "<th>成功 TST（成場、每個回合）</th>"]
    return head, rows


def _match_no(file_name):
    """The export number in the filename, for ordering. Non-numeric tails sort last rather than
    raising — a session naming its replays some other way must still render."""
    tail = file_name.rsplit(".", 1)[0].rsplit("-", 1)[-1]
    return int(tail) if tail.isdigit() else 10 ** 9


def _match_label(file_name):
    """`replay-2026-08-19-10.ttrm` → `第 10 場`. The trailing number is the EXPORT number in the
    filename, which is what identifies the file on disk; it is deliberately not renumbered to the
    match's position in the session, because this table's job is to be joinable against the
    artifact, and the artifact keys on `file`."""
    stem = file_name.rsplit(".", 1)[0]
    tail = stem.rsplit("-", 1)[-1]
    return f"第 {tail} 場" if tail.isdigit() else stem


def _scope_note(data):
    """THE control this table cannot ship without: its column and the report's TSD/TST columns are
    scoped to different spans of the round.

    A reader who has both in view will scope all of them to the opening, and the T-spin Double
    counters do not survive that reading — the opener window holds essentially every Triple and
    only a fifth of the Doubles. The figures come out of the artifact's own per-round rows rather
    than being typed, so a corpus that moves moves this sentence with it.
    """
    pm = _per_match(data)
    if not pm:
        return ""
    per = data["ordering"]["per_round"]
    w = data["window_pieces"]
    tsd = sum(r["tspin_doubles_window"] for r in per)
    tst = sum(r["tspin_triples_window"] for r in per)
    return (
        "<strong>同一行入面呢兩對數唔同範圍，唔好夾埋計。</strong>"
        f"頭兩欄嘅次序係喺頭 {w} 手（三包）之內數，"
        "而且淨係數<strong>可核</strong>嗰啲回合（「答唔到」嗰欄嗰啲唔計）；"
        "「成功 TSD／TST」兩欄係<strong>成個回合、成場每一個回合</strong>嘅數，"
        "由 <code>facts.json</code> 兩個 counter 嚟，兩個抽取器各自讀過。"
        f"呢個 session 頭 {w} 手入面得 <strong>{tsd}</strong> 個 T-spin Double、"
        f"<strong>{tst}</strong> 個 T-spin Triple——"
        "Triple 差唔多全部落喺開局，Double 就大部分喺後面。"
        "所以「C-Spin 次數 ÷ TSD」<strong>唔係</strong>「幾多 % 嘅 TSD 係 C-Spin」，"
        "兩個分母根本唔同——次序嗰欄只可能<strong>少過</strong>另外兩欄，"
        "所以行得通嘅只有「次序 ≤ min(TSD, TST)」呢個界，emit 嗰陣就已經 assert 咗。"
    )


def _null_note(data):
    """「答唔到」 is not 「冇」, and the rule behind it is ASYMMETRIC.

    A round is scored over the verified prefix, which often ends before the opener window does.
    Truncation can only ever LOSE an order, never invent one — so an observed 1 stands whatever the
    unobserved remainder holds, and only an unobservable 0 becomes unknown. Nulling every truncated
    round instead would have moved the published corpus figure 527 → 469.
    """
    pm = _per_match(data)
    if not pm:
        return ""
    per = data["ordering"]["per_round"]
    unknown = sum(1 for r in per if r["cspin_order"] is None)
    if not unknown:
        return ("<strong>「答唔到」呢一欄今個 session 全部係零。</strong>"
                "即係每個回合嘅可核段都行到過個開局窗，冇一格係估。")
    w = data["window_pieces"]
    return (
        "<strong>「答唔到」唔係「冇」。</strong>"
        f"模擬器可核嗰段有時喺第 {w} 手之前就斷咗；"
        "斷咗而喺睇到嗰段又搵唔到個次序，咁就係答唔到，唔係答冇。"
        f"今個 session 有 <strong>{unknown}</strong> 個回合係咁。"
        "反過嚟，睇到咗嘅就實係真：截斷淨係會令個次序<strong>漏數</strong>，"
        "整唔出一個本來冇嘅次序出嚟——"
        "所以「睇到」嘅照計，淨係「睇唔到而又係零」嗰啲先至出「—」。"
    )


def _per_match_block(data):
    """The per-match table, or nothing at all when the artifact predates it."""
    pm = _per_match(data)
    if not pm:
        return []
    return [
        '',
        '    <h4>逐場</h4>',
        *_table(*_per_match_table(data)),
        *_note_block(_scope_note(data)),
        *_note_block(_null_note(data)),
    ]


def _first_bag_table(data):
    ps = _players(data)
    fb = {p["user"]: p for p in data["first_bag"]["players"]}
    head = ["<th>定式集</th>"]
    for p in ps:
        u = html.escape(p["user"])
        head.append(f"<th>{u} 最近</th>")
        head.append(f"<th>{u} ≤{data['near_cells']} 格</th>")
    rows = []
    for key, label in SET_ROWS:
        cells = [f"<td>{label.format(openers=data['catalogue']['openers'])}</td>"]
        for p in ps:
            n = fb.get(p["user"], {}).get("nearest", {}).get(key)
            if n is None:
                cells.append('<td class="mono">—</td><td class="mono">—</td>')
                continue
            cells.append(f'<td class="mono">{_cells(n["min_cells"])}</td>'
                         f'<td class="mono">{n["within_threshold"]}</td>')
        rows.append("          <tr>" + "".join(cells) + "</tr>")
    return head, rows


def _slot_table(data):
    head = ["<th>消行數</th>", "<th>可核 T-spin</th>", "<th>撞到 wiki 槽位</th>", "<th>比率</th>"]
    rows = []
    for r in sorted(data["slot_geometry"]["rows"], key=lambda r: -r["lines"]):
        rows.append(
            "          <tr>"
            f"<td class=\"mono\">{r['lines']} 行</td>"
            f"<td class=\"mono\">{r['n']}</td>"
            f"<td class=\"mono\">{r['matched']}</td>"
            f"<td class=\"mono\">{_pct(r['share_x1000'])}</td>"
            "</tr>")
    return head, rows


def _table(head, rows):
    return ['    <div class="scroll-x">',
            '      <table class="appendix-table">',
            '        <thead>',
            '          <tr>' + "".join(head) + '</tr>',
            '        </thead>',
            '        <tbody>',
            *rows,
            '        </tbody>',
            '      </table>',
            '    </div>']


def _no_simplified(markup):
    """The rendered markup must carry no simplified glyph. Authored prose lives in this module,
    so no prose loader's check reaches it; without this the section is the one place in the
    report where 开/个/两 could ship."""
    bad = sorted(set(markup) & SIMPLIFIED)
    if bad:
        raise SystemExit(f"opener_section: simplified glyph(s) {bad} — this report is "
                         "traditional-character Cantonese")
    return markup


def section(data):
    if data is None:
        return None
    cat = data["catalogue"]
    exact = {}
    for p in data["first_bag"]["players"]:
        for e in p["exact_matches"]:
            exact[e["name"]] = exact.get(e["name"], 0) + e["rounds"]
    exact_line = (
        "冇一個開局 bag 同任何一版定式一模一樣。" if not exact else
        "一模一樣嘅開局 bag 有："
        + "、".join(f"{html.escape(n.split('{')[0].strip())} <strong>{k}</strong> 個回合"
                    for n, k in sorted(exact.items(), key=lambda kv: -kv[1]))
        + "。")

    out = [
        '<section id="openers">',
        # Every selector is pinned under #openers, which is what check_generated_css requires and
        # what the .rec-grid incident taught: a generated section's <style> lands in the BODY, so
        # at equal specificity it beats the report's own stylesheet and a bare `h3` rule here
        # would restyle the chart headings three sections up. No new class names, no colours —
        # the only thing wrong without this is that the sub-headings sit flush against the table
        # above them, which reads as though they label it rather than what follows.
        '  <style>',
        '    #openers h3 { margin: 2.2rem 0 .1rem; font-size: 1.05rem; }',
        '    #openers h3:first-of-type { margin-top: 1.4rem; }',
        '  </style>',
        '  <div class="wrap-wide">',
        '    <div class="eyebrow">模擬器推導 · 唔屬於信任鏈</div>',
        '    <h2 class="section-title">C-Spin 同 DT 砲（未經證明）</h2>',
        '',
        '    <div class="method-note">',
        '      <p><strong>同上面 T-Spin Forecast 一樣，呢節唔屬於信任鏈，請當佢係探索性資料。</strong>'
        '上面每個數都係兩個獨立 parser 抽出嚟、再由 Dafny 引理逐條證明；'
        '呢節嘅數由<strong>一個 replay 模擬器</strong>重跑操作記錄推導出嚟，得一份實作，'
        f'所以<strong>冇 claim 編號、冇 ✓ 標記</strong>。</p>',
        '      <p>兩個定式，講嘅係同一對 T-spin 嘅兩個<strong>次序</strong>：'
        '<strong>DT 砲</strong>（開幕DT砲，Double Triple Cannon）係<em>先 Double 後 Triple</em>；'
        '<strong>C-Spin</strong> 係<em>先 Triple 後 Double</em>。'
        '次序係 <code>facts.json</code> 冇嘅嘢——佢淨係數到 <code>tspin_doubles</code> 同 '
        '<code>tspin_triples</code> 各有幾多個，數唔到邊個行先——'
        '所以呢條問題本來就只有模擬器答得到，亦都因為咁佢擺喺呢一節而唔係上面。</p>',
        '    </div>',
        '',
        '    <h3>一 · 次序</h3>',
        '    <div class="method-note"><p>' + _ordering_note(data) + '</p></div>',
        *_table(*_ordering_table(data)),
        *_note_block(_class_note(data)),
        *_note_block(_mid_game_note(data)),
        *_per_match_block(data),
        '',
        '    <h3>二 · 開局第一個 bag 對唔對得上社群定式庫</h3>',
        '    <div class="method-note">',
        f'      <p>七手落完、冇消行、冇食垃圾嘅板一定有 28 格。'
        f'攞佢同定式庫入面每一版同格數嘅圖比：'
        f'{cat["pages"]} 版圖、{cat["openers"]} 個定式，'
        f'出處係 <code>{html.escape(str(cat["source"]))}</code>，'
        f'釘死喺 commit <code>{html.escape(str(cat["commit"]))[:8]}</code>。'
        f'呢個 session 有 <strong>{data["first_bag"]["clean"]}</strong> 個乾淨開局 bag'
        f'（全部 {data["first_bag"]["rounds"]} 個回合入面）。{exact_line}</p>',
        '      <p>' + _first_bag_note(data) + '</p>',
        '    </div>',
        *_table(*_first_bag_table(data)),
        '    <div class="method-note"><p>' + _coverage_note(data) + '</p></div>',
        '',
        '    <h3>三 · 槽位幾何對唔對得上 wiki 畫嘅 C-Spin</h3>',
        '    <div class="method-note">',
        f'      <p>攞 harddrop.com/wiki/C-Spin 自己嗰 '
        f'{data["wiki_cspin"]["placements"]} 個擺法做尺：每個擺法抽出隻 T 塞入去嗰陣、'
        '佢周圍嗰笪位嘅「有格／冇格」形狀（隻 T 自己嗰四格當冇），'
        '再攞真實對局落子前一刻同一笪位比。形一樣就係同一個槽位，唔理佢喺板邊個位。</p>',
        '    </div>',
        *_table(*_slot_table(data)),
        '    <div class="method-note"><p>' + _slot_note(data) + '</p></div>',
        *_named_block(data),
        *_donation_block(data),
        *_cave_block(data),
        '  </div>',
        '</section>',
    ]
    return _no_simplified("\n".join(out))
