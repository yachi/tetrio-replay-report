# Report sections

One section per report region: what it prints, its trust tier and its gate. Moved out of CLAUDE.md on 2026-12-22 under the same headings.

## 報告次序 — four reading tiers, one place that holds them

Since 2026-11-14 (yachi agreed to Fable's re-ordering), a report reads in four tiers, and
`pipeline/report_order.py`'s `TIERS` is the ONE place the order lives: 今晚 30 秒 (hero, 三件事,
戰況, 影片), 練乜 (建議, 練習卡, 行錯咗嗰一步, C-Spin 冇砌, finesse, 定式路線同中盤手法), 點解 (數據對決, 每粒攻擊,
攻擊由邊度嚟, 最癲一局 and its replay, 全場之最, 全消) and 參考 (逐局全數據, T-Spin Forecast, C-Spin 同
DT 砲, 證明附錄). `report_order.apply` runs at the end of every `build_report.render`: it cuts each
region out of the body (from the first region to the footer), puts them back in tier order with one
`<!-- ===== tier ===== -->` separator each, and writes a generated `nav` region (a sticky bar, one
link per tier, highlighting the tier in view) right after the hero. So a `SECTIONS` anchor or a
`skeleton.LAYOUT` position only has to put a region SOMEWHERE in the body. It refuses a region no
tier names, a region twice, and anything between regions but whitespace and separator comments;
`--selftest` plants each. Trust tiers are not reading tiers: the 練乜 tier puts quarantined sections
beside 建議, and each keeps its own eyebrow and quarantine sentences, so a section's text must not
locate another section by 「上面」/「下面」 (four such phrases were reworded on that pass). A new
section needs a tier in `TIERS`, or `apply` fails. The nav links to the first region in each tier
that has a section id; a new session's skeleton round table is empty until `build_round_table`
fills it, which is why `bin/new-session` runs `build_report` once more after it.

**練習卡** (`pipeline/practice_section.py`, region `practice`, the seventh quarantined section, in
`SELF_INSERTING`) prints, per player, two cards picked by rule: the 行錯咗嗰一步 category with the most
reported misses in the opener window (ties by that section's category order; the post-PC window when
the opener one has none) and its first miss, and the finesse placement ranked first. Each card is
rendered by its own section's renderer from the same artefact, and the gate (`python3 -m
pipeline.practice_section <report_dir>`, `--selftest` its mutants) requires the region to be a
re-render with its `REQUIRED` sentences and no badge, and every card to be byte-identical to one the
pc-miss or finesse region draws. Its CSS and script are those two sections' with the section id
swapped, built in functions because the module sits in an import cycle with `build_report`.

## 定式路線同中盤手法 — the quarantined section in the 練乜 tier, and the advice written from it

`pipeline/routes_techniques_section.py`, region `routes-techniques`, first inserted right after 數據對決
and moved to the 練乜 tier by `report_order` (in `SELF_INSERTING`, because a filtered subset has no
`sim/` directory and gets none). It prints one night's slice of the corpus route and technique
artefacts (`pipeline.sites`' lists, read through `replay_labels.load_sources`): per opener, the rounds
whose bag 1 matched and how many reached bag 2, bag 3 or a drawn Perfect Clear inside the verified
prefix; per technique variant, the hits over the night's scored TSDs (`opener-facts.json`
`stmb_cave.players[].tspin_doubles_scored`; a TSS variant has no per-night count and the cell says so),
how many reached the page's next step, the worded reasons the rest did not (`REASON`; an unknown code is
a build error) and opener against mid-game; and a per-match strip. Every cell links to the replay
moment. A technique whose artefact carries `qualify` (all nine since 2026-10-23) counts ONLY the hits that pass its build
rules — in the table and the per-match strip alike (數據對決's two bar panels of the same cells were dropped on 2026-11-06) — and
prints the shape-only hits beside them as 「另外 N 次形似但唔算」 (worded once in the table's note; a technique or opener both players left at zero is named in one line under its table, not drawn as a row, since 2026-11-06), so a night's window hits are never
read as the technique played (the first pass printed the qualify count UNDER the raw hits, and the chart and
strip kept showing the raw ones). No win rate, the 全消 rule. Same tier as the four sections below the footer — no claim id, no ✓
— and it sits in the 練乜 tier, after 建議, which cites it.

**建議 has a second kind of item, and it is the one place hand prose cites simulator figures.** A
`prose/coaching.json` column may carry `sim_recs`; `coaching.py` renders them after the proved `recs`,
numbered on, each opening with `coaching.SIM_TAG` (「未經證明」, linking to the section), and adds
`SIM_NOTE` and a `#coaching .cs-*` style. `pipeline/check_routes_techniques.py` gates both halves: the
region is a re-render with its eyebrow, title and `REQUIRED` sentences and no badge; every authored
item renders once with its tag (and the tag appears nowhere else), carries no badge, and **every Arabic
figure in it is a figure the region prints**. That last check is membership over the region's printed
numbers, not a match to the right cell — so write a tagged item's figures only from the cell it talks
about, use Arabic digits for every count so the check sees them, and never a total the cell does not
print (「冇接到嗰 5 次」 when the cell prints only the reasons is exactly the sentence it cannot catch).
The items are corpus-artefact-dependent: re-emitting any route or technique artefact moves every
night's region, `build_report --check` goes red, and each night's tagged items must be re-read against
the new cells, not just rebuilt.

