# DPC, Forecast, SDPC loop, Second PC, TST openers, video examples

Moved out of CLAUDE.md on 2026-12-22 under the same headings.

## DPC 頁 — what the first T-spin after a Perfect Clear was built on

The setups are とんぼ_テトリス初心者講座's video 「【テトリス初心者講座】超火力！TDパフェ後のDPCテンプレ解説」
(`1Wr8VbNfnIg`, since 2026-10-29, at yachi's request; it replaced harddrop's six DPC pages). Its catalogue
pages (603 s to the end, one per case: the left-over piece and the order, 組み方 and パフェ boards) are READ
off the frames by `extract_dpc_setups.read_frame` (palette sampling; a cell matching no colour is a
failure, never a guess) into `pipeline/openers/dpc-setups.json`, and the reading was compared board for
board with an independent hand transcription, which agreed on all of them. The video never draws the T:
each setup's T is DERIVED as the unique placement completing two rows, and every パフェ board's grey
cells must equal that TSD's residue, which is the video checking itself. The 2ラインパフェ page is no
T-spin setup and is recorded without a setup entry; p10's two setup names come from the teaching part,
a reading the page says is one. No frame is committed; the download's sha256 is ours alone (SnapYT), and
nothing refetches it weekly: `--video <mp4>` re-reads every page and is run by hand.
`pipeline/sim/dpc-facts.ts` → `analysis/dpc-facts.json` takes every PC
point and the first full or mini T-spin that clears within 15 locks after it and before the next
PC, strips complete garbage rows from the bottom, and compares the board before that T with every
drawn setup by occupancy, as drawn and mirrored, with the T's own cells. The video draws nearly every
shape in both hands, so `noMirror` changes no outcome on the corpus (named in the test). `docs/dpc.html` from
`pipeline/dpc_page.py` + `dpc_prose.json` is the 中盤手法 group's last card; it draws every board of the
video once and links each page at its time. Same quarantine as the technique pages: no claim id, no ✓, no demo.

Two things the wording must keep. **The PC points are anchored**: per player-round the simulator's
board-empty count must equal `clears.allclear` (twice-extracted), and the artefact refuses to
build otherwise. **The board after a PC is mostly past the verified prefix**, because the game
sends that PC's attack in packets the oracle sends as one; every case says whether it is verified,
and the page prints both counts. It is NOT in `TECHNIQUE_SITES` (`replay_labels` and the report's
routes section read that list); `bin/build-docs` renders it in its own loop. Counts, the named
`MATCHED` list and the Shachiku cross-check live in `dpc.test.ts`, never here.

## T-Spin Forecast 頁 — a slot built, roof and all, before a line clear makes it doable

The rule (yachi, 2026-11-14, on the live `QheX1_UP5W4` at 2:52, left player's STSD): the T-spin's slot
and its roof are fully built while the spin is NOT yet doable, and a later line clear makes it doable.
A slot over a floorless Tetris well counts, so does a floored slot dropped by a Tetris elsewhere; a roof
placed AFTER the clear does not. In `forecast.ts`, `bestTspin` returns the `floor` the T stands on and
`localiseMechanism` reads the slot as roof..floor, so a clear between the T and its floor is the
`line-clear` mechanism (it was `access` before). The corpus count did not move (re-derive from
`analysis/forecast-events.json`, never from here); every `forecast-facts.json` is unchanged.

`pipeline/sim/emit-forecast-events.ts` → `analysis/forecast-events.json` lists every counted forecast
(the same loop as `emit-forecast-facts.ts`'s tally, a copy held equal per (session, player) to each
`forecast-facts.json`'s `forecast_total` by `forecast-events.test.ts`, which also rebuilds it byte for
byte). `pipeline/forecast_page.py` + `forecast_prose.json` → `docs/forecast.html`, a 中盤手法 card
rendered in `bin/build-docs`'s PC-page loop: every event drawn at roof, clear and T, linked to the replay
position before its T, plus the examples read off the live video (`pipeline/openers/forecast-video.json`,
video tier, in no count; read at 10 fps by palette and checked by eye, nothing committed of the video).
Same quarantine as the technique pages; the page prints counts and no `%`.

## SDPC 循環頁 — stick spin's SDパフェ into くるまDPC, read off one video

JayKob's quickplay video `ey8jYVawDBs` (yachi 2026-11-11: 「Add opening sdpc looping」; yt-dlp `-f 298`
through a Tailscale exit node) loops two halves the repo already transcribes: stick spin's SDパフェ route
(bag1.left → bag1.pc TSS → 2.sd TSD → an SD Perfect Clear, 20 pieces, the O left over) and とんぼ's
くるまDPC (`p01.000`, a TSD into a 4-line PC, 15 pieces); 35 pieces is five bags, so the board is empty at a
bag's start again. `pipeline/openers/sdpc-loop.json` adds NO board, only times: the Perfect Clears (by eye,
ALL CLEAR banner) and every frame whose bottom 8 rows equal one of those boards by occupancy, all 80 cells
(the reader is in `check_sdpc_loop.py`; `--video` re-reads and must give the committed reads byte for byte).
The gate checks route order per stretch between PCs, one half per stretch, and the 20 + 15 = 35 arithmetic
from the two transcriptions. `pipeline/sdpc_loop_page.py` → `docs/sdpc-loop.html`, a 定式路線 card rendered
in its own `bin/build-docs` block; its figures are recounted from the read and from stick spin's and the DPC
page's corpus artefacts. Video tier: in no count. The loop's end is the video's own caption, quoted.