## 每粒攻擊 — the APP section

`pipeline/app_section.py`, region `app` (section id `app`), placed right after 數據對決 in the 點解
tier (in `skeleton.LAYOUT`, not `SELF_INSERTING`: every
session has a facts.json). It is about APP (`garbage_attack / pieces`) and has seven blocks in a fixed order:
1 the scoreboard and its volume meter (piece surplus against the surplus that would cover the gap),
2 the speed-against-APP scatter, 3 the per-round APP-gap strip, 4a the per-match dumbbells,
4b APP in won rounds against lost ones, 5 the corpus break-even curve, 6 the corpus trend. Blocks live in
`app_blocks_session.py` (1, 4a, 4b), `app_blocks_rounds.py` (2, 3) and `app_blocks_corpus.py`
(5, 6). They share `app_common.py` (the ctx helpers, `block()`, `corpus()`) and `app_svg.py`
(server-side SVG, and `num`/`rate`/`pct`, which route every printed decimal through `fmt` with
a `site=`). There is no script and no `innerHTML`; colour is positional (`--p1`/`--p2`, with the
`--yachi`/`--pinglamb` fallback the four earliest reports need).

**Trust tier: measured, not proved.** Every figure is computed from facts.json. A ✓ badge
appears only where a VERIFIED generated claim's spec is exactly the statement beside it, and
only for a claim the report's claims island carries (`_island_claims`, read through
`appendix._rows`). 07-22's island holds its hand claims only, so it gets no badge here.
Blocks 5 and 6 are never badged. They read the corpus **as of the report's date**
(`app_common.corpus`: every `sessions/*/report/facts.json` dated on or before the date in the
report's path), so an older report does not move when a session lands. They say they are corpus
measurements, and that APP and winning are correlated, not cause and effect.

Gates: `build_report --check` and the per-session gates cover the region like any other. Two
more apply to it. `check_rounding` lists the six `app_*` modules in `COVERED`, and its chart
layout arithmetic is named in `EXCUSED`. `python3 -m pipeline.app_section --selftest [report_dir]`
runs in the `pipeline` matrix and checks five properties, each with a planted mutant:
- two builds are byte-identical;
- renaming every player in facts, claims and corpus renders the same section, and no typed name survives;
- the region's CSS stays pinned to `#app`;
- no `app_*` module rounds outside `fmt`;
- the subset report's trend marks the SUBSET's own APP as 「今晚」, not the full night's corpus row
  (`app_common.is_corpus_session`; `trend()` asserts its last row is the report's own totals).

Three wording rules a review caught, each a sentence that printed a true-looking false figure.
The ratio gap `hi/lo − 1` is how much HIGHER the leader is, never how much lower the trailer is.
A badge whose spec proves a DIRECTION sits on the direction words, with the size after it in
brackets. A signed 約 figure floors its MAGNITUDE (`_frac`), or a negative one overstates.

## 最多犯錯嘅 finesse 擺位 — the fifth quarantined section, and TETR.IO's own rule

`pipeline/sim/emit-finesse-facts.ts` → `sessions/<date>/sim/finesse-facts.json` →
`pipeline/finesse_section.py` (region `finesse-placements`, in `SELF_INSERTING`, chained after
attack-sources), gated by `check_finesse_section.py`. Per player, the placements (piece, SHAPES index,
leftmost column) carrying the most finesse FAULT EVENTS, each with the fewest-input path, the most
common faulty input sequence and the worst example. The rule: the engine's own `falling.keys` against an
empty-board Dijkstra over the engine's own Tetromino and kicks (tap 1, DAS-to-wall 1, CW/CCW 1, 180 2),
excess = fault events, and a piece carrying the engine's `ACTION_SOFTDROP` flag when it locks is not
scored. **That flag is set on the piece falling when softDrop is RELEASED and cleared at spawn**, so it is
not 「softDrop pressed on this piece」: a soft drop pressed in the gap before a piece spawns and released
while it falls exempts it.

**The rule was fitted until 2026-10-31 and is TETR.IO's own since.** That day the client's
`_InternalFinesse` (tetr.io/js/tetrio.js, the 2026-10-23 build; plain minified JS, nothing deobfuscated)
was read: its lookup table equals the Dijkstra above at all 240 in-board (piece, rotation, column)
positions, and its soft-drop exemption is the same flag the vendored Triangle engine sets. The fitted
rule had exempted on PRESS, which accounted for 17 of its 31 anchor disagreements. **The check was by
hand with a scratch probe and no TETR.IO code or table is committed, so nothing re-derives it**: a new
TETR.IO build is not noticed. Per player-round the result is compared with the replay's own
`finesse.perfectpieces` and `.faults`; the disagreeing rounds are `ANCHOR_EXCEPTIONS` in
`finesse-facts.test.ts`, by name, each tagged `admission` (the round is refused by `replay-facts.json`'s
admission check, i.e. the engine's board is not the game's, which the test verifies) or `unexplained`.
The list is EMPTY since 2026-10-31: the other 14 (three of them `unexplained`) were all the engine's
`clutch` setting, see 「重播」.
Two mutants: dropping the exemption collapses the anchor, and exempting on press loses agreement. How
many agree is the artefact's and the section's, never this file's. Two traps the probe hit:
`res.keysPresses` holds only the CURRENT frame's keys (the engine flushes its cache every tick), so the
emitter re-arms `eng.resCache.keys` with a recording array after every tick; and a 「←」 in an actual
sequence is one keydown, held or tapped — the section says so. Which placement carried a fault has no
second implementation, so no claim id and no ✓.

## 行錯咗嗰一步 — the sixth quarantined section, and why its artefact is committed

`pipeline/sim/pc-miss.ts` → `sessions/<date>/sim/pc-miss-facts.json` → `pipeline/pc_miss_section.py`
(region `pc-miss`, in `SELF_INSERTING`, chained after finesse-placements), gated by
`check_pc_miss_section.py`, rolled up into `docs/pc-miss.html` by `pipeline/pc_miss_page.py` (a 中盤手法
card). Inside the 12 locks after the opener TST and after each PC, a PC solver (`pc-solver.ts`, frame
≤ 6 rows, the round's own dealt pieces) is asked before and after every lock; a lock after which the
answer turns from yes to no, re-checked with the engine's own movegen (180 included), with no garbage
on the next lock, is a miss. Only misses with a PC using the current piece, the hold and the five-piece
preview, whose next lock is inside the verified prefix, are REPORTED and carry a category, first that
applies: `hole`, `over` (taller than the plan's frame), `hold` (the plan's first piece is another),
`spot`. One solver over one simulator board, so no claim id and no ✓; and a PC being possible is not the
player building one, which both pages say.

**The post-PC window is the DPC one, and it is reported by a different rule** (since 2026-11-13, yachi:
「Add DPC mistakes too that cannot lead to PC」). A PC after a PC takes about fifteen pieces, more than the
hand shows, so a miss there is reported in HINDSIGHT (the round's dealt pieces, carried as `state.later`
so the card's animation can deal them and counts how many the hand never showed), and the next lock
must be inside `verified_resumed_to`, not `verified_to`. The plain verified prefix almost always ends AT
the PC, because the game sends a PC's attack as separate packets on one frame (1 + 10) where the engine
sends one (11). `resumedIndex` is the same walk with one tolerance — at an engine PC lock, consecutive
truth packets on that frame that sum to the engine's amount, each on the cleared rows — and its
`split: false` form must equal replay-facts' `verified_to` on every player-round (the emitter throws
otherwise). `pc_miss_section.reported(m, kind)` is the one rule; each window renders as its own
subsection, and the page counts the two phases apart. A card's 「T 入三角位」 note is the plan's SHAPE
(three filled corners, a line cleared); the solver records cells, not rotations.

**The solver the artefacts are built with is Rust** (since 2026-11-13, yachi: 「全套做啦」):
`pipeline/sim/pc-solver-rs` (bitboard rows, integer memo keys, the SRS movegen and the engine's movegen
with 180) loaded through bun:ffi by `pc-solver-native.ts`, which builds the crate on first use when stale
(CI builds it in the typescript job). `pc-solver.ts` and `pc-engine-gen.ts` stay as the reference
implementations: `pc-solver-native.test.ts` holds placements and every check verdict (shared memo,
preview, engine) equal to the TS ones, and `pc-engine-gen-native.test.ts` the engine movegen list for list,
order included; both sample by default (`PC_NATIVE_FULL=1`, `ENGINE_GEN_SESSIONS=<dates>` for more). The
port changed no verdict: every night's artefact re-emitted identical outside its md5 lines. A full
22-night run went from about 3.5 CPU-hours to minutes (measured once, by hand, on 2026-11-13; re-measure
rather than quote).

**The artefacts are still committed and only the shortest night is rebuilt** (`pc-miss.test.ts`,
2026-10-20 byte for byte). Each artefact records the md5 of its
replay-facts, its `.ttrm` files (`md5.ttrm`, the DPC walk reads their garbage events) and of
`pc-miss.ts`, `pc-solver-native.ts` and the crate's `src/*.rs` (`HASHED`), so an edit to any of
those stales EVERY artefact loudly and costs the full rerun; imports from `emit-replay.ts` are not hashed,
and the byte rebuild is what catches a change through them. The gate recomputes each category with its
own Python `category()` and replays every plan row by row; the page's audit reads every example's replay
link back through the technique pages' reader. Counts are the artefacts', never typed here.

**Each 「可以咁擺」 board plays piece by piece** (since 2026-11-13, yachi: 「Create 示範 animations like
replay」). `frames()` replays the plan in the board's own frame (rows clear and drop) and `hand_steps()`
replays `pc-solver.ts`'s hold rule from the miss's own hand, refusing a step the hand cannot deal; the
frames ride in the figure's `data-frames` and one inline script (`SCRIPT`, nodes built, no markup sink)
steps them, with the numbered board as frame 0 so a page without JavaScript is unchanged. The
`check_pc_miss_section --selftest` held-flag mutant must be refused by that hand replay itself.

## C-Spin 冇砌 — holes cold-clear turned into a C-Spin and the player did not

`pipeline/sim/cspin-miss.ts` → `sessions/<date>/sim/cspin-miss-facts.json` → `pipeline/cspin_miss_section.py`
(region `cspin-miss`, in `SELF_INSERTING`, placed after pc-miss in the 練乜 tier), gated by
`check_cspin_miss_section.py`, rolled up into `docs/cspin-miss.html` by `pipeline/cspin_miss_page.py` (a 中盤手法
card). Asked for by yachi on 2026-11-16 (「搵埋cspin 機會miss 咗」, then 「剩係include cold clear 會砌 c spin 的」 and
plan A). A HOLE is a row with one empty cell, filled under it and open above; it is a WINDOW from the first board
where the row above beside it is also one short (eight filled, the cell over the hole empty), if it appeared after
the opener (0-based lock > 21), never became a ready C-Spin slot (a reachable full TST matching harddrop's C-Spin
boards) and was not fired through by a T-spin. cold-clear (the cc-coach rollout, the round's real queue and
garbage) plays 14 pieces from that board, and 21 more; the hole cell is carried through clears and garbage, and
the first placement on it decides: a T with a full spin clearing three is a TST, and it is a C-Spin only when,
within 21 locks after it, a T makes a full spin clearing two whose cells cover both cells the TST leaves for it: the cell over the
TST's spine and the cell under its nose, each carried through clears and garbage and still empty until that T (harddrop's
C-Spin page: a TST and then a TSD; yachi, 2026-12-01: 「C spin 好似係tst + tsd」). A TST alone is tallied apart
(`cc_tst`, `human_tst`), never as a C-Spin. A CASE is a window where cold-clear built a C-Spin and the player did
not; at none of them was the slot ready at one of the player's T's (`ready_at_t`, gated), so none is a misdrop. A case where the player fired a TST through the hole but no TSD followed is drawn in its
own subsection. Bot and simulator output: no claim id, no ✓, and cold-clear is a bot,
not the right answer, which the section says.

**cold-clear's steps are committed inside the artefact** (each window's `cc.steps`, cut at the TSD, or at the TST or the deciding step when none follows),
so `cspin-miss.test.ts` rebuilds EVERY night byte for byte from the replays and those steps without re-running
the search; the md5s of the emitter, `cc-positions.ts`, the C-Spin boards and the coach harness stale every
artefact loudly. Re-running cold-clear is `cspin-miss.ts --windows` → the coach → `--cc <jsonl> --out`. Of the
four rules the test mutates on 10-20, only the opener cut moves the windows; the slot check and the full-spin
rule are measured EQUIVALENT there and named (`NO_SLOT_MOVES`, `ANY_SPIN_MOVED`), dropping the TSD rule moves one
verdict (`NO_TSD_MOVED`), and `CC_TST_CSPIN` pins, over every night, cold-clear's TSTs and how many a TSD
followed, so the day any of them changes is a red build. Counts are the artefacts', never typed here.

## 重播 — the animated replay, the third quarantined section

Two boards side by side, stepped lock by lock. **Simulator output, quarantined exactly like the
forecast and opener sections**: one engine, no board snapshot in the `.ttrm` to check it against,
so the artefact says `report_eligible: false` and nothing that draws from it carries a claim id, a
✓ badge or a `data-claim`.

| piece | where |
|---|---|
| emitter | `pipeline/sim/emit-replay.ts` → `sessions/<date>/sim/replay-facts.json` (regenerate with the Commands-block line; one per session, none for `subsets/`) |
| test | `pipeline/sim/replay.test.ts` — the committed artefact must rebuild byte for byte, every timeline must decode back to the engine's board, and `ADMISSION_EXCEPTIONS` / `KNOCKOUT_EXCEPTIONS` are **named lists**, not bounds |
| report section | `pipeline/replay_section.py` + `pipeline/replay_player.js` (inlined), region `round-replay`, in `SELF_INSERTING`; it replays the round `generators._intense_round` picks, so it is the same round as 最癲一局 |
| gate | `pipeline/check_replay_section.py` (re-render, quarantine sentences `REQUIRED`, no badge, no `innerHTML`); `--selftest` plants the corruptions |
| whole-night page | `pipeline/replay_page.py` + `replay_page.js` → `docs/<date>-replay.html`, rendered (not copied) by `bin/build-docs`, so `--check` byte-compares it; `python3 -m pipeline.replay_page --selftest` |

Three things the wording must keep. **The garbage hole columns are the engine's seeded-RNG holes**:
they agree with the game's own counters and are never observed directly, so the copy must never call
them the recorded columns (the `oracle-source.ts` caveat is the same problem). **The ending comes
from `gameoverreason`, not from the engine.** The engine's own topout is recorded beside it as
`engine_knockout`, and where the two disagree the board after that point may not be the game's. **The
verified prefix is shown as a boundary on the board, not as a ✓.** It is what the `verifiedBoundary`
walk in `verified-prefix.ts` reached; `verifiedIndex` is now that walk's projection, not a second
copy of it.

**The whole-night page labels openers and mid-game techniques in its key moments** (`pipeline/replay_labels.py`,
since 2026-10-22): an `opener` moment at every route stage a case reached inside the verified prefix (bag-1 board,
bag-1 T-spin, bag-2 board, each snapshot, a drawn Perfect Clear) and a `technique` moment just before every
technique hit's T, read from the route and technique artefacts in `pipeline/sites.py` — the ONE list of sites,
which `bin/build-docs` now imports instead of keeping its own. Every label is re-checked against the page's own
decode (`decode_boards`; the board equals the drawing by occupancy in the recorded hand, or the technique window
fires through `window_fires`), and a label that fails is a build error, so `build-docs --check` runs all of them;
`python3 -m pipeline.replay_labels --selftest` plants a wrong lock, hand and a stale artefact. Several pages
matching one board are joined in ONE moment, never chosen between; the page must carry `replay_labels.SENTENCE`
(no label is no evidence the opener was not played). A technique hit that fails its artefact's `qualify` rules (every technique page) gets no key
moment at all (since 2026-10-23, yachi's call: every 社畜 window hit in the corpus failed them, so the labels only ever said
「not this technique」); the artefact still holds each one, and the selftest flips one to qualifying and
must see a label appear. The report's 最癲一局 region passes no labels and is unchanged.
TKI-3, PCO, DT Cannon and the harddrop-field columns are NOT labelled: `opener-facts.json` holds their counts, not
which rounds matched, so labelling them means an emitter change that re-emits every session's artefact.

**Every replay link has a video link beside it, for a night with `sessions/<date>/video/video.json`**
(since 2026-11-05, yachi: 「whenever there's replay references」). `pipeline/video_links.py` is the one
reader: a round opens at its `play_start_s`, a moment at `play_start_s + frames/60` (a replay frame counts
from the round's start; its first lock lands under a second in), both `link_lead_s` early (1 s in every night's video.json) and floored to a
second. `replay_links` adds an EMPTY `a.rl-v` after each replay link (drawn by its injected CSS, so
`_same_text` holds) plus a 影片 row under each match card's pips; the replay page's ▶ link follows the
playhead; the technique, route, DPC and second-PC case links and the report's routes-techniques cells
carry 「▶ 影片」. Video tier: never badged or counted, and a night without the file gets no link.

**A new `video.json` is not done when `video_snap` prints a small `max_snap_s`.** That number is
the largest |snap − prediction| over rounds that each found *a* GO inside a 2 s window. Extra GOs
are common (the 2026-11-26 VOD has 82 GOs for 75 replay rounds: some mid-round false jumps, some
between matches). `max_snap_s` does not prove the snapped GO is the right round, and a unique
nearest GO can still be the wrong one if the real start sits just outside the window. yachi on the
11-26 links: 「喺直播影片睇呢一刻 link 時間錯哂，唔好再錯」. The mandatory check is
`python3 -m pipeline.video_verify sessions/<date> --video <mp4>`: at every `play_start_s` the
in-game FT7 score must equal that round's pre-round running score from `facts.json`, the boards
must be a start of a round (not mid-play), and the opening piece sequence on screen (current
piece + NEXT queue, by colour) must match that round's replay `seq` (current = seq[0], NEXT =
seq[1:6] at GO; a first-piece hold, or a last countdown frame still showing seq[0:5], is the
same bag). Win counters alone are not enough: two rounds can share a score, and 11-26 m7r10
(yachi: 「第7場第10局 html replay opening not match YouTube」) had the right 4-5 score and the
right TZOSIL bag at t=6524, but the HTML replay still *looked* wrong because it drew
`facts["players"][0]` (yachi) on the left while the VOD seats pinglamb left / yachi right.
When a night's `video.json` records `video.seats` (left-to-right names on the VOD), the replay
player must lay the boards out in that order; do not change `facts["players"]` or slot colours
to get there, and do not invent a timestamp shift when the bag already matches. The same
command also checks every in-round moment link
(report 「睇第一次（mXrY，落 T 之前）」, `<a class="rl-v">` title 「喺直播影片睇呢一刻」 — that
is the tooltip yachi named). Those times are `floor(play_start_s + frames/60 - link_lead_s)`
(`video_links.moment_url`; `frames` is the replay's cumulative 60 fps count from GO to the T
lock). At the linked second the FT7 *win counters* must match the labeled round: 0-0 is r1 of
that match, score a-b is round a+b+1 (yachi: 「00 係第一round」「果個係勝利數字」 — this is
the on-screen win count, not video t=0:00). The T-spin itself should appear within about two
seconds after the link (the 1 s lead, plus flooring, plus the banner). `video_snap --write` runs
this itself and will not write a file that fails. It also refuses an *ambiguous* prediction (two
GOs inside `WINDOW_S`) or two rounds snapping to the same GO, instead of guessing. `--selftest`
covers both tools (CI: "Check video snap and frame verification"), including a mid-round score
bar planted as the wrong round and an opening-queue fixture that must match m7r10's TZOSIL bag
and must be refused when labeled as m7r9's TIOJSL bag. Do not ship a file whose times were only
clock-aligned, only snapped, or only inspected by storyboard thumbnails. A night whose VOD
cannot be downloaded stays `stream_clock` and must keep saying so; do not invent a frame check
you did not run. The 11-26 committed times *were* the right GOs (all 75 scores *and* all 75
opening bags) *and* the nine 「落 T 之前」 moment links landed in the labeled round, with the
T-spin banner 0–0.5 s after `t_lock` and 1–2.5 s after the link, when checked against the 360p
file of `5EaYQ3zemvo` (7222.8 s locally, 7223 s on YouTube; not a trimmed re-upload). The m7r10
opening complaint was a seating mismatch, not a wrong `play_start_s`; `video.seats` for that
night is `["pinglamb", "yachi"]`. The earlier gap was that nothing in the pipeline had required
the score, moment, or opening-sequence check.

**Seven nights have a video.json (since 2026-11-06, yachi: 「scan all live in that channel」).** The
channel that streamed 11-05 has a live stream for 09-10, 09-18 (two streams; a match names its stream
with `video`, an index into `video` + `more_videos`, and `check` resets the round clock per stream),
09-19, 10-22, 10-29 and 11-01; no other night has one. Only 11-05 was downloaded and frame-snapped.
The other six could not be downloaded from the container, so `pipeline/video_clock.py` writes them
from two clocks (a replay's `ts` is the match end; the VOD starts at YouTube's `startDate`) with two
constants fitted on 11-05 (`--selftest` measures them against 11-05's frame-snapped starts;
`--check` that the committed files are what it writes). Their `alignment.kind` is `stream_clock`, and
the 影片 section's closing sentence says the times are aligned from the clocks and never checked
against frames.

**Every player-round admits since 2026-10-31.** `TL_DEFAULTS` in `oracle-source.ts` had `clutch: false`;
TETR.IO's own options list (tetr.io/js/tetrio.js, the 2026-10-23 build, read by hand that day; nothing
of it committed, so a new build is not noticed) defaults it to true. With clutch the game walks a piece
that spawns into the stack up until it fits, provided the last lock cleared a line; without it the
engine overlapped or blocked the piece, and every one of the twelve `ADMISSION_EXCEPTIONS`, the two
WINNER entries of `KNOCKOUT_EXCEPTIONS`, all of `attack-facts.test.ts`'s anchor exceptions and all
fourteen of `finesse-facts.test.ts`'s went with the change. The 28 `topout` deaths the engine survives
remain, unexplained. `tools/cc-coach/extract-positions.ts` carries its own copy with `clutch: false`
and was not changed: it feeds the bot, not a published figure.
**2026-12-12 holds the first exception since then**: yachi's m2r7 (`replay-2026-12-12-02.ttrm` round 6) counts
one hold more in the engine than in the replay (50 against 49) at a topout the engine reproduces (`engine_knockout`
agrees). It is named in `replay.test.ts`'s `ADMISSION_EXCEPTIONS`, not explained.