**Every combination that closes the loop is built and replayed** (yachi 2026-11-11: 「用engine verify, 同搵曬可能所有
example可能性出嚟」). `pipeline/sim/sdpc-loop-demos.ts` → `analysis/sdpc-loop-demos.json`, CONSTRUCTED like the route
demos: every stick spin `2.sd.pc#N` / `2.mochi.pc#N` demo (20 locks, as drawn only; a mirrored loop is a mirror of
one) × every とんぼ DPC setup × its PC patterns, as drawn and mirrored, whose first piece is the SD's leftover. The DPC
half is planned from an empty board (leftover first, bag 4's T last into a full TSD, bag 5 into the 4-line PC; no
hold; the setup heading's 「A>B」 read as a bag-4 dealing order, tried first and recorded as `condition_met`), and the
whole 35 locks are replayed on a fresh engine that must agree lock for lock, end empty after locks 20 and 35, and
credit exactly TSS TSD PC TSD PC. Identical drawings are built once (`dpc_unbuilt`, `same_as`). SD Perfect Clears
whose leftover no catalogue DPC starts with close nothing, and the page lists them. `sdpc-loop-demos.test.ts` holds
the byte rebuild, the re-run, an independent decode and completeness; `pipeline/sdpc_loop_demos.py` renders
`docs/sdpc-loop-demos.html` (via `sdpc_loop_page.render_all`: a combination table per leftover linking every loop,
each DPC half's board before its T, decoded again by `replay_section.decode_boards` in the audit). Counts are the
artefact's, never typed here.

## 第二次全消頁 — a Perfect Clear straight into a four-line one

harddrop's Second Perfect Clear page (one pinned revision; the sister page of queue-based setups is
recorded in `source.declined` with its reason) is transcribed into `pipeline/openers/secondpc-setups.json`
(gated by `extract_secondpc_setups.py`, discovered weekly by `check_wikitext_sources`). A board is a
SETUP (no `G`, no full row, whole pieces by count) or a SOLUTION (every row full, its `G` cells exactly the
occupancy of the setup before it under the same heading); a lower-case letter is harddrop shading a second
piece of that letter and is read as that piece. `pipeline/sim/secondpc-facts.ts` → `analysis/secondpc-facts.json`
takes consecutive PC points of a player-round and, when the second clears exactly four lines with no garbage
between, draws the pieces between them in the four-row kept-rows frame and compares that layout with every
drawn solution (letter for letter, mirrored with J↔L and S↔Z) and every setup (whole pieces, placed first).
Its PC loop is a COPY of `dpc-facts.ts`'s, and `secondpc.test.ts` holds its per-player `pc_points` and
`rounds_rowmap_stops` equal to the DPC artefact's. `docs/secondpc.html` from `pipeline/secondpc_page.py` +
`secondpc_prose.json` is a 中盤手法 card rendered in `bin/build-docs`'s DPC loop, not in `TECHNIQUE_SITES`.
Same quarantine as the DPC page. The cases are a named list in the test (none matches harddrop at the time
of writing); every other PC point is counted out by reason, and the accounting test makes them sum.

### 派牌次序 — which dealt orders build each SDPC Spin node, proved twice

`pipeline/sim/route-orders.ts` → `analysis/sdpcspin-orders.json` (`bun pipeline/sim/emit-route-orders.ts
--opener sdpcspin --out …`), CONSTRUCTED and quarantined like the demos: `report_eligible: false`, no
claim id, no page reads it yet. Per node it asks how many of the 7! = 5040 dealt orders a player with
one hold slot can turn into a placement order that builds the drawing. Counts and bitsets are read
off the artefact and its tests, never typed here.

**It splits into an engine part and a hold part, and only the second is proved.**

* **Engine:** the board after a bag places a SET of its drawn groups does not depend on the order
  (cells sit in diagram rows through the rowmap; a row clears when full). So the buildable placement
  orders are the paths of a subset DAG whose edges use the planner's own rules (rowmap, empty target,
  `reach()`, spin checks, `uLast` / `uFiresBefore`, `uLines`, the PC end) — NOT the page's order
  conditions, which is what lets the artefact test them (`cond`: stated, built∧stated, built∧¬stated,
  stated∧¬built). `nodeDag` throws when one subset is reached with two different boards, and `build`
  refuses a node whose parent leaves pieces unplaced. Seven nodes are partial bags (k < 7) and are
  named in the test.
* **Hold:** the stream is the dealt order plus `'*'`, the next bag's first piece, which may only
  enter the hold. Each step places the current piece (a), swaps it with the held one and places
  that (b), or, with the hold empty, holds it and places the next (c). The modes are `empty` and
  `next` (the first piece already held).

**Four theorems, each written twice and independently**: `spec/RouteOrders.dfy` (Dafny) and `lean/`
(Lean 4.35, no Mathlib). T1 order independence of the step-by-step lock with clear and rowmap. T2 the
procedure (`accepts()`'s case order) accepts iff the step relation reaches the full set. T3 the counts:
Dafny's proved `AcceptsMemo` compiled to Python, or to Go with `--target go` as CI runs it (`spec/route_orders_data.py --check`) and Lean's
`native_decide` (`lean/check.sh`) each recount every node and must reproduce the artefact's counts AND
bitsets — three DP implementations agreeing, TS, Dafny and Lean. T4 an empty hold accepts exactly the
orders that holding the first piece does. Neither prover models Tetris: an edge is data, and that the
engine can make the move is TypeScript's and Cold Clear's.

**Cold Clear corroborates the edges' CELLS, never spins** (`emit-route-orders-cc.ts` →
`analysis/sdpcspin-orders-cc.json`, `route-orders-cc.test.ts`). Every edge is `corroborated` or
`ours_only`, the latter classed `tuck` or `180` and pinned by NAME. The re-query needs the binary, so it
runs only in the `oracle-image` job; elsewhere test 1 still checks the emitter's md5, so an edit to the
emitter stales the committed artefact everywhere.

Three things the gates do NOT establish, stated so nobody reads them in:

* **`placeStar` is equivalent on this data in all three implementations** — at the `'*'` at most one
  group is unplaced, so placing `'*'` as it is the swap or the plain placement. Dafny still kills it at
  the proof level; the data cannot. Until 2026-10-18 the TS switch did nothing at all (`'*'` mapped
  through `dealt.get('*')`), and its test called that 「equivalent by construction」.
* **The mutation suites pin the planted rules, not T2 in general.** Since 2026-10-18 both count a kill
  only on a real proof error: `spec/mutate-routeorders.sh` refuses a parse or resolution error as
  HARNESS (a built-in control checks that) and prints which lemma carries each error, and
  `lean/mutate.sh` counts a kill only when a named witness in `HoldWitness.lean` / `T1Witness.lean` is
  refuted by `decide` — a mutant that breaks a `cases` by name is UNRESOLVED. Before that, every Lean
  T2/T4 kill was an elaboration error and several Dafny kills were a witness while the main theorem
  timed out. Two limits stay: the Lean T4 mutant is refuted by the same fact as the T2 case-(c) one,
  so its 「6 of 6」 covers five distinct mutations, and its planted `acc` disjuncts are a second text
  copy of `HoldMutants.accM` that nothing checks against it.
* **`full_ok` is true on every committed node**, so it is tested by controls rather than by the data:
  a `full_ok: false` fixture in `route-orders.test.ts` test 7, and `route_orders_data.py --check`
  re-running one node with `full_ok` flipped and requiring zero counts.

CI: `spec` verifies `RouteOrders.dfy` and runs its vacuity controls on every push, `spec-recount` runs the T3 recount (Go target) beside it, and `spec` runs
both mutation suites on the schedule; `lean` installs Lean by sha256 (GitHub's asset digest, one
authority) and runs `lean/check.sh`, with `lean/mutate.sh` on the schedule. A bare `lake build` fails
on a clean checkout because `RouteOrders/Generated/` is gitignored — always `bash lean/check.sh`.
Run Dafny and Lean one at a time: the Dafny mutants' limits are wall-clock.

## TST 開局排名頁 — every two-bag TST shape, counted and ranked (since 2026-11-21)

`docs/tst-openers-held.html` (the reference page; its card is replaced by the T-placed page's, see below) ranks the two-bag boards on which a stood T clears three rows: for each,
how many ways the first two bags can build it and how many dealt orders allow it, and then how often a bag-4 Perfect Clear follows. It is
CONSTRUCTED and quarantined like the route demos: nobody played these boards, `report_eligible: false`, no claim id, no ✓, in no count, and every
shape count on the page is the artefact's, never typed here or in the prose.

| piece | where |
|---|---|
| shape transcription | `pipeline/openers/tst-openers-shapes.json`, checked by `extract_tst_opener_shapes.py` (default run, `--selftest`, `--wikitext-dir <dir>`) |
| counter + sampler | `pipeline/sim/tst2bag-rs` (binaries `tst2bag` and `pc4`; path dependencies on `oracle-rs` and `pc-solver-rs`; `Cargo.lock` committed, `target/` ignored) |
| merge emitter, artefact | `pipeline/sim/emit-tst-openers.py` → `analysis/tst-openers.json` |
| test | `pipeline/openers/tst-openers.test.ts` (bun; builds the crate on first use, skips its re-run half loudly without cargo) |
| page | `pipeline/tst_openers_page.py` + `tst_openers_prose.json` + `.css` + `.js` → `docs/tst-openers.html`, rendered by `bin/build-docs` (audit inside `render_all`; `--selftest`) |
| worked PCs | `pipeline/sim/tst-pcex-rs` (binary `tst-pcex`, path dependency on `pc-solver-rs`) run by `pipeline/sim/emit-tst-pc-examples.py` → `analysis/tst-openers-pc-examples.json`: per card's displayed tiling, the first bag-3 deal the solver clears and the first proved-impossible bag-3 deal with a bag-4 deal that clears, each with the solver's plan. Drawn folded on each card, step-numbered; the page audit replays every plan from the card's residue (hold rule, shapes, clears, empty at the end). Examples, not figures. `--check` re-runs it in seconds (typescript job) and refuses an artefact built from another `tst-openers.json` |

What re-derives what. The shape gate re-reads every shape from its recorded drawing (cells, slot, three rows cleared, uniqueness) and the
committed routes files; its selftest plants a moved cell, a T that clears fewer rows and a duplicate. The test pins the artefact's md5s (crate
sources, both dependency crates, the shapes file), re-runs a cheap set of shapes and two bag-4 lines named in it through the built crate, and
checks every tiling of every shape with its own TypeScript invariants, each with a mutant. The page audit recomputes each card's figures from
the artefact. **What nothing re-runs in CI is the full recount** (hours of CPU for the counter and the sampler; the sampler is deterministic from
its input line), so `bin/emit-corpus` names the artefact and skips it always, even with `--all`. **Nor are the unpinned sources re-read**: the
harddrop wikitext the harddrop shapes were read from carries no revision pin, and the johnbeak fumens and the one hand-drawn board are recorded
rows only. A shape from one of those is as good as its transcription and no better; ROADMAP.md lists them.