The engine hooks the emitter needs are **opt-in**. `createEngine`'s `date` defaults to the wall clock
as before, and `TL_DEFAULTS` is only exported, so every pre-existing `sim/*.json` re-emits
byte-identical. Keep it that way. The emitter reads the engine directly; it does not change what
`runCaseOracle` returns.

**`runCaseOracle` replays through Rust** (since 2026-11-14): `pipeline/sim/oracle-rs`, the vendored
Triangle engine ported for the rule set and paths `oracle-source.ts`'s harness reaches (MIT, `NOTICE`),
loaded through bun:ffi by `oracle-native.ts`, which builds it on first use when stale (CI builds it in
the typescript job) and refuses any other rule set with an `unsupported` error. `runCaseOracleTs` stays
the reference; `ORACLE_NATIVE=off` selects it, and the oracle cache keys on which one ran.
`oracle-native.test.ts` holds the two SimResults equal as JSON, key order included (all of 2026-10-20
and a fixed sample by default, every player-round with `ORACLE_NATIVE_FULL=1`, which the weekly run
sets), `f64::ln_1p` equal to `Math.log1p` bit for bit on the garbage formula's arguments, and the
kick and piece tables in `oracle-rs/src/data.rs` equal to what `gen-oracle-rs-data.ts` renders from the
vendored engine. **`emit-replay.ts`'s `runPlayer` runs through the same crate too** (since 2026-11-16):
`oracle-rs/src/trace.rs` records per lock exactly what `instrumentEngine`'s hooks record, and
`replay-native.ts` decodes it into `runPlayer`'s return value, refusing an unsupported rule set or date era
as `oracle-native.ts` does. `runPlayerTs` stays the reference; `REPLAY_NATIVE=off` selects it.
`replay-native.test.ts` holds the two return values equal as JSON, key order included (all of 2026-10-20 and
a fixed stride elsewhere by default, every player-round with `REPLAY_NATIVE_FULL=1`, which the weekly run
sets). **So do the attack and finesse emitters' engine runs** (since 2026-11-16): `oracle-rs/src/facts.rs`
records per lock what their listeners read (the piece, `falling.keys`, its cells and the soft-drop flag at
`falling.lock.pre`; lines, spin, b2b, combo, `garbageCleared`, the Perfect Clear and `rawGarbage`; the keys
pressed on the piece), `facts-native.ts` decodes it, and each emitter's `runRound` builds its records from
it with its own TS rules (classify, split, the finesse table, which a TS engine still builds). `runRoundTs`
stays the reference in each; `ATTACK_NATIVE=off` / `FINESSE_NATIVE=off` selects it.
`attack-native.test.ts` and `finesse-native.test.ts` hold the two equal as JSON (the finesse one under
both mutants too): all of 2026-10-20 and a fixed stride elsewhere by default, every player-round with
`ATTACK_NATIVE_FULL=1` / `FINESSE_NATIVE_FULL=1`, which the weekly run sets. Every `attack-facts.json`
and `finesse-facts.json` re-emitted byte-identical under the port; nothing committed hashes the files it
touched. The native path throws where the TS listener's checks would have ended the round silently
inside the engine's catch. Every other engine an emitter builds directly (the opener emitter, the route and
technique demo planners, cc-selfplay) is still the TS engine. The import-closure scanners (`oracle-cache.test.ts`, `check_preregistrations`) follow TS/JS
imports only; the crate's sources are covered by the cache's tree hash, not by those walks. Both speed-ups (the oracle's on 2026-11-14, the attack and
finesse runs' on 2026-11-16) were measured once and are not quoted here.

**`forecast.ts`'s T-spin search runs in Rust too** (since 2026-11-16): `bestTspin` calls
`pipeline/sim/forecast-rs` through bun:ffi (`forecast-native.ts`, built on first use when stale; CI builds
it in the typescript job), the same BFS — spawn, move order, the 40000 cap, the two dedup keys, the first
strictly better spin winning, `rows` and `floor` — on a bitboard. `bestTspinTs` stays the reference:
`FORECAST_NATIVE=off` selects it, a board that is not 40 × 10 falls back to it, and so does every call
under `withBfsTrace`, whose queue figures are the TS search's own. `mutate-forecast.ts` patches
`bestTspinTs`, so it runs its suite with `FORECAST_NATIVE=off`; without that every BFS mutant survives.
`forecast-native.test.ts` holds the two answers equal as JSON on every board the metric asks about
(collected through `withBestTspinBoards`): all of 2026-10-20 and a fixed sample by default, every
player-round with `FORECAST_NATIVE_FULL=1`, which the weekly run sets. Every `forecast-facts.json` re-emitted
byte-identical under the port; `forecast-events.json` hashes the port's two files beside `forecast.ts`, so
only its md5 line moved. The speed-up was measured once, on 2026-11-16, and is not quoted here.