**Two pages, and the first is kept as the reference (since 2026-11-22, yachi: 「Replace the page, but keep the page as reference」).**
`docs/tst-openers.html` is now the T-placed ranking, below. The previous page (ranked by a FIXED bag 1: the counter's `FIXED=1` mode
takes every bag-1 board, one placement each of IJLOSZ with the T held, and counts the 5040² two-bag deals that end on a tiling holding
it, cumulative by leftover class; the card draws the board with the largest rate x PC) is `docs/tst-openers-held.html`, rendered by the
unchanged `tst_openers_page.py` (`OVERVIEW = "tst-openers-held.html"`) from `analysis/tst-openers.json`, with a `ref` note and a link to
the new page. Its figures, crate, emitter, test and worked PCs (`analysis/tst-openers-pc-examples.json`) are exactly as in the table above.

**The T-placed ranking (the new `docs/tst-openers.html`).** Same shapes, a different question: the board before the stood T is six pieces
(the T already placed), the two bags are dealt, and the page counts the deals that build a tiling holding that board, per leftover class,
at four soft-drop budgets (0 / 1 / 2 / inf extra inputs, `cum` keys `"0"`, `"1"`, `"2"`, `"inf"`, cumulative over the classes ordered by
p5). Per board: built = `cum[-1]/N2`, pc3 given built = `pc3n/(cum[-1]*BAG)`, joint = `pc3n/(N2*BAG)` (BAG = 5040, N2 = BAG²); all
figures are exact fractions re-derived by the page audit, floored for print.

| piece | where |
|---|---|
| counter + sampler | `pipeline/sim/tst2bag-tp-rs` (path dependencies as `tst2bag-rs`; `Cargo.lock` committed) |
| emitter, artefact | `pipeline/sim/emit-tst-openers-tp.py` → `analysis/tst-openers-tp.json` (schema `tst-openers-tp/5`; /1 placed boards, /2 held, /4 families, /5 exact families) |
| test | `pipeline/openers/tst-openers-tp-checks.ts`, registered by `tst-openers-tp-{inv,mut,fam,rest}.test.ts` so bun's `--shard` spreads its slow tests |
| page | `pipeline/tst_openers_tp_page.py` + `tst_openers_tp_prose.json` + `.css` + `.js` → `docs/tst-openers.html`; reuses `tst_openers_page`'s card, tiling and PC-replay functions; `--selftest` plants the corruptions |
| worked PCs | `emit-tst-pc-examples.py --tp` → `analysis/tst-openers-tp-pc-examples.json`, lines from `tst_openers_tp_page.pcx_lines()` (every live class of every card since 2026-11-22, not only the drawn one); `--tp --check` re-runs it in CI |
| hold-swap families | `pipeline/sim/tst-b1vec-rs` (binary on `oracle-rs`; `Cargo.lock` committed, `target/` ignored) → `analysis/tst-openers-tp-b1.json` (`tst-openers-tp-b1/1`): per kept board a 5040-char string, one char per first-bag order, the least soft-drop cost `min(s,9)` of a first-bag build of that board or `.`; merged into `analysis/tst-openers-tp.json` (schema `tst-openers-tp/4`, `boards` byte-identical to /2) by `emit-tst-openers-tp.py --b1-merge --families`; `--check` recomputes every family from the vectors in CI, `--cross-check <tst2bag-tp binary>` re-counts a sample through the pinned counter (`MULTI=1 B1ONLY=1 SDB=n`, which returns 5040 x the orders with cost <= n); the test re-derives all families independently |
| pruned variants | `pipeline/sim/tst-d-rs` (binary `tst-d`, on `oracle-rs`; `Cargo.lock` committed) → `analysis/tst-openers-tp-x.json` (`tst-openers-tp-x/1`): every candidate board below the threshold that is a listed layout less one piece, with its cum per budget built by F1 from tst-d's bag-2 counts D and its own first-bag vector; X1-X5 in the emitter's docstring. `--x-verify` (tst-d against the committed cum on every kept board) is the hard gate, run offline; CI's `--check` re-derives the families from both files |
| builds | `pipeline/sim/tst-build-rs` (binary `tst-build`) run by `pipeline/sim/emit-tst-builds.py` → `analysis/tst-openers-tp-builds.json` (`tst-openers-tp-builds/1`, constructed): per card and live class, one placement order the engine plays from empty (bag 1 first, soft-drop counts) ending on that class's tiling with the TST slot open. Clicking a class tile in 「睇晒 N 種收尾」 steps it and shows that class's worked PCs (yachi 2026-11-22: 「㩒去啲其他形，出咩好？ 3 巡PC 方法？」). The page audit (`audit_builds`) checks every build against the drawn grid, whole pieces, bag 1 first, soft-drop sums and the TST cells, and replays every worked PC; `--check` re-runs it in CI (about two minutes) |
| dealing orders | `pipeline/sim/emit-tst-orders.py` runs `tst-build` with `ORDERS=1` → `analysis/tst-openers-tp-orders.json` (`tst-openers-tp-orders/5`, constructed): per card and live class, the set `w` of the 5040 dealt orders of bag 2 that build it (bag 1 on the board, the kind it left out in the hold, one hold slot, `tst2bag-tp-rs`'s FCounter restricted to that class's tilings; base64, one bit per order in the emitter's `perms()` order) and its counts with bag-2 soft drops <= 0, 1, 2, any; and per card a DECISION LIST `plans[card]` (yachi 2026-11-23: 「呢個組合先就砌呢個形，其他合就砌另個形」, superseding 11-23's per-class yes/no rules). It walks the live classes in class order (best p5 first) over U, the orders some class builds: each step is a greedy list of rules (conjunctions of at most `RULE_MAX` (3) precedences 「A dealt before B」, each minimal under dropping one precedence) whose orders inside U all build that class, a rule's count is what it adds when picked, and the step's orders leave U; `else` is a class building every order left, `open` what no step settles, `none` the orders no class builds. **Since schema /5 (2026-11-24, yachi: 「make sure 其他地方都冇呢個bug class」) the list walks ALL 5040 orders**: first `nr` rules decide orders no class builds (→ 砌唔到), and every rule and the `else` step is checked against every order still undecided. Before, they were checked against U alone, so a rule or `else` could hand unbuildable orders to a class (Tsar Cannon 1 without 180 read 「任何次序都」 over orders that build nothing); `none_open` counts unbuildable orders no rule decides. The list is at the ANY soft-drop budget (the page says so), not the page's default. Before writing, the emitter reproduces every board's `cum` at every class and budget from these strings and the bag-1 vectors (cum_b[k] = Σ_s n_s · #(orders whose least cost over live classes 0..k is <= b − s)); the order index is the emitter's, so the binary prints its own table (`PERMS=1`) and the emitter refuses to run unless it equals `perms()`. The class panel prints the list (three rules per step, the rest folded), each step's class a button opening that class's panel; `audit_orders` re-walks every plan from `w` (validity inside U, minimality, counts, step order, `else` coverage, `open`, `none`, the island). A `no180` section (yachi 2026-11-24: 「加埋如果冇180 rotation」) holds the same `orders` (no `pairs`; a class may have none) and `plans` with the engine's search run with `NO180=1`, i.e. no 180 rotation for any bag-2 piece; bag 1 is NOT recomputed (its vectors' crate is pinned elsewhere), and the panel's 有 180 / 冇 180 toggle says so. The audit walks both sections and requires every no-180 order of a class to build it with 180 too. `--check` re-runs it in CI (under a minute) |

**Two rankings, no-180 the default (since 2026-11-30, yachi: 「全部by default no 180 spin」, 「兩個都留,加切換」).**
`docs/tst-openers.html` is now the NO-180 ranking (every count, bag 1, bag 2 and the bag-3 PC, with no 180 rotation;
`NO180=1` on `emit-tst-openers-tp.py`, `--no180` on the builds, orders and worked-PC emitters, every artefact a
`-no180` twin of the 180 one, recounted once in `tst-recount.yml`), and `docs/tst-openers-180.html` the 180 one. Boards
and classes differ between the two sets, so each page loads its own builds, orders, PCs and sets
(`tst_openers_tp_page.SPIN_PAGES`), and each carries a line switching to the other (`spin_line`, audited by `spin_bad`,
mutants in `--selftest`). verify.yml's typescript job re-checks the five no-180 artefacts side by side in one step.

**Enumerated finishes and the pair prune (since 2026-11-29, yachi).** Every opener's finish shapes were enumerated
once in CI (`tst-enum.yml`, dispatch only) and the finishes whose bag-3 PC rate exceeds a threshold were catalogued
(`analysis/tst-openers-tp-enum.json`; 85% at first, 92% since 2026-12-06, see below); the ranking was then recounted once in CI (`tst-recount.yml`, dispatch
only, five sharded stages). Neither workflow runs on push or schedule, and `bin/verify-repo` plans their jobs as
CI-only. The prune is now by PAIR (`prune.by == "pair"`): a board is kept when its upper bound plus its mirror
board's exceeds 9/25, so a mirror pair is kept or dropped together; the ranking is by the two-hand pair joint
with the single-hand figure as a toggle, and cards are drawn only above 60% joint (`CARD_MIN`). Counts are the
artefact's, never typed here.

**The PC solver's prune is cols_ok since 2026-12-06 (yachi: 「pc-solver 個%4 剪枝唔穩陣」).** The old prune
rejected a state whose 4-connected empty regions were not each a multiple of four; a line clear joins regions, so it
was unsound (a fuzz in `pc-solver-rs`'s `prune_soundness` test found solvable boards it rejected; the test keeps that as
a control and requires cols_ok to reject none). cols_ok links columns c and c+1 when some row has both empty and requires
each linked block to hold a multiple of four empty cells; `pc-solver.ts`'s `regionsOk` is the same rule under its old
name. It only ever returned false negatives, so every pc3 / p5 / pc-miss figure before it was a LOWER bound. Everything
that reads the solver was recomputed: the pc-miss artefacts, the held artefact (`tst-held-recount.yml`, dispatch only),
the enum rescore, and the T-placed ranking (`tst-recount.yml`, both spins). On the rescore yachi chose to tighten the
catalogue to pc3 above 92% (795 shapes; ids re-assigned by `emit-tst-openers-tp.py`, kept shapes keep theirs, so an id
named before that date may now name another shape).

**Cataloguing a 52-cell finish.** `survey_ok` (`extract_tst_opener_shapes.py`) admits a shape when the
cells are a whole number of tetrominoes, from 36 to 52, the stack is at most 8 rows, and no row is
already full without the T. The counter then requires the stood T to be reachable as a full spin:
`f.spin == 2` (`Spin::Normal` in `oracle-rs`; a mini is code 1), `tst_ok` in `tst2bag-rs` and
`tst2bag-tp-rs`. A bag-1 board is kept when a search from empty builds it out of its own six pieces.
A placement under a filled cell spends one soft drop (`SDB`), and that bag-1 cost is subtracted from
the bag-2 budget (the hold-swap identity in the dealing-orders row), so a finish the survey accepts
can still drop out of a tight budget.

**Board names are regenerated, and mirror counts are per hand.** Kept boards are named on every emit,
upper bound descending then board key (`emit-tst-openers-tp.py`: placed `t<i>`, held `h<i>`).
`oracle-rs` kick order and spawn column differ by handedness, so a shape and its mirror are counted
separately, and a mirror already in the catalogue is skipped (`1000 + id`). Adding a shape can change
another board's upper bound, so the names, the competition ranks and the mirror partner move on boards
whose pieces were not edited. The test pins a board by its pieces. Re-emit and read the whole artefact
diff.

Rules the page depends on, each of which a simplification would break:

* **One card per mirror pair.** A board and its mirror are one card; the representative is the board with fewer shapes of id 1000+ (the
  mirror shapes), then the higher joint at `inf`, then the name. The card says whether the partner differs.
* **Ranks are printed only above 36% joint (9/25).** The counter prunes boards whose upper bound is at or under the threshold
  (`prune.threshold` [9, 25]; the artefact records how many of the boards it kept), so a rank is complete only above it; below it the
  card is in a folded, unranked table. Ranks are competition ranks (1 + the number of strictly larger joints at that budget), so ties
  share one, and the order changes with the soft-drop budget the filter bar selects.
* **`classes` lists every leftover class of the listed shapes, not only the live ones.** A class is live only if some budget gives a
  positive increment; only live classes have a tiling holding the board. A reader or audit that indexes tilings by class must filter
  to live classes first (that was the first bug of this page).
* **Mirror state is a flag.** `mirror.assumed: true` marks the fallback artefact, where the mirror half was assumed equal rather than
  counted; the page says so in its own sentence (`mirror_assumed`), and the sentence changes when the counted artefact lands.
* **A pair whose partner exceeds the threshold while its representative does not is left out of the ranking**, and its count is not
  yet measured; the page does not print one.
* **Held boards (since 2026-11-23, yachi: 「T 留 hold 嘅都要計」) are a second KIND in the same ranking.** A held board is six pieces
  IJLOSZ placed and the T in hold (`held == "T"`, names `h<i>`, listed AFTER every placed board `t<i>`; schema `tst-openers-tp/2`).
  It is counted by the same method (the counter run without `TPL`, `FIXED=1 LASTONLY=1` for the per-shape built counts, then `MULTI`
  at the four budgets), pruned by the same bound, and ranked in ONE competition rank per budget with the placed boards; the page's kind
  bar (全部 / T 先擺 / T 留 hold) only hides cards, it never re-ranks. `prune.kinds` holds `placed` and `held` as `[total, kept]` and the
  sums are `boards_total` / `kept`. A held board is kept if its OWN or its MIRROR's upper bound exceeds the threshold, so a mirror pair
  stays together (the placed rule is unchanged: its own bound). The placed boards are kept verbatim by `--merge --reuse-placed`, so
  nothing the earlier page printed moved. The counter crate is not edited (its md5 is pinned). Cross-check without cargo: every held
  original-shape board's `built1` is a count in `analysis/tst-openers.json`'s `fixed.cums` for that shape (same engine, same boards);
  `--compare-held` checks the whole list order against it. The hold-swap family figure (schema /3, below) is the one thing that reads across boards.
  A link `#c<name>` to a card the filters hide resets both filters first. No count is typed here: read them off the artefact.
* **Hold-swap families (since 2026-11-23; docs/tst-openers.html only).** A FAMILY is a layout: seven placements, one per kind,
  on 28 disjoint cells; its VARIANTS are the kept boards equal to the layout less one piece (that piece is the one held or
  the T). For each first-bag order and soft-drop budget the policy picks the variant maximising J_v(r) = sum_k dD_k * p5_k
  (key J*8192 + built; ties to the earlier board), where D_k is the count of second-bag completions solved from the
  identity cum_b[k] = sum_s n_s * D_k(b-s) (cum_inf[k] = n_feas * D_k(inf)), triangular, every division asserted exact.
  Figures: joint_F = pc3_n/5040^3, built_F = built_n/5040^2, PC given built = pc3_n/(built_n*5040). **Exact since schema
  /5**: the variants the pruning dropped are counted too (yachi 2026-11-23, 「門檻以下嘅變化都計埋」), so `families.complete`
  is `true` and the page prints no 最少. A layout is listed when at least one variant is kept; every candidate board of the
  counter's enumeration that is the layout less one piece is a variant. The dropped ones live in
  `analysis/tst-openers-tp-x.json` (`tst-openers-tp-x/1`, md5 in the main artefact's `md5.x`): `pipeline/sim/tst-d-rs`
  (binary `tst-d`, on `oracle-rs`) counts each board's bag-2 completions D per leftover class and budget from the same
  MULTI line the old counter reads, tst-b1vec gives its first-bag vector, and the emitter forms cum by the identity above
  (`--x-merge`); `--x-verify` holds that route equal to the committed cum and ntil on every kept board, the hard gate on
  tst-d. On the page an extra variant prints its own joint, rank – and no link. Neither binary is re-run in CI (hours of
  CPU); the test re-derives every family from the vectors and cum of both files. Bag 4 is removed from THIS page only (the worked PCs are bag 3;
  schema tst-openers-pc-examples/2 in tp mode); `docs/tst-openers-held.html` and its artefacts are untouched, and no rank moved.
* **Mirror included (schema /4, yachi 2026-11-23).** Each family carries `both`: the same policy over its variants and their
  mirror boards (which are exactly the mirror family's variants, asserted), so for each first-bag order the better hand is
  taken; that is how online rates (はちみつ砲 65% built, 90% PC) are counted. `families.pairs` is the policy over one board and
  its mirror, printed under each card. Both are sandwich-checked (best single hand <= figure <= min(1, sum)) in the emitter,
  re-derived in the test and audited on the page. Ranking is still by the single board's joint; the card head prints built and
  PC rate at the joint's size.
* **Page size is about 4 MB** (every card's tilings and the per-class rows ride in one island); the plan's cap was about 6 MB.

* **TST -> TSD -> PC (since 2026-11-23, yachi: with ガムシロ you pick T-spin or PC, so count the PC that holds a T-spin Double).**
  `pipeline/sim/tst-tsd-rs` (binary `tst-tsd`, on `oracle-rs` and `pc-solver-rs`) re-runs the bag-3 Perfect Clear solver per live
  (rows, leftover) line with one more state bit: the plan must contain a T placement that clears exactly two rows and that the
  engine's own movegen credits as a FULL spin (code 2). `pt3` counts the 5040 orders whose first plan holds one (`pt3 <= p5`; `pt3u`
  = orders the T-spin search could not decide, zero when exact); every plan is replayed and `bad_plans` must be 0. **Only bag-3 PCs
  are counted; bag 4 is not**, and the page says so. `emit-tst-openers-tp.py --tsd-input` lists the lines, `--tsd <out>` merges to
  `analysis/tst-openers-tp-tsd.json` (`tst-openers-tp-tsd/1`, constructed, md5s of both crates' sources and the input artefacts),
  `--tsd-check` is CI's cheap check; the recount (about half an hour on four cores) is never run in CI and `bin/emit-corpus`
  names the artefact and skips it. `tst-openers-tp.json` is byte-identical to before. The sets search runs under both objectives
  (`analysis/tst-openers-tp-sets.json`, schema /4: the top level is the any-PC objective, `tsd` holds the same search with J counted
  over pt3, and inside it the field named pc3 is that count); the 學邊幾個 section recommends by TST -> TSD -> PC and keeps the
  any-PC sets in a folded block. The page audit recomputes both from the vectors and `--selftest` plants a pt3 above p5 and a
  swapped objective. Counts are the artefacts', never typed here.

What re-derives what: the page audit recomputes every figure, every rank and every class row from the artefact and the shapes, checks
each class against the shape's tilings, replays every worked PC from the card's residue and requires the island to equal `build_data`
(`--selftest`: 33 mutants, all killed). **What nothing re-runs in CI is the full recount** (hours of CPU), for the same reason as the
first page; `bin/emit-corpus` skips it. The detail rows' figures drawn on open have no dashed T marker (the row shape differs per class
and the island row format is audited), so the T is read from the caption. The hand-typed OPEN opener labels on the cards are not
re-checked by anything.

**練習場 (`docs/tst-openers-drill.html`, since 2026-12-04, from Neon's list, yachi: 「3,4,5,6， 同neon一齊做」).**
`pipeline/tst_drill_page.py` + `.js` + `tst_drill_prose.json`, rendered in the TST block of `bin/build-docs` and linked from
`docs/tst-openers-learn.html`. One drill per representative card of the 學邊幾個 ladders: bag 1 stands placed as the card's build
draws it, the piece it left out is in the hold, and the page deals a random bag-2 order that the no-180 orders artefact
(`analysis/tst-openers-tp-orders-no180.json`, `no180`) says builds some ending; the player plays it on the cutcopy practice engine
(`cutcopy_practice_engine.js`, inlined unchanged) with no 180 rotation, and a full T-spin Triple on a board equal to one of the card's
live endings (bag 1 plus that class's build, `analysis/tst-openers-tp-builds-no180.json`) is a solve. Constructed practice, in no
count, no claim id or ✓. The audit re-derives every ending, the held piece and the order permutation from the artefacts and refuses a
180 asked of the engine by the page's own script (the engine's own placement search uses one, so its text is stripped first);
`--selftest` plants nine corruptions. Solving every card's every ending by key presses is a manual Playwright run, not a gate.

**ネッシー砲頁 (`docs/tst-openers-nessie.html`, since 2026-12-10, yachi: 「Create a page for nice cannon? Like other 定式路線」).**
`pipeline/tst_nessie_page.py` + `tst_nessie_prose.json`, rendered in the TST block of `bin/build-docs` as a 定式路線 card. One
board, the no-180 pair t556 (S held) / t571 (Z held), named in `pipeline/openers/bag1-local-names.json`; the page reads it by
its regenerated name `t556`, so a re-emit that renames boards breaks the build loudly (`build_data` refuses a board that is not the
S-held one whose mirror is t571). It draws bag 1, the no-180 decision list (`analysis/tst-openers-tp-orders-no180.json`
`plans`), every live ending with its tiling and numbered build (`-builds-no180`) and its worked bag-3 PCs (`-pc-examples-no180`).
The audit walks all 5040 bag-2 orders through the plan and requires each step's count, the unbuildable count and the total,
replays every PC, and refuses badges and markup sinks; `--selftest` plants nine corruptions (a CI step). Constructed, in no
count; no corpus figures in v1.

## 影片實戰例子 — boards read off one match video, drawn beside the source drawings

`pipeline/openers/video-examples.json` (schema `video-examples/2`) holds boards read off YouTube videos, listed in
`sources`; each source owns the board sides it shows (`players`), so a board's `side` names its video. In order of arrival:
kazu's PPT2 match `Pjn05duM_gQ` (sides L and R; 720p via snapyt, one fixed geometry, yachi 2026-11-05) and the
T-spin tutorial `cFcBAIvuQjU` 「空中で組めるTスピンテンプレ＆組み方紹介」 (side Y; 1080p via snapyt, yachi 2026-11-06:
「Add more 中盤 from …」). The tutorial cuts clips together at different board sizes, so its reader fitted the cell
pitch and origin per clip (the grid lines' period and the cyan border), and a clip shown twice is filed once. Three
compilations followed on 2026-11-07 (yachi: 「Add more 中盤 from …」, then 「加埋」 twice): めぞん's `HkB5n5sg1jM` (side M),
kazu ris's `TI165iHjt6k` (sides K and H, the left and right boards, because the players change from clip to clip) and
elepo's `Xr66MSi_PJQ` (side E), the last two downloaded with yt-dlp through a Tailscale exit node after snapyt's links
returned 403. elepo's game shows no line-clear flash, so its boards are the last frame with the full rows standing,
read at three per-clip geometries measured off the board's white border, with the ghost piece read empty. The same
day elepo's DT Cannon tutorial `CzW5f4q1fVQ` (side D; yachi: 「加中盤」, same download route) added two fixed geometries,
its PPT2 game clips and a training tool whose grey preset terrain is read as garbage, so an example whose key cells
sit in that terrain is rejected as `garbage_in_shape`. Every read: palette sampling, the last frame before each line-clear flash, an unmatched cell read `?`; sha256s in
`sources`. The file holds the Perfect Clear times per side and the examples filed per page: every T-spin whose board
a technique page's whole drawn shape stands on (`technique_examples`, with the page's own key cells and a verdict)
and the first T-spin after each PC (`dpc_examples`, compared with とんぼ's catalogue the way `dpc-facts.ts`
compares). `pipeline/video_examples.py` draws them as a 「影片實戰例子」 section on `docs/dpc.html` and on each
technique page that has one, naming each video that has an example there (`video_examples_prose.json` `sources`),
every card linked to its own video three seconds early; the page audits require the section's sentences, each
named video's sentence and each example exactly once. **They are not corpus data and are in no count, window or
agreement set** — nobody in the corpus played these games, and the section says so. 基本的なドネイト's rule fires on
most boards of a tutorial and is not filed here (its video boards are its own `cross_source`).

What the video cannot give is piece ownership, so 「built」 is an APPROXIMATION and the section says that too: a key
cell is whole only if disjoint placements of its own letter's tetromino inside its same-colour region cover
the key cells (since 2026-11-07; the multiple-of-four test before it failed whole pieces touching a remnant —
yachi on the めぞん 社畜 boards, an independent Fable reading agreeing), a 社畜トレイン is read as a 階段 only
when the 階段 window fires AND its stood Z is one whole piece there, a 階段's stood-Z cells need only be
whole pieces of any letter (yachi 2026-11-07 on M227.43, an S and an L: 「all full pieces, should be counted」;
the corpus `z_not_one_piece` is unchanged), and a PC within 7 s either side
stands for 14 locks. `pipeline/openers/check_video_examples.py` re-derives every verdict and DPC field with each `?`
read empty AND filled (an example is filed only when both agree), and `--selftest` plants its mutants;
`video-examples.test.ts` ties each `whole_board` to `technique-wholeshape.ts` and each `key_cells` to the page's own
qualify module (`technique-qualify.ts`, or 欄干's and 社畜トレイン's `shapeOffsets`). Hand corrections to a read
are `hand_reads` on the board and checked. Counts are read off the gate's output, never typed here.
