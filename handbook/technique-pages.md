# Mid-game technique pages

Moved out of CLAUDE.md on 2026-12-22 under the same heading.

## 中盤手法頁（STSD、STMB Cave、インペリアルクロス、ダブルダガー、BT砲、千鳥格子、社畜トレイン、欄干、階段のドネイト、途中DT砲、基本的なドネイト、King Crimson、Cave TSS 接 TST、ハンバーガー、意外 T-spin、C-Spin）— every mid-game technique page, quarantined like the route pages

shiwehi.com's 「中盤テンプレ・ドネイト」 pages draw a technique on a PARTIAL stack, at whatever lock it
happens, which the route machinery cannot express: `route-facts.ts` compares whole boards (at most 8
rows, bottom-aligned) at fixed lock counts from an empty board, behind a bag-1 gate. So the technique
pages are a SIBLING framework that imports the route code and edits none of it — no route artefact's
hash line and no route page moved when it landed. STSD (`template/stsd.php`) is the first page,
STMB Cave (`template/stmbcave.php`) the second, インペリアルクロス (`template/imperialcross.php`) the third and
ダブルダガー (`template/doubledagger.php`) the fourth, BT砲 (`template/btcannon.php`) the fifth, 千鳥格子 (`template/cutcopy.php`) the sixth, 社畜トレイン (`template/shachikutrain.php`) the seventh, 欄干 (`template/parapet.php`) the eighth, 階段のドネイト (`template/kaidansetup.php`) the ninth, 途中DT砲 (`template/dtcannon.php`) the tenth, 基本的なドネイト (`template/basicdonating.php`) the eleventh, King Crimson (harddrop's `King_Crimson`, the first not from shiwehi.com) the twelfth Cave TSS 接 TST (harddrop's T-Spin_Triple_Setups and a YouTube short) the thirteenth and ハンバーガー (harddrop's `Hamburger`) the fourteenth (each later one has a ### below); a later technique whose shape the window
predicate can express is a data addition (a transcription
module + JSON, a facts profile, a demos profile, a page profile + prose, one registry line per side,
two tests, three CI steps, one `TECHNIQUE_SITES` entry).

| piece | where |
|---|---|
| transcription | `pipeline/openers/stsd-technique.json` (schema `technique-shapes/1`, named `*-technique.json` so no `*-routes.json` glob sees it), held as a literal in `extract_stsd_shapes.py` and gated by the shared `technique_transcription.py`; raw-HTML snapshot, fetched like 山岳積み2号's, re-checked with `--html-dir` |
| matcher + artefact | `pipeline/sim/technique-facts.ts` (rules), `technique-profile.ts` (types), `technique-profile-stsd.ts` (data), `techniques.ts` (registry, unhashed) → `analysis/stsd-facts.json` |
| facts test | `pipeline/openers/stsd.test.ts` (+ `technique-facts-checks.ts`) |
| demos | `pipeline/sim/technique-demos.ts` (planner), `technique-demo-profile.ts` / `technique-demos-stsd.ts` → `analysis/stsd-demos.json`; test `stsd-demos.test.ts` |
| pages | `pipeline/technique_page.py` (renderer + audit) bound by `stsd_page.py` + `stsd_prose.json` → `docs/stsd.html`, `docs/stsd-demos.html`, rendered by `bin/build-docs` from `TECHNIQUE_SITES` under a 中盤手法 index group after 定式路線 |

**Every hit links to the moment, not the round start** (since 2026-10-20): the case row's link is
`<date>-replay.html#m<pos>r<round>@p<n>`, where `<n>` indexes the replay page's MERGED lock order (both players' locks by frame,
`replay_section.round_payload`'s `order`, which `replay_player.js` steps through), set to the position just before the hit's T —
`n` locks placed, so the page shows the board the T went into and one step plays it. `technique_page.replay_href` computes it from
the session's `replay-facts.json` and `facts.json`; the overview audit re-reads every link from the other side
(`audit_replay_links`): the position's next step, decoded from an empty board with `replay_section.decode_boards`, must be the hit
player's lock at the hit's lock index, a T with a full spin clearing the variant's lines. The page selftest plants a link one
position late, one early, at the player's previous lock and at the round's start, and each is caught. Only the hrefs and the
`cases_note` sentence moved on the nine pages.

**The predicate is anchored on the T, not on a column range.** The lock's four cells must equal the
variant's drawn T cells under one translation (mirrored: columns reflected inside the window), which
fixes orientation too; every other cell of the window the transcription carries must be filled
(any piece or garbage — garbage is FILLED) or empty as drawn; colour is never compared, and nothing
outside the window is read. The cleared rows' cells right of the window are deliberately not tested:
they are entailed by the clear (the `NaiveClauseForced` lesson), and the gate's window rule that no
piece letter sits outside the window is what makes leaving them out safe. The window is written
TWICE — `windowMatch` in TS and `window_fires` in the gate — and the facts test holds the two to one
answer over every board of every committed `*-routes.json` (the cross-source: harddrop's SDPC Spin
page fires it as drawn and mirrored; one 山岳積み2号 board fires it unlabelled and is named, not
explained).

**The denominator is the scored TSD, and the loop that scores it is a THIRD COPY.** A T lock with an
engine spin credit that cleared lines, inside the verified prefix, passing the reconstruction check —
the same loop as `emit-opener-facts.ts`'s donation / cave pass and `dualVerdict`, kept as a copy so
that emitter is not edited. `stsd.test.ts` holds its scored count to `opener-facts.json`'s
`donation.check` in every session and for every player, which is the gate on the duplication.
Opener / mid-game is the 0-based `lock <= WINDOW_PIECES` convention (see the lock-numbering note in
「C-Spin 同 DT 砲」), and the artefact says which one it uses.

**No headline without its controls**, and the page audit enforces it: the same window under TSS, TST
and the mini spins, three ablations (no must-empty clause, no roof, the T merely overlapping the
window) and the orientation baseline, each 「N / M」 beside the headline. One ablation EQUALS the
headline on this corpus — the roof never decides a match — and is recorded as a finding, not
dropped. The follow-up (the second TSD the page promises) carries the slot through every clear and
garbage insertion to the next T, each step verified against the engine's own next board, and every
miss has a named reason. Every figure is read off the artefact and the tests; none is typed here.

**The cross-route counts only what it measured, inside the drawn continuation.** It takes the SDPC
Spin rounds that reached the STMB Cave node and asks whether an STSD hit follows in the bag harddrop
draws it in (`continuationLastLock`, re-derived by the test from `sdpcspin-routes.json`). A hit later
in the round is recorded as `later_hit_lock` and never counted — an unbounded 「any later hit」 once
counted one 74 locks after the cave as corroboration of the drawing. A round whose node the route
reached past its verified prefix (`verified: false` in the route artefact), or whose continuation runs
past the prefix with no hit inside it, is named in `cross_route_unscored` and kept out of M: a scan
for T-spins between the node and a prefix that ends before it is empty by construction, so its 「no
T-spin」 was never a measurement. The artefact's reasons are outcome codes with counts; the page words
each one in Cantonese from the prose, never by printing the English list line.

**Readings and discrepancies are the transcription's and are printed on the page:** `B` an EMPTY
garbage-hole cell, muted upper case the rows a spin clears, the three terrains the page never draws
DERIVED by subtracting its pieces (checked), the after board drawn with the right side stacked up
(`basic.after:after`), and the misfire's J drawn three cells (`misfire.spin:colour`).

**Demos are BUILT from an empty board, never seeded**, because every decoder in this repo (the TS
one, `replay_section.decode_boards`, the inlined player) starts empty and a timeline can insert only
one-hole garbage rows. The planner enumerates exact covers of the terrain's grey cells by non-T
pieces, then searches placement orders the engine can play, then fires the stood T at the one T
placement where `windowMatch` matches, fills the follow-up's rows with pieces OUTSIDE the window
columns where the drawing assumes them, and fires the follow-up. Two T-spins in a row need two T's
close together, so the dealing is one scheme: bag 1's T dealt last and held, bag 2's first piece
placed in its stead, bag 2's T swapped for the held one, the follow-up T swapped out when the next
piece arrives — whole 7-bags throughout. The engine is the arbiter (`runDemo` + `assertRoundTrip`),
the page re-decodes every embedded demo with its own decoder, and a terrain the planner cannot build
is published unbuilt with the planner's MEASURED reason (an ODD cell count, which is a proof rather
than a planner limit — each lock adds 4 cells and each line clear removes 10, so a board built from
empty always holds an even count; an even count that is not a multiple of four is worded as THIS
planner's limit, since it never clears a line; the garbage boards because a constructed demo has no
opponent). `noSpinCheck` is a
measured EQUIVALENT mutant — both T slots are reachable only by a spin — and `no180` changes a path
and no check. Named lists and their sizes live in the two tests, never here.

**What would move every technique artefact's hash line:** a new `anchor` value (a technique the
window predicate cannot express) is an edit to `technique-facts.ts`, which every technique artefact's `emitter_md5`
hashes — loud, and the cost to name when it happens. The live case is アンカーセット (Anchor Set, `template/anchorset.php`):
a J or L placement with no T-spin, whose drawings agree on no rectangle holding both the anchor and the overhang, so
matching it needs an anchor on a non-spin lock AND a window that is not a rectangle (ROADMAP.md, with the measured
reasons). 階段のドネイト was the example this sentence used to give (「a staircase over several locks」), and it was wrong:
measured, its shape sits in the rows the TSD clears and the two rows under them, all on one board at the TSD's lock, so no
sequence of locks is needed (the window counts no steps and cannot tell a staircase from a flat stack). `technique-profile-stsd.ts` also lists `route-facts.ts` among its hashed files,
because the emitter imports from it; the demos hash `route-demos.ts` for the same reason. The reverse
direction is clean: no route artefact hashes a technique file.

**欄干 is the change that moved them, and it moved nothing else.** Its payoff (in place of a follow-up) and its
per-variant opportunity are edits to `technique-facts.ts`, and the payoff variant's demo ending on the stood T is an
edit to `technique-demos.ts`; so every one of the seven earlier technique artefacts re-emitted with a new
`emitter_md5` (facts), `planner_md5` and `classifier_md5` (demos), which `git diff` was checked to show before any 欄干
file was written. The same pass moved one more hash line in six of them, for a different reason:
`transcription_md5` in BT砲's, 千鳥格子's and 社畜トレイン's facts and demos, because the wikitext-discovery change
rewrote the `snapshot_note` of those three transcriptions (their harddrop records are refetched weekly now). STSD's,
STMB Cave's, インペリアルクロス's and ダブルダガー's moved in the three md5 lines above and nothing else; no earlier
artefact moved outside its hash lines. The Python halves (`technique_transcription.py`'s rule (d') and the per-variant
external drawings, `technique_page.py`'s `more_variants`) are unhashed and default-preserving: every earlier gate's
plain, `--selftest` and `--html-dir` output and every earlier `*_page --selftest` output was byte-compared against the
pre-edit run, and `bin/build-docs --check` passed with no earlier page moved (only `docs/index.html` gains the card).

**階段のドネイト changed no shared RULE file, and then one docstring moved every hash line, on purpose.** Its files were added
and every earlier technique artefact re-emitted byte-identical (the zero-shared-change control), with one exception that is data,
not code: 社畜トレイン's `other_windows` (complete both ways over every committed technique window) now records the
drawn T's of its harddrop page at which the Kaidan window fires, so its transcription and its two artefacts' `transcription_md5`
moved, and its gate's plain, `--selftest` and `--html-dir` output did not. Every earlier gate's output and every earlier page
was byte-compared against 6844978 and is identical. Only then was `technique-profile.ts`'s docstring corrected (it repeated the
false 「staircase over several locks」 example); that file is hashed, so all nine facts artefacts' `emitter_md5` and all nine
demos' `classifier_md5` moved, and `git diff` shows those lines and nothing else. One shared TEST module was added too:
`pipeline/openers/technique-donation-checks.ts` (`H`, `W`, `scored`, `donationVerdict`) is `parapet.test.ts`'s donation helper
moved verbatim so `kaidan.test.ts` can import it, and `parapet.test.ts` imports it now; no artefact hashes it.

### 合掌TSDパフェ（Gassho TSD）

The seventh card under 定式路線, after SDPC Spin: `pipeline/openers/gasshotsd-routes.json` (gated by
`extract_gasshotsd_routes.py` through the shared gate), `analysis/gasshotsd-facts.json`
(`gasshotsd.test.ts`), `analysis/gasshotsd-demos.json` (`gasshotsd-demos.test.ts`), and
`docs/gasshotsd.html` plus `gasshotsd-demos.html`. There is no node page: no corpus round reaches
bag 1, and the shared renderer refuses a page with no case. Counts are read off the artefacts and
tests, never typed here.

It is a bag-1 opening, not a TST opener and not a mid-game technique. The catalogue node is
`bag1.left`, the hole-empty 基本形 (Ivan's `Gassho TSD PC`); the TSD-overlay board is that shape
with the hole drawn `U` and is an illustration, and the I-early board is the same occupancy coloured
differently. The page's 「4ライン」 and 「6ライン」 count the TSD's two lines; the drawn bodies are
2 rows and 4 rows. Under the ZJO heading the page says 「SLOを先置き」; that is named as the page's
typo (`2.zjo.pc:slo_typo`), and the setup board stays O, J and Z. The 63-stack board is 9 rows and
the REN-after board is 10, both `unmatchable`. Second-shade letters `h n k m r y u` are a later
I O J L S Z T, read that way when a PC pattern is compared. The only built demo is the bag-1 基本形;
every other drawing is named unbuilt with the reason.

### STMB Cave

The same deliverable for `template/stmbcave.php` (「2021-03-23更新」): `pipeline/openers/stmbcave-technique.json`
(held as a literal in `extract_stmbcave_shapes.py`, gated by the shared `technique_transcription.py`),
`technique-profile-stmbcave.ts` → `analysis/stmbcave-facts.json` (`stmbcave.test.ts`),
`technique-demos-stmbcave.ts` → `analysis/stmbcave-demos.json` (`stmbcave-demos.test.ts`), and
`docs/stmbcave.html` + `docs/stmbcave-demos.html` from `stmbcave_page.py` + `stmbcave_prose.json`, the
second card under 中盤手法. Every figure is read off the artefacts and tests, never typed here.

**The spin is a TSD and the anchor is the T's cells, as STSD's — the T laid flat, nub down — so the
window predicate expresses it and the matcher (`technique-facts.ts`) is untouched.** What did not fit
was the GATE's window rule: STSD's window is the bounding box of the T, every filled cell above it and
the follow-up slot, and this page's one complete TSD is drawn on a stacked board whose J, Z, L and O
above the T are no part of the shape (each other drawing has different cells there). So a variant may
now declare `window_basis: agreement` (opt-in; STSD's gate output is byte-identical with or without the
change, compared by running both): the window is the box on which every drawing of the shape agrees —
the page's own three, and harddrop's positive STMB_Cave diagrams from `wiki-tspin-techniques.json` (the
spec's `external_drawings`) — checked from BOTH sides: every drawing fires it exactly once, at its
declared slot and hand, and widening it by a row or a column on any side meets a disagreement or leaves
a drawing. Every piece letter left outside is named in `untested_drawn`, both ways. The same pass made
the follow-up rule compare the after board BOTTOM-aligned (this page draws it a row shorter than the
spin board; STSD draws them the same height, so its shift is zero).

**What the window can discriminate is one row.** Its top two rows are the rows the TSD clears, so at
the opportunity every filled cell in them is entailed by the clear (`NaiveClauseForced`), the nub row
being the cave's roof (`RoofForced` / `RoofCannotDiscriminate`) — no roof test is added, and the test
MEASURES that the cave row alone, with the T anchored, gives exactly the headline. The page's own roof
(the stood Z over the T's back arm) is outside the box: on the stacked board the cell beside it is the L
that roofs the NEXT TSD, which no other drawing has, and a rectangle cannot keep one without the other.
Because a flat T is symmetric, the must-empty cells are what tell the two hands apart: the `noMustEmpty`
mutant makes a lock match both, and the matcher refuses it (the test asserts the throw).

**Cross-checks, each stated in the test as agreement or named differences.** (1) The opener metric
(`opener-facts.json` `stmb_cave`, harddrop's ≥3-wide gap overlapping the T): `stmbcave.test.ts`
re-implements `caveAt` (importing `emit-opener-facts.ts` runs a session) and reproduces every session's
per-player `width_ge_3`, `min_depth_ge_2`, `in_opener` and `mid_game` exactly; every hit is one of its
caves, and every cave that is not a hit is named in `CAVE_METRIC_ONLY` with a re-derived geometric
reason (`centred`: the gap is the T's own columns; `arm_only`: the gap reaches under one arm, the nub on
a filled cell; `wall`: the cells behind the nub leave the board; `wall_wide`: a cave five wide whose
nub-side cells leave the board, one so far, pinglamb's 11-17 m1r4 lock 26). (2) SDPC Spin: every round whose route
reached `3.first.cave` with the node verified is a hit at its next T lock (`SDPC_CAVE_HITS`), the rest
named. (3) The gate's `cross:` rule over every routes board: harddrop's SDPC Spin cave fires; the same
author's stick spin cave is over a FOUR-wide gap and is named, not fitted (the agreement box's far wall
is filled on every drawing in the agreement set).

**`window_off_board` is a count with a property check, not a list.** The window holds the row under the
nub, so every TSD on the floor, and every one hard against a wall, leaves the board — far too many to list
(the size is the artefact's and the test's, never this file's). **A window cell past the side or the floor is
"leaves the board", never "filled"**, for every technique: the drawings draw stack in those cells, and the wall
is not read as standing in for it, so a shape built flush against the wall is not a hit. That is a definition,
not a measurement, and `stmbcave.test.ts` names the caves it costs (`CAVE_METRIC_ONLY`, reasons `wall` and `wall_wide`). The test pins the count per player and checks every entry is a flat nub-down T whose window leaves the
board in at least one hand and is not a hit — not an exact re-derivation, because the matcher returns
"off board" only when no in-board cell failed first (iteration order; the `garbageEmpty` mutant moves
entries out of that list and no hit, which is its asserted symptom).

**No demo is built, and every board says why.** The planner stops each chain at its first failing
check — the basic form's terrain is even but not a multiple of four (a planner limit), the complete
TSD's J is two lower-case cells (its third is muted in the cleared row), the similar form's S is a Z's
shape — and `stmbcave-demos.test.ts` re-derives each, with the facts behind them (two of the three
terrains have an ODD cell count, a proof; the basic form's T completes one row, so it is a local sketch,
not a full TSD). Two shared-file edits came with that, both in unhashed Python and default-preserving:
`technique_page.py`'s selftest skips its demo-island plants when there is no demo (and plants a dropped
unbuilt block instead), and the board it drops is the profile's `selftest_board` (default STSD's).
Named lists and their sizes live in the two tests, never here.

### インペリアルクロス（Imperial Cross）

The same deliverable for `template/imperialcross.php` (「2020-06-20更新」): `pipeline/openers/imperialcross-technique.json`
(held as a literal in `extract_imperialcross_shapes.py`, gated by the shared `technique_transcription.py`),
`technique-profile-imperialcross.ts` → `analysis/imperialcross-facts.json` (`imperialcross.test.ts`),
`technique-demos-imperialcross.ts` → `analysis/imperialcross-demos.json` (`imperialcross-demos.test.ts`), and
`docs/imperialcross.html` + `docs/imperialcross-demos.html` from `imperialcross_page.py` +
`imperialcross_prose.json`, the third card under 中盤手法. Every figure is read off the artefacts and tests,
never typed here.

**The spin is a TSD and the anchor is the T's cells — the T STOOD UP, nub right (mirrored: nub left) — so
the window predicate expresses it and the matcher (`technique-facts.ts`) is untouched.** The T goes into a
cross-shaped hole and clears the cross's top and bottom rows, which are NOT adjacent; the engine credits a
full TSD either way, and nothing in the matcher assumes the cleared rows touch (the follow-up's row map
counts the cleared rows below each slot cell). The row between them keeps the cross's far arm EMPTY, and that
cell is what tells this T from STSD's (whose nub fills it): `imperialcross.test.ts` re-derives, from both
transcriptions, that anchored on the same stood T the two windows disagree on a cell, and measures the two hit
sets disjoint.

**The window is the agreement box (`window_basis: agreement`, STMB Cave's opt-in), and the reason is the
page's own build.** The bounding box of T, roof and follow-up reaches a column whose top cell is empty on the
spin board, FILLED on the page's TSD-shape build (its stood Z) and drawn `B` on the basic form. So the window
is the box every drawing agrees on — the page's basic form and three builds, and ガムシロ積み's two Imperial
Cross boards (`gamushiro-routes.json`, the spec's `external_drawings`, their slots declared in the extract
module and checked by the agreement rule). `B` here is dark grey the page leaves open: read as EMPTY
(`empty_letters`), and `extra_checks` measures that the window reads no `B` cell where it fires. The cross
check (`cross:`) fires on harddrop's SDPC Spin `3.third.imperial` (independent) and on stick spin's
`2.sd.imperial.spin` (same author, `also`), both nub left.

**One gate change, in unhashed Python, default-preserving: the opt-in `followup.drawn_lines`.** The page draws
its after board BEFORE the stack beside the second slot is built, so the follow-up T fills one row of the
drawing while the TSD the page promises clears two. Rule (d) now takes the drawn count from `drawn_lines`
when present (fewer than `lines`, with a `drawn_note`), else `lines` as before; STSD's and STMB Cave's gate,
selftest and `--html-dir` output were compared byte for byte with and without the change. The matcher still
scores the follow-up as a full TSD.

**What discriminates is measured, and either half is enough on this corpus.** The cross's top and bottom rows
are entailed by the clear; with only the cross's filled cells and the T anchored the window admits more TSDs
than the headline (the count is pinned in the test), while the `no_roof` ablation (the cross with its empty
arm) and the `no_must_empty` one (every filled cell, the overhang's included) each give the headline exactly —
so `noMustEmpty` and `noRoof` are measured EQUIVALENT mutants, named and asserted byte-identical.

**Cross-checks against the route artefacts:** no corpus round reached any route page's Imperial Cross node
(named, empty — the scan reads every string of every case, not one field, and `snapshots` is required, never
defaulted); every SDPC Spin round that reached its parent `3.third` is measured over bag 4 (the bag harddrop
draws the Imperial Cross in, re-derived from `sdpcspin-routes.json`) and named with what happened
(`SDPC_THIRD_ROUNDS`; how many is the test's).

**No demo is built, and every board says why** (`imperialcross-demos.test.ts` re-derives each): the basic
form and the bare cross have an ODD cell count (a proof); the TSD-shape terrain has no tiling by tetrominoes
at all (an exact-cover search over all seven kinds, with a control that finds tilings where there are some),
so only line clears could reach it; the cross-shape build's terrain is even but not a multiple of four (a
planner limit). The page's sentence for its TST board holds 来, which the page audit's simplified-glyph check
cannot tell from the simplified character, so that board's caption is not rendered (`caption_note` says so;
the quote is still checked against the snapshot). Named lists and their sizes live in the two tests.

### ダブルダガー（Double Dagger）

The same deliverable for `template/doubledagger.php` (「2020-06-20更新」): `pipeline/openers/doubledagger-technique.json`
(held as a literal in `extract_doubledagger_shapes.py`, gated by the shared `technique_transcription.py`),
`technique-profile-doubledagger.ts` → `analysis/doubledagger-facts.json` (`doubledagger.test.ts`),
`technique-demos-doubledagger.ts` → `analysis/doubledagger-demos.json` (`doubledagger-demos.test.ts`), and
`docs/doubledagger.html` + `docs/doubledagger-demos.html` from `doubledagger_page.py` + `doubledagger_prose.json`,
the fourth card under 中盤手法. Every figure is read off the artefacts and tests, never typed here.

**The spin is a TSD and the anchor is STMB Cave's flat, nub-down T, so the window predicate expresses it and NO
shared file changed** — not the matcher, not the gate, not the renderer: the transcription, the two profiles,
the page profile and prose, one registry line per side, one `TECHNIQUE_SITES` entry. Two TSD slots are stacked
one directly on the other, the upper roofed over one end; the TSD's clear drops the overhang onto the lower
slot, which is the second TSD. The window is STSD's default bounding box (T, roof, follow-up slot): no other
drawing disagrees with the spin board inside it, so the opt-in agreement box was not needed. It does NOT reach
the lower slot's far wall, which the follow-up table answers instead.

**What the shared rules could not say lives in `extra_checks`, under its own tags** (`mirror:`, `line:`,
`pink:`, `B:`, `imperial:`, each with a selftest mutant): the page draws most of its Double Daggers MIRRORED,
and the shared rule (e) takes only as-drawn boards, so `fires_mirrored` is checked there (once, mirrored, at a
two-row placement; spin boards read with their spin piece taken out — the tetris feature spins an I). Its second
feature, a line between the two slots, is a Double Dagger the window does not express: `not_expressed` records
it, and the gate measures both halves (no fire as drawn; with the line row taken out, one fire at the drawn T).
`p` (the page's pink cell, 「屋根の反対側」) is read as empty and measured to be the build's J cell, outside the
window, so the corpus never tests that build condition. `max_rows` is 10 (the tetris feature).

**Cross-sources, both measured.** harddrop's SDPC Spin page (another author) draws this shape in its second
C-Spin build's bag-5 boards — the T in the slot the build makes, directly over the C-Spin's residue slot — and
the gate's `cross:` rule finds them; no routes board is LABELLED ダブルダガー. shiwehi.com's own インペリアルクロス
page draws a Double Dagger as its `dagger` miss and this page draws an インペリアルクロス (`cross.imperial`): the
`imperial:` rule measures each window firing only on the other page's drawing (same author: corroboration).
Every SDPC Spin round that reached that build is measured over bag 5 in the test and named (`SDPC_SECOND_ROUNDS`; how many is the test's).

**What discriminates is measured per window part** (`doubledagger.test.ts`, `PART_ONLY`): with the T anchored,
the lower slot alone gives exactly the headline, while the cleared rows (entailed) and the overhang row (which a
TSD slot nearly always has) admit almost every full TSD — so the `no_roof` ablation equals the headline. The
overhang is still not decoration: it is half of what tells the two HANDS apart, and both `noRoof` and
`noMustEmpty` make a lock match both hands, which the matcher refuses (both asserted to throw). The hit sets of
this window and STMB Cave's (the same flat T) are disjoint and the two windows clash on a cell in every pairing
of hands, both re-derived in the test.

**No demo is built, and every board says why** (`doubledagger-demos.test.ts` re-derives each): the TSD-shape
build's terrain and the bare cross have an ODD cell count (a proof); the basic form, the cross-shape build's
terrain and the three feature boards are even but not multiples of four (a planner limit); and the cross-shape
build is drawn mirrored, so the as-drawn window the planner fires would not fit it even built (measured). The
two sentences naming the build pieces draw them as mino icons the page text drops; they are quoted as the text
reads (`icons`) and not used as captions. Named lists and their sizes live in the two tests.

### BT砲（途中BT, mid-game BT Cannon）

The same deliverable for `template/btcannon.php` (「2021-07-03更新」): `pipeline/openers/btcannon-technique.json` (held as a
literal in `extract_btcannon_shapes.py`, gated by the shared `technique_transcription.py`), `technique-profile-btcannon.ts`
→ `analysis/btcannon-facts.json` (`btcannon.test.ts`), `technique-demos-btcannon.ts` → `analysis/btcannon-demos.json`
(`btcannon-demos.test.ts`), and `docs/btcannon.html` + `docs/btcannon-demos.html` from `btcannon_page.py` +
`btcannon_prose.json`, the fifth card under 中盤手法. Every figure is read off the artefacts and tests, never typed here.

**It is a technique page although BT Cannon is also an opener.** The page is the MID-GAME form (途中BT, built from 欄干 or
72積み), matched on a partial stack at any lock; the opener of the same name (開幕BT砲) is the same shape, so a hit inside
the opener window is counted in the artefact's `in_opener` column, never filtered out.

**The spin is a TSD and the anchor is the flat, nub-down T (STMB Cave's and ダブルダガー's), so the matcher is untouched; the
follow-up is a TST.** The TST slot runs up the wall beside the T's left end and on under the clear: before the TSD its four
cells are split by the two cleared rows, and the row map (which counts the cleared rows below each slot cell) joins them.
`followup.lines` 3 is read by the matcher's existing `followupKind`, so `technique-facts.ts` and every hash line stayed put.

**The window is the agreement box, and its external drawings are harddrop's own BT_Cannon page.** STSD's bounding box would be
the whole board (the TSD board draws the stack right of the slots as filled rows above the T). No committed routes board
draws a BT (the gate measures the window fires on none), and the opener catalogue's BT fields are four-row bag-1 boards the
seven-row window cannot be placed on, so the independent drawings come from harddrop's `BT_Cannon` page, pinned the way SDPC
Spin's wikitext is (oldid, MediaWiki's revision sha1, our sha256 and byte count, fetched by urllib through `api.php`) and
recorded in the transcription's `cross_source.harddrop`: every board on that page whose drawn T the window fires on (its
「Mid-game BT Cannon」 section among them), and every board with no T drawn on which it fires. `--html-dir` re-reads the
wikitext beside the page and checks both lists COMPLETE as well as letter for letter. That record is not a `*-routes.json`, and
until 2026-10-19 nothing re-read it weekly; `check_wikitext_sources` now discovers it (see ### SDPC Spin) and re-runs the
extractor's `--wikitext-dir` (`wikitext_checks`, the same function as `html_checks`) over the refetched revision. The shiwehi
page is still re-read only by a person with `--html-dir`. **Re-pinned 2026-10-24 from 41529 to 44634**, the weekly job's first red on it: the new
revision only APPENDS (its first 1850 lines are 41529's byte for byte) the OBT Cannon and Mechanical Heart sections, two of whose
boards stand outside any table — `_tabled` wraps each in a one-board table, so every earlier (table, board) holds. Its two
firing drawings are table 5 board 2's TSD board again, so the window and the corpus hits did not move; the artefacts moved in
`transcription_md5` only.

**Three opt-in edits to the shared gate, in unhashed Python, each checked default-preserving** (the gate, selftest and
`--html-dir` output of STSD, STMB Cave, インペリアルクロス and ダブルダガー were compared byte for byte before and after): a
`spin_piece: U` board is read as a T (the page draws the T it places in the renderer's `U`); an empty `cross_source.fires` is
allowed only with `routes_fire_none` and an agreement window with external drawings (rule (g) firing the window on each of
them is then the independent check); and `TechniqueSpec.html_checks` extends `--html-dir`. A fourth, in `technique_page.py`:
its selftest plants an invented hit row when the case index is empty (it assumed at least one hit); the other four pages'
selftest output is byte-identical.

**The test pins the hit list as a named list, and proves the predicate could have fired** (whether the corpus
holds a hit is that list's, never this file's). `btcannon.test.ts` pins every named list, and runs the TS `windowMatch` (the Python predicate's twin) on every recorded harddrop drawing (once, at its drawn T, in
its recorded hand, nowhere else), on its no-T boards and on the page's own drawings. What discriminates is measured per window
part: the rows above the T alone admit no full TSD of the corpus, so `noMustEmpty`, `garbageEmpty` and the follow-up mutants are
EQUIVALENT on the corpus (named, asserted byte-identical), while `noRoof` turns the `below` part into the headline. The
follow-up search therefore runs nowhere on the corpus, so the test runs it on the page's own TSD → TST as a two-lock digest
(`basic.spin`, its clear, the T into `tst.spin`'s slot), as drawn and mirrored: it fires, and each follow-up mutant breaks it
there. The window clashes with STMB Cave's and ダブルダガー's on a cell in every pairing of hands.

**harddrop's drawings are not chosen by the window.** The agreement drawings taken from harddrop are the boards whose drawn
T the window fires on, which alone would let the window pick its own evidence. So `drawn_t_not_fired` records every OTHER
board on that page with a drawn T — its lie, the rows it clears and why the window misses it (not the window's T, the window
leaves the board, or a cell disagrees), measured by the gate, with a note read off the page — and `--html-dir` fails unless
every drawn T on the page is in one list or the other. A drawing of the shape the window misses is a red build to name.

**No demo is built and no chain is planned**: the shared planner reads a build's page pieces as its lower-case letters, and
this page's 72積み builds draw them upper case (the 72積み stack lower case) while the 欄干 build's terrain carries a lower-case L
of its own. Every board carries the profile's reason with the cell count `btcannon-demos.test.ts` re-derives; one 72積み terrain
is a multiple of four and is stopped by that reading alone, which its reason says. Teaching the planner a per-profile page-letter
set would move every demo artefact's `planner_md5`, so it was not done here. Named lists and their sizes live in the two tests.

### 千鳥格子（Cut Copy）

The same deliverable for `template/cutcopy.php` (「2020-10-14更新」): `pipeline/openers/cutcopy-technique.json` (held as a literal
in `extract_cutcopy_shapes.py`, gated by the shared `technique_transcription.py`), `technique-profile-cutcopy.ts` →
`analysis/cutcopy-facts.json` (`cutcopy.test.ts`), `technique-demos-cutcopy.ts` → `analysis/cutcopy-demos.json`
(`cutcopy-demos.test.ts`), and `docs/cutcopy.html` + `docs/cutcopy-demos.html` from `cutcopy_page.py` + `cutcopy_prose.json`, the
sixth card under 中盤手法. Every figure is read off the artefacts and tests, never typed here.

**NO SHARED FILE CHANGED when it landed** — not the matcher, the planner, the gate or the renderer: the transcription and its
extract module, the two profiles, the page profile and prose, one registry line per side, one `TECHNIQUE_SITES` entry, three CI
steps. Every pre-existing artefact and page was byte-identical; `docs/index.html` gained the card. **2026-10-20's pass changed two
shared Python files and no hashed one.** Two of its edits are opt-in and default-preserving: the gate's `external` nodes (below)
and the renderer's `external_note` (only read when a node is external). A third, in the same renderer, is NOT: the case links now
open a replay position (`replay_href` / `audit_replay_links`, the paragraph on case links above), which re-rendered every technique
page's case hrefs and its cases note. Every other technique's gate output and artefact is unchanged; their pages moved by that one
edit and nothing else.

**The spin is a TSD and the anchor is the flat, nub-down T (STMB Cave's, ダブルダガー's and BT砲's); the follow-up is a second TSD
whose cells the first one's clear splits.** Two TSD slots are interleaved one column apart: the T goes into the inner one (its arms
one row, its nub the row under), and its two cleared rows join the outer slot's arms row (above them) to its nub cell (under them).
That is BT砲's split slot again, which the matcher's row map already joins, so `followup.lines` 2 and the pre-clear cells are data.
The page writes 「縦向きに入れて」 (upright) and draws the T flat: read as the T dropping in upright and turning into the slot; the
window reads the drawing.

**The window is the agreement box, against four sources.** STSD's bounding box would be the whole board (the spin board draws the
stack beside the slots as filled rows above the T). The agreement drawings are the page's three (the basic form, and its T-hole and
third-column builds, both drawn MIRRORED, so `extra_checks` fires them under `mirror:` as ダブルダガー's do), harddrop's Cut_copy
page's (the page the source cites as its reference; pinned like BT砲's BT_Cannon page — oldid, MediaWiki's revision sha1, our sha256
and bytes, urllib through `api.php` — and recorded with every OTHER drawn T on it in `drawn_t_not_fired` and its no-T boards the
window fires on in `fires_without_slot`, so the window does not choose its evidence), and the Cut Copy harddrop's BT_Cannon page
draws, read by (table, board) out of `btcannon-technique.json`, whose own note names it. harddrop draws one board with three T's
(yakine's repeating pattern), which BT砲's one-T-per-board completeness check cannot read, so this module partitions every board's
drawn cells into T's (`hd_slots`; a board with no unique partition is a red build) and records each T as its own `slot`; the
harddrop reading itself (`hd_cell`, `_sections`) is imported from BT砲's module, one reading. The fourth source is Tetrisちゃんねる's
千鳥格子 page (`cross_source.tetrisch`, added 2026-10-20): its ten images are committed under `spec/fixtures/tetrisch-cutcopy/` and
read with the jp-forecast sampler (欄干's route), and its basic terrain and its 江戸城 board are agreement drawings. The window is
four rows by six columns: the outer slot's arms row with its wall and the inner roof, the two cleared rows, the outer slot's nub row. No routes
board fires (`routes_fire_none`), and none of the other technique transcriptions' boards does (`extra_checks`, under `cross:`).
Like BT砲's, the harddrop record is refetched weekly by `check_wikitext_sources` and re-checked with `--wikitext-dir`; the shiwehi
page is not.

**The outer slot's overhang must stand before the first TSD, and that is yachi's reading, not the page's** (2026-10-22). The page
says 「(Z)は1回目のT-spinを打った後に置いても構いません」; the window refuses it. The overhang is the one cell of the row above the
box the window reads, as drawn and mirrored with the box: the variant's opt-in `window_extra` (`cells` outside the box, a `note`),
read by `technique-facts.ts`'s `prepare`, the gate's `window_cells` and the own-design search's `candidates`. Every drawing in the
agreement set fills it, so the agreement rule checks it like a box cell and no drawing moved; the cells beside it in its row
disagree between drawings, which is why it is not a row of the box. Before it, the corpus window admitted Cut Copies whose
overhang went in between the two T-spins, and most corpus hits were that (the old and new hit lists are in git, never here).
Two of that Z's cells (`decides`) are the overhang and the outer slot's wall, so the T-hole build with its Z left out fires
nowhere (`not_expressed`, measured and required, never defaulted; the piece left out must be the sentence's own mino icon,
`later:`; the selftest drops the overhang and reads it one cell over, and both are caught). `technique-facts.ts` is hashed, so
every technique artefact moved in its `emitter_md5` / `classifier_md5` lines and nothing else; check that with `git diff` when
`window_extra` is touched. The cold-clear self-play artefact was re-derived WITHOUT the bot's JSONL, by monotonicity: the window
only got stricter, so every new hit is an old hit and every old hit is in a committed game; each committed game was re-scanned on
its own and cut to what `select()` commits. Its `scan` counts other than `hits` are unchanged and are still the JSONL's.

**What discriminates is measured per window part** (`cutcopy.test.ts`, `PART_ONLY`): the cleared rows (entailed by the clear) admit every flat,
nub-down full TSD whose window is on the board, and the row above (with the overhang) and the row below each cut that down without reaching the headline alone, so both are
doing work; the `no_roof` ablation is the `below` part (it drops the overhang with the row above). `followupUnmirrored` and `followupAnyT` are
EQUIVALENT on the corpus since the overhang rule (named, asserted byte-identical) and killed on the page's own two-lock digest. For the first type, unlike ダブルダガー's, neither `noMustEmpty` nor `noRoof`
makes a lock match both hands: both are live mutants whose hits are their ablations'. Since the second variant landed, a full
`noMustEmpty` build throws (that variant's window less its must-empty cells is symmetric about the T, ダブルダガー's case), so the
test asserts the throw and measures the first type's symptom on a transcription holding it alone. The first type's window clashes
with STMB Cave's, ダブルダガー's and BT砲's on a cell in every pairing of hands and no lock is a hit of two of them. Garbage reads as filled, and the page itself says the shape is
mostly built when garbage rises, so `garbage_in_window` is a large share of the hit list — a fact about the corpus, read off the test.

**No demo is built, and every board says why** (`cutcopy-demos.test.ts` re-derives each): the third-column terrain has an ODD cell
count (a proof); the T-hole terrain is a multiple of four with no tiling by tetrominoes AT ALL (the hole cuts it into two parts,
neither a multiple of four — the planner's own words, 「no cover under its dealing」, are true and weaker); the basic form is even
but not a multiple of four (a planner limit); and both builds are drawn mirrored, so the as-drawn window the planner fires would
not fit them even built (measured). Named lists and their sizes live in the two tests.

**A second variant, harddrop's (`uncut`), added 2026-10-20 by measurement.** harddrop's page draws two generic Cut Copies; the
second, 「Uncut copy」, saves the WHOLE second TSD slot under the first T (one column toward the open side) rather than its bottom
half. shiwehi.com draws only the first. A single-T window expresses it: the agreement box of every harddrop drawing of it (its
Generic Structures board, the S/Z/J variation of fumen #3, the same variation again beside its STMB Cave comparison, the repeat's
two T's, one T of yakine's pattern, the mix's second T, the T under an STSD; the test pins how many), five rows by six columns — the row above the T, the two cleared rows, the second slot's two rows. Its board is
harddrop's own drawing transcribed as an `external` node (`external: harddrop`, never in `page_order`, which is shiwehi.com's page;
the gate's one opt-in for it), in occupancy only, beside harddrop's drawn after board, and `extra_checks` holds both to the harddrop
record (`external:`). Its follow-up is unsplit, so `followupNoRowmap` is measured EQUIVALENT on it (asserted on a two-lock digest of
harddrop's own drawing, where the other follow-up mutants break it). The two variants' windows clash on a cell; the second type and
STMB Cave are a RELATION, not a clash — in OPPOSITE hands their windows agree on every shared cell, and the STMB Cave page's own
「連続してTSD」 board fires the second type's window mirrored (`cross_source.also_technique`, measured both ways; harddrop says the
second type 「could be easily mistaken with STMB Cave」, and its own STMB Cave comparison, its cave two rows deep, is no hit). The
corpus hits of both are a named list (`STMBCAVE_ALSO_UNCUT`). What was decided NOT to be a variant, by measurement, stays in
`drawn_t_not_fired` with its reason: the deeper-hole S variation is already a drawing of the first type; the stood T after the
Parapet comparison is a Parapet TSS (欄干's TSS window fires at exactly that T, `other_window`, checked); yakine's other two T's
are read on a board that never stands; the Donation boards are donations. The `harddrop` record's `drawings` and
`fires_without_slot` now name the variant each belongs to, and its completeness check runs over both windows.

**Tetrisちゃんねる's 江戸城 is ONE Cut Copy, not a third shape** (measured in `_check_tetrisch` and the TS twin; it read 「two Cut
Copies in a row」 until the overhang rule): the window fires once on 009 at its innermost T; on the board that TSD leaves it fires
nowhere, because the middle T's outer slot has no overhang, and read WITHOUT `window_extra` it fires MIRRORED at exactly the carried
follow-up slot (the gate records `hits: 1` and checks both halves); that T's own follow-up is the last TSD, which leaves nothing. The
page's own 「交互にずれている」 is the alternation of hands. A hit whose follow-up lock is itself a hit is still published as
`followup_is_a_hit` (a named list in the test). Its other images: 002 and 005 draw the T UPRIGHT before 003 and 006 draw it flat
about the same centre (checked), which is shiwehi.com's 「縦向きに入れて」 drawn by a second site; 008 is 001's board coloured by
which TSD each row belongs to (same occupancy, checked); 010 is an annotation the sampler refuses. `--html-dir` re-reads the page and
the images beside the shiwehi snapshot (Pillow; without it one named `pillow:` failure); the weekly wikitext job does not.

**Declined, recorded in `source.declined`**: howtotetris.com's Cut Copy lesson and four.lol state that all rights are reserved and
nothing may be reproduced without permission, so nothing of theirs is transcribed, committed or published; the page says so in a
sentence. A `declined:` rule requires each entry's url, date and reason.

**精選 (since 2026-10-20): the corpus examples are picked by a RULE, never by eye.** `TechniqueSiteProfile.showcase` (opt-in,
千鳥格子 only; every other page is byte-identical) draws, before the case index, EVERY hit of the primary variant with no garbage in
its window and its follow-up fired, at four moments read from the replay (`replay_section.decode_boards`, the hit player's board
only): before the T with its cells dashed, after the first TSD, before the second T, after it. The audit checks the set is the
rule's, in artefact order, and re-reads each first board with `technique_transcription.window_fires` — the Python twin of the TS
matcher that found the hit. How many qualify is a figure (`showcase`), never typed here.

**Own designs (since 2026-10-20): boards nobody drew, found by a search and played by the engine.** The demo planner builds none of
the source drawings, so `pipeline/sim/technique-own.ts` asks the other way round, deterministically (no clock, no random draw): the
variant's window, as drawn, on the floor at every column offset in `technique-own-cutcopy.ts`; outside it the rows the stood T clears
full and the rest, plus two rows above, optional; every cover of the must-fill cells by non-T pieces the planner's two-bag dealing
allows (each of IJLOSZ once or twice, at most four second-bag pieces), smallest first; each handed to the SHARED planner
(`technique-demos.ts`'s `build`, which gained two opt-in options, an in-memory transcription and `maxSteps`, a step COUNT cap so an
over-budget candidate is reported the same on every machine; with both unset it is the emitter's byte for byte, and the nine demo
artefacts moved in `planner_md5` only); stop at an offset after `pick` builds. `emit-technique-own.ts` → `analysis/cutcopy-own.json`
(`report_eligible: false`, `constructed: true`, `own: true`), with every TRIED candidate's outcome counted by kind and how many were
never tried. `cutcopy-own.test.ts` re-derives the candidate lists, re-plans every published board byte for byte, decodes each demo on
its own (board, window, two full TSDs, `reachProblems`), checks no published board is a transcribed drawing, and checks the md5s;
the outcome counts are re-derived only by the full search (`OWN_FULL=1`, or the emitter), which takes long. The demo page plays them
after the drawn boards (`own_rel`), and re-checks each embedded one with `reach_problems` and `window_fires`. Against a wall
(offsets 0 and 4) the search finds no candidate: a count of THIS search (no T in the terrain, the window on the floor), not a
claim about the technique, and the page says so.

**`reach()` caches its whole search (since 2026-10-20).** The BFS never reads the target — it only filters by it at the
end — so `route-demos.ts` keeps, per (board as the engine holds it, piece, `no180`), every resting placement's paths in
discovery order with `reach()`'s own per-spin dedup, and answers each target from that (copies, so a caller cannot
mutate the cache). Entries are keyed by how the engine was built (`newEngine`'s options and date; an engine built
anywhere else keys by its own identity) and dropped least-recently-used past a fixed cap. Nothing it returns changed:
every route demo, technique demo and own-design artefact re-emitted with only its `planner_md5` line moved, and no
page moved. Measured on 2026-10-20 by re-running the own-design emitter and by timing `planOwn` over offset 2's
first 100 candidates against a scratch copy of the old file, with identical results; the timings were not committed
anywhere, so re-measure rather than quote one.

**A cache miss is answered by Rust (since 2026-11-16).** `searchAll` hands the whole BFS to
`pipeline/sim/oracle-rs/src/reach.rs` (its own extern fns in the oracle crate, loaded by `reach-native.ts`, which
builds the crate on first use when stale) whenever `nativeEligible` says the engine is one it ports: SRS+ kicks,
the 「T-spins」 rule, a 10 × 40 board. The start state is still the TS engine's own `initiatePiece`, passed in;
anything else, and `REACH_NATIVE=off`, runs the TS search, which stays the reference. `reach-native.test.ts` holds
the two equal as JSON (placements in discovery order, paths, spins, dedup) on every query the demo planners ask
(two openers and two techniques by default, every planner with `REACH_NATIVE_FULL=1`, which the weekly run sets)
and on generated ragged boards with and without the 180 edge; it prints its counts. The oracle-image job runs its
reach() callers with `REACH_NATIVE=off`, because it builds no crate. Every demo artefact re-emitted with only its
`planner_md5` (or `route_demos_md5`) lines moved. The speed-up was measured once, by hand, on 2026-11-16, and is
not quoted here.

**A second implementation behind the own designs, for REACHABILITY only: the original cold-clear (since 2026-10-20).** `cutcopy-own-cc.test.ts` decodes
every published demo from empty and, on the board just before the stood T and before the follow-up T, asks the `cc-oracle` binary
(`CC_ORACLE_MOVES=1`, `find_moves` ZeroGComplete, `cross-movegen`'s protocol) whether that exact T placement is reachable, then
classifies it with cold-clear's `rotate()` rule (`cc-tspin.ts`; the binary's movegen line carries cells, not a spin status) under
EVERY kick index, since the timeline does not record which one our engine used, and counts the rows the four cells complete on that
board. It found cold-clear reaching both T's of every committed design and calling each a full T-spin clearing two whatever the
kick, because both front corners are filled. Only the reachability half is the Rust binary; the spin half is this repo's own
TypeScript port of cold-clear's rule, so it is not an independent implementation of the spin and must not be read as one. A placement cold-clear's mover does not reach would be its documented
mid-height-tuck asymmetry, named in `CC_UNREACHED` with its reason (measured empty), never a bound. It skips without the binary and
runs beside the cross tests in verify.yml's `oracle-image` job (the flake builds `cc-oracle` for aarch64 only).

**cold-clear's own Cut Copies, played on the demo page after our design (since 2026-10-20): bot games, not corpus, not drawn,
not ours.** The pilot in `tools/cc-coach/FINDINGS-cutcopy-selfplay.md` had cold-clear (the pinned rev, the cc-coach patch and
harness, `COACH_MODE=selfplay`) play alone with no garbage; its replay core is now `pipeline/sim/cc-selfplay.ts` (the tools
script imports it; its output on the pilot's JSONL was compared by hand with the pilot's on 2026-10-20 and was identical
apart from the input path, a one-off check nothing re-runs). `emit-cutcopy-selfplay.ts --games <jsonl> --coach-seed
<n>` scans every game through the engine and the corpus classifier unchanged (`cutcopy-selfplay.ts`), then commits, INSIDE
`analysis/cutcopy-selfplay.json` (`report_eligible: false`, `constructed: true`, `selfplay: true`), each hit game's own
placements up to the last lock deciding a hit's follow-up plus `tail` more, and the engine's timeline of them; the bot's whole
JSONL is not committed (its md5 and the run's settings are in `provenance`). `cutcopy-selfplay.test.ts` rebuilds the artefact
from the committed placements byte for byte (`--rebuild` does the same), pins the hits as a named list, decodes every timeline on
its own (cold-clear's cells at every lock, the window in the hit's hand, both TSDs full and clearing two) and checks the md5s,
the cold-clear harness files among them. What it cannot re-derive is the `scan` summary, which needs the JSONL: re-run the
emitter. The page (`technique_page.py`'s opt-in `selfplay_rel`, default off) draws each game with each hit's board and a link
to the position before its T, prints the scan sentence and the quarantine sentences (their cut-off from the artefact's `tail`) and requires both, and re-checks every embedded game with
`decode_boards` and `window_fires`; it also holds each hit's words (variant, hand, follow-up) to the artefact; its selftest deletes a quarantine sentence, swaps a
hit's hand words, drops a game, moves a hit's T, moves a hit link and reads a hit in the
other hand. The board drawn per hit is not re-read by the audit; `bin/build-docs --check` byte-compares it with the renderer. These games say nothing about how often a person, or the bot under garbage, builds one.

### 千鳥格子練習場

`docs/practice-cutcopy.html` is a page to PRACTISE building a 千鳥格子. Each drill rewinds a board on which a Cut Copy
was really built, and the player builds the shape with the pieces that follow. The page links back to `cutcopy.html`, and
`cutcopy.html` links to it once, through the opt-in `practice_href` (`technique_page.TechniqueSiteProfile`; every other
technique page is byte-identical). The drills are CONSTRUCTED practice boards. They are not corpus data and are in no
count. The artefact says `report_eligible: false`, `constructed: true` and `practice: true`, and the page carries the
quarantine sentences and no claim id or ✓.

| piece | where |
|---|---|
| practice engine | `pipeline/cutcopy_practice_engine.js` (SRS+ kicks, 180, hold, the window fired by the corpus matcher's own `prepare()` output for `cutcopy` and `uncut`, passed in, never typed), inlined into the page |
| drills | `pipeline/sim/cutcopy-drills.ts` (rules) + `emit-cutcopy-drills.ts` (argv and IO) → `analysis/cutcopy-drills.json`; sources are the QUALIFYING hits of `cutcopy-facts.json`, cold-clear's self-play games, our own design and the page's T-hole build, each hashed |
| test | `pipeline/openers/cutcopy-drills.test.ts`: byte rebuild, the named `DRILLS` / `DROPPED` lists, a differential of the practice engine against the reference engine, and the engine's mutants |
| page | `pipeline/cutcopy_practice_page.py` + `.js` + `.css` + `cutcopy_practice_prose.json`, rendered by `bin/build-docs` in its own block (not in `TECHNIQUE_SITES`, no index card); `--selftest` plants the corruptions |
| manual runs | `tools/cutcopy-practice/` holds playwright scripts that solve every drill by touch on a phone profile. They are manual runs, NOT a gate; its README says how to run them |

Selection is code, and every candidate it refuses is in `dropped` with its reason: a duplicate start, a start that can
already fire, and **garbage luck**. Garbage luck means the drill builds only with the garbage hole in its original
column, which is the engine's seeded hole, so nothing records it as the game's. Difficulty is the fewest pieces the
practice engine needs, searched breadth first and exhaustively up to three, any piece (a T included), hold allowed.
Past three it is the drill's own need when that is four, because the solution is a witness; otherwise it is unknown (極難).
`windowCanStand` skips `findBuild` on a board where no window can stand at any offset. It is a necessary condition, so it
changes the time and not the answer. One known limit is that the differential holds the practice engine's placements to
be a SUBSET of the reference engine's. So a kick the practice engine drops is invisible to it, and only a drill that
needs that kick catches it (the test's broken-kick mutant is chosen for that reason). How many drills there are, and
of what, is the artefact's and the test's, never this file's.

```bash
bun pipeline/sim/emit-cutcopy-drills.ts --out analysis/cutcopy-drills.json   # or: bin/emit-corpus --only cutcopy-drills
bun test pipeline/openers/cutcopy-drills.test.ts
python3 -m pipeline.cutcopy_practice_page --selftest                         # --out-dir <dir> renders it
```

Emit it after `cutcopy-facts.json`, `cutcopy-selfplay.json` and `cutcopy-own.json`, which it hashes.

### 社畜トレイン（Shachiku Train）

The same deliverable for `template/shachikutrain.php` (「2020-10-31更新」): `pipeline/openers/shachikutrain-technique.json` (held as a
literal in `extract_shachikutrain_shapes.py`, gated by the shared `technique_transcription.py`), `technique-profile-shachikutrain.ts`
→ `analysis/shachikutrain-facts.json` (`shachikutrain.test.ts`), `technique-demos-shachikutrain.ts` →
`analysis/shachikutrain-demos.json` (`shachikutrain-demos.test.ts`), and `docs/shachikutrain.html` + `docs/shachikutrain-demos.html`
from `shachikutrain_page.py` + `shachikutrain_prose.json`, the seventh card under 中盤手法. Every figure is read off the artefacts and
tests, never typed here.

**NO SHARED FILE CHANGED**, as for 千鳥格子: the transcription and its extract module, the two profiles, the page profile and
prose, one registry line per side, one `TECHNIQUE_SITES` entry, three CI steps. Every pre-existing artefact and page is
byte-identical; `docs/index.html` gains the card.

**The spin is a TSD and the anchor is the flat, nub-down T (STMB Cave's, ダブルダガー's, BT砲's and 千鳥格子's); the follow-up is a
second TSD whose cells the first one's clear splits.** An S one column off a wall and an L hung over its far end make the slot,
roofed over its near end; the two cleared rows drop the row above the slot (the second slot's arms) onto the cell beside the S's
foot (its nub), and the page roofs it with a Z before the second T. The matcher's row map joins the split slot, so `followup` is
data.

**This page draws its spins UNMUTED, and that decided the node kinds.** The shared `spin:` rule requires every cell of a row the
spin clears to be upper case; this page draws the T as `U` and leaves the cleared rows in their colours. So no board here is a
gate `spin` board: each board with a T drawn is a `build` adding its `U` on a DERIVED board (the drawing less the `U`, letter for
letter), and the module's own `tsd:` rule checks what the spin rule would (one T, exactly two rows cleared, the board less it the
derived one). The agreement drawings and `fires_on` boards are those derived boards, slot empty. `r` is the renderer's pale S
(`pale:` checks it is one S); upper case is an earlier piece drawn muted, which the page does inconsistently (two `:colour`
discrepancies name the lone lower-case L cell it leaves; a third names DT社畜's three-cell L, cut by the drawing's bottom edge).

**The window is the agreement box** of the page's five drawings of the shape (the basic form, the 4x2 build, the two 2x2-hole builds
and DT社畜, drawn mirrored and fired under `mirror:`) and harddrop's own Shachiku_Train page, which the source does not cite (pinned
like 千鳥格子's Cut_copy page: oldid, MediaWiki's revision sha1, our sha256 and bytes, urllib through `api.php`; every OTHER drawn T on
it recorded in `drawn_t_not_fired` with why the window misses, so the window does not choose its evidence; `hd_cell`/`_sections`
from BT砲's module, `hd_slots` from 千鳥格子's). Four rows by six columns: the row above the T, the two cleared rows, the row under
them; the second slot's Z roof is outside. The window fires on one routes board, the same author's stick spin `2.sd`, recorded in
`cross_source.also` (`routes_fire_none` says no board by another author does); on no other technique transcription's board.
`other_windows` records, measured and complete both ways, every other technique window that fires on a drawn T of harddrop's page —
EVERY variant of each other file (千鳥格子's `uncut` and 欄干's `parapet_tss` included), which until 2026-10-20 read only each file's
first; an entry names its `variant` only when it is not the file's first, and a selftest plants a second variant that fires.

**Per variant, measured (`extra_checks`):** the basic form and the 4x2 build — the T the page draws next is exactly the window's
follow-up slot re-anchored at the build's T (`second:`); the boards between the two TSDs are what the first TSD leaves plus the Z
(and the I), measured. The two 2x2-hole builds (「STSDの地形が現れます」 and the TST terrain) — the first TSD is the window's, but the
page's next step is the STSD or TST in the hole, so they are `not_expressed` past the first spin: the cell under the follow-up's
nub is open, the follow-up T fills one row of the drawn after board (`fills`), and STSD's own window fires nowhere on it. DT社畜 —
the window fires once, mirrored; the DT砲 hole it keeps under the follow-up's nub is not drawn past that and is `not_expressed`.
The rule ties `not_expressed` to the open cell under the nub, both ways (`later:`).

**STMB Cave, measured, not assumed.** harddrop's STMB_Cave page (the revision wiki-tspin-techniques.json pins, checked equal; its
caption equal to that file's quoted sentence) says a variation 「has the same shape and steps as Shachiku Train」. Its table 17
draws that variation (an O base: a cave three wide under the T), the Shachiku Train it compares (a J base) and the second TSD.
This window fires on the J base only and STMB Cave's (`stmbcave-technique.json`) on the O base only (`stmb:`); the bases differ
only in the row under the nub row, and the two windows, anchored on the same flat T, clash at TWO cells there: the cell under the
nub and its neighbour under one arm (the right as drawn, the left mirrored), recorded as `clash` and re-measured by the gate
(`stmb:`) and the test. harddrop's own Shachiku_Train page draws the same comparison (its tables 10 and 11; the gate holds the
boards equal). So 「the same shape」 holds in the cleared rows, where both windows read and agree, and fails at those two cells;
STMB Cave's window does not read the row above the T (`rows_both_read`), so nothing compares the two there. This paragraph
said 「the cell under the nub」 and 「holds above the T」 until an audit anchored both windows: the test's `toContain` could not
see the second cell, and the row above the T was never read by both.

**What discriminates is measured per window part** (`shachikutrain.test.ts`, `PART_ONLY`), as for 千鳥格子: neither part above or
below the cleared rows reaches the headline alone, and `noMustEmpty` and `noRoof` are live mutants whose hits are their ablations'.
The window clashes with STMB Cave's, ダブルダガー's, BT砲's and 千鳥格子's in every pairing of hands, and no lock is a hit of two.

**The window says the SHAPE stood; `qualify` says whether it was BUILT** (since 2026-10-23, rules agreed with yachi
reviewing the hit list). `pipeline/sim/shachikutrain-qualify.ts` is the profile's opt-in `qualify` hook (`technique-profile.ts`),
read by `assemble`: a hit qualifies only if the cells `basic.spin` draws as its S and L are each a cell of a piece with all four
cells still on the board (`fragment` otherwise), none is garbage (`garbage_in_shape`), the Kaidan window does not fire at the same
T (`kaidan_window`: the two windows clash on no cell, so a lock both fire on is read as a Kaidan), and the board is not emptied
within `DPC_LOCKS` locks before or after the T (`dpc`: the DPC setup, a TSD built from the pieces a Perfect Clear left, into a
second one). A failing hit stays in `hits` with `qualifies: false` and every rule it fails. Piece ownership runs through the
digest's row map and is checked cell for cell against the board the matcher read (a mismatch throws). The first version counted
`dpc` only AFTER the T; yachi then read the hits that passed every rule as DPCs, and measured, each had emptied the board a few
pieces before its T, so the rule covers both sides. How many qualify is the artefact's and `shachikutrain.test.ts`'s
(`QUALIFIED_HITS`, `DPC_ONLY`, `QUALIFY_BY_PLAYER`), never this file's. **The page prints that count and nothing else of the corpus** (since 2026-10-23, yachi's
call: no hit qualified then, and a page opening on the window's hits, its follow-up table and its case index read as the technique
being played). The profile's opt-in `corpus_qualified_only` (`technique_page.py`) keeps the boards, the window and the rules, prints
one figure, the qualifying count, drops the headline, controls and follow-up, and lists only the qualifying hits as cases (none
until 2026-11-23 brought the first, read the list off the test; the selftest flips one to qualifying and must see it listed with its replay link). The index card counts
the qualifying hits too. The artefact and its tests still hold every hit; every other technique page is byte-identical. The hook's TYPE lives in `technique-profile.ts` and its call in `technique-facts.ts`, both hashed, so every
technique artefact moved in its `emitter_md5` / `classifier_md5` lines and nothing else.

**No demo is built, and every board says why** (`shachikutrain-demos.test.ts` re-derives each): the basic form's and the TST build's
terrains have ODD cell counts (a proof); the STSD build's terrain has tilings but none under the planner's dealing; DT社畜's L is
three cells; the 4x2 terrain has no tiling at all (two parts of six), a profile reason, because given that chain the planner stops
first at the pale S, which it reads as a piece R (measured in the test). Like BT砲's and 千鳥格子's, both harddrop records
(`cross_source.harddrop` and `cross_source.stmb_cave`) are refetched weekly by `check_wikitext_sources` and re-checked with
`--wikitext-dir`; the shiwehi page is not. Named lists and their sizes live in the two tests.

### 欄干（Parapet）

The same deliverable for `template/parapet.php` (「2021-03-23更新」): `pipeline/openers/parapet-technique.json` (held as a literal in
`extract_parapet_shapes.py`, gated by the shared `technique_transcription.py`), `technique-profile-parapet.ts` →
`analysis/parapet-facts.json` (`parapet.test.ts`), `technique-demos-parapet.ts` → `analysis/parapet-demos.json`
(`parapet-demos.test.ts`), and `docs/parapet.html` + `docs/parapet-demos.html` from `parapet_page.py` + `parapet_prose.json`, the
eighth card under 中盤手法. Every figure is read off the artefacts and tests, never typed here.

**It is a donation, and the first technique page whose payoff is not a second T-spin.** An L stood on end, shifted one column
(the page: 「%Lを1列ずらして立てて置き」 — it says nothing about the wall, and BT砲's page draws the L against it), its foot under the
slot's left end, a roof over its right end: the flat, nub-down T clears the T's arm and the L's foot, and the column under that arm
opens from the top to the floor. harddrop and Tetrisチャンネル draw the next step as a Tetris into that well (harddrop: an I on the
fumen's next page; Tetrisチャンネル: its 4-deep sequence ends on one). shiwehi names a Tetris only as its reason to fire the TSS
rather than the TSD (「TSDではなくTSSを打つ理由…打後の地形が1段高くなるためその後テトリスを送りやすい」), never as what follows the
TSD, and the prose attributes it that way. So the variant carries a `payoff` (`well_quad`) in place of a `followup` — exactly one of the two, refused otherwise by the matcher and by
the gate's `grammar:`. `wellPayoff` (`technique-facts.ts`) carries the WELL CELL through every clear and garbage insertion, verified
step by step as the follow-up slot is, to the first later lock with a cell in its column: fired iff that lock is inside the verified
prefix, has a cell at or below the carried cell, is an I and cleared four (else `past_verified`, `well_covered`, `well_filled_not_i`,
`i_in_well_not_quad`, `rowmap_unverified`, `slot_off_board`, `round_ended`). **What the window entails is not reported as a
payoff**: that the column re-opens and that the well is at least two deep are decided inside the window (its must-empty well cells
and its cleared rows), so a check on either could never fail — the NaiveClauseForced screening question, asked before writing the
payoff. Each hit carries `well_depth` (the empty cells under the well cell before the spin, garbage filled), and
`well_depth_lt4` names the shallow ones. The gate's rule (d') checks the payoff on the DRAWING: the payoff board is the spin
board's after board, the well column is empty top to bottom there, and every filled cell of it on the spin board is in a row the
spin clears (harddrop's re-opening clause, on the page's own boards).

**Two variants on one terrain, each measured at its own spin.** `parapet` is the TSD; `parapet_tss` the TSS the page draws on the
same terrain (the T stood, nub right, clearing only the foot's row, the well kept one row higher). The matcher reads a variant's
opportunity off its transcription's `spin`/`lines` (checked against each other, and required to be the profile's `opportunity` or
one of its `controlSpins`); under the TSS variant the TSD takes the TSS's place among the controls. For the seven earlier techniques
(one TSD variant each) this is the identity, which is why their artefacts moved only in their hash lines. Three TSS controls are
STRUCTURAL zeros the test re-derives from the window, not measurements: `no_roof` equals the TSS headline (no window cell lies above
its T), and a TSD (flat T) or a TST (every T row but the cleared one holds a must-empty cell) cannot hit the TSS window; nor a TST
the TSD window. The page renders both variants (`technique_page.py`'s opt-in `more_variants`: the TSS's figures keyed
`parapet_tss:<key>`, its headings from the prose's `more_variants.parapet_tss`).

**The window is the agreement box** (rows 1-5, columns 1-5 of `tsd.spin`, the same box for both variants) of the page's two basic
forms and four external drawings, each per variant: BT砲's page's Parapet (`btcannon-technique.json`'s `parapet`, same author, the L
against the wall — which is what puts column 0 outside); harddrop's Parapet page (Chopin's; ONE fumen and no pfrow table, decoded
once with knewjade's tetris-fumen 1.1.3 and recorded page by page — the board page 9 locks its T into, the T and the I locks; the
decode is NOT re-run in CI, an open item); and Tetrisチャンネル's two Parapet boards (the page this page cites; its sixteen JPEGs
are committed under `spec/fixtures/tetrisch-parapet/` and read with the jp-forecast sampler, which reads fifteen and refuses the
annotation 008). The TSS slots on the external drawings are OUR READING (they draw only the TSD). The gate's external drawings now
may name the `variant` they are drawings of (`technique_transcription.external_for`; one that names none is a drawing of every
variant, so the earlier techniques' are unchanged). Tetrisチャンネル draws the plain TSD on both terrains beside its Parapet, the T's
nub plugging the well — its own control — and `tetrisch:` measures the windows never fire there, nor on the bare terrains;
`after_spin` of each spin image is its after image; 015 less its I is 014 and the I clears four in the well column; the wells are 2
and 4 deep where drawn. The TSD window fires on two same-author 山岳積み2号 boards (`cross_source.also`; 9-row boards the route
artefact cannot match, so no cross-route) and, measured by `bt:`, on BT砲's page's Parapet and its 途中BT build (「実は欄干を組む形から
BT砲にすることができます」: the BT is built on this terrain). That is a relation, not a clash: in the same hand BT砲's window and this
one agree on every cell they share, so the test names their common hits (`BTCANNON_ALSO_PARAPET`) rather than asserting none;
against STMB Cave, ダブルダガー, 千鳥格子 and 社畜トレイン the windows clash in every pairing of hands and the hit sets are disjoint.
Of the three external records only harddrop's is a pinned MediaWiki revision, so `check_wikitext_sources` discovers it and refetches
it weekly (the spec's `wikitext_checks`, the harddrop half of `--html-dir`, with a `synthetic_wikitext` holding its quote and its one
fumen; the selftest plants a fumen edit where a pfrow page loses a cell). The shiwehi page and the Tetrisチャンネル page and images are
not re-read weekly: an open item. `--html-dir` re-reads all three (Pillow for the images; without it one named `pillow:`
failure and the hashes only).

**Donation, cross-checked.** `parapet.test.ts` re-implements `donationCols` at its shipped clauses (importing `emit-opener-facts.ts`
runs a session), reproduces every session's per-player `donation.players[].donations` exactly, and names every hit that is not a
donation at its well column in `HIT_NOT_DONATION` with the re-derived clause it fails: only `filled_above_window` (a filled cell over
the slot in the well column, outside the window), `cavity_lt4` and, since 2026-10-25, `incomplete` (a plug cell in the cleared rows
that is garbage or a fragment, read off the digest's ownership grid) occur — never the walls, which the window itself decides.

**What discriminates is measured per window part, per variant** (`PART_ONLY`): the rows above the cleared rows, the cleared rows,
and the well rows under them; no part reaches the headline alone, and the well rows cut the most. The TSD's `no_roof` ablation is
exactly its `below` part. Mutants: `payoffAnyPiece` and `payoffNoQuad` (new, shared) and the follow-up mutants `followupUnmirrored`
and `followupNoRowmap` (honoured by the well) each move only payoffs on the corpus, and the test also builds two-lock digests from
Tetrisチャンネル's 4-deep sequence and harddrop's fumen, as drawn and mirrored, on which the payoff fires and each payoff mutant breaks
it (`followupNoRowmap` needs garbage under the well to matter: a spin's own clear is always above the well cell).

**The window says the SHAPE stood; `qualify` says whether it was BUILT** (since 2026-10-23, at yachi's request:
社畜トレイン's rules carried over). `pipeline/sim/parapet-qualify.ts` is the profile's `qualify` hook: the six cells both
builds draw as a piece of their own inside the window (the stood L and the two roof cells, mirrored with the window) must
each be a cell of a complete piece and never garbage (`fragment`, `garbage_in_shape`), the L's four cells one piece
(`l_not_one_piece`, the page's 「%Lを1列ずらして立てて置き」), and no Perfect Clear within `DPC_LOCKS` locks either side of
the T (`dpc`). 社畜トレイン's Kaidan rule does not apply: the two windows clash in every pairing of hands. Ownership is
`shachikutrain-qualify.ts`'s exported `owners`, checked cell for cell against the board the matcher read. The page is
`corpus_qualified_only`: it prints how many hits of either variant qualify and lists those alone, with their replay
links; the report's region, chart, strip and the replay labels drop the rest, as for 社畜トレイン. Every 建議 tagged item
that cited the old 欄干 hit counts was deleted or cut to its other technique on the same pass (they described shape-only
hits). The counts and named lists are `parapet.test.ts`'s (`QUALIFIED_HITS`, `ONLY`, `QUALIFY_BY_PLAYER`), never this
file's. Exporting `owners` moved 社畜トレイン's facts `emitter_md5` and demos `classifier_md5` and nothing else of it.

**No demo is built, and every board says why** (`parapet-demos.test.ts` re-derives each): the O-roof terrain is a multiple of four
with no tiling AT ALL (the well and the L's stem cut it into two parts, neither a multiple of four — 「no cover under its dealing」
is true and weaker), and the Z-roof terrain is even but not a multiple of four (a planner limit), the four boards drawn on it
standing on it. The shared planner gained one branch — a payoff variant's demo ends on the stood T, with nothing swapped out of the
hold for a second T — which no committed chain reaches, so the demos test runs it on a SYNTHETIC copy of the transcription (the
O-roof terrain widened until it tiles; a temporary file, never committed or published): the engine arbiter accepts it and it ends on
one full TSD. Named lists and their sizes live in the two tests.

### 階段のドネイト（Kaidan Setups）

The same deliverable for `template/kaidansetup.php` (「2021-03-23」): `pipeline/openers/kaidan-technique.json` (held as a literal in
`extract_kaidan_shapes.py`, gated by the shared `technique_transcription.py`), `technique-profile-kaidan.ts` →
`analysis/kaidan-facts.json` (`kaidan.test.ts`), `technique-demos-kaidan.ts` → `analysis/kaidan-demos.json` (`kaidan-demos.test.ts`),
and `docs/kaidan.html` + `docs/kaidan-demos.html` from `kaidan_page.py` + `kaidan_prose.json`, the ninth card under 中盤手法. Every
figure is read off the artefacts and tests, never typed here.

**No shared RULE file changed** — not the matcher, the planner, the gate or the renderer. Three shared files did move, and
are named in the 中盤手法 paragraph above: `technique-profile.ts`'s docstring (hashed, so every technique artefact's
`emitter_md5` / `classifier_md5`), 社畜トレイン's transcription (its `other_windows` data), and the new shared test helper
`technique-donation-checks.ts` lifted out of `parapet.test.ts`.

A staircase, a Z stood on end on its lowest step at the wall, a roof over the slot's end away from the wall: the flat,
nub-down T (STMB Cave's, ダブルダガー's, BT砲's, 千鳥格子's, 社畜トレイン's and 欄干's anchor) makes a full TSD that clears the two rows the
Z's top half is in, and the column beside the Z's foot opens from the top to the floor. So the variant is 欄干's shape of record: one
TSD and a `well_quad` payoff, which the matcher, the planner, the gate and the renderer already carried. The window counts no steps
and does not see the Z: the page's four-step form and its three-step S and J forms are one window. harddrop builds the same edge
from other pieces and from line clears, but those drawings carry no T and the window fires on none of them, so that it fires once
they are completed is reasoned from its reading occupancy only, not measured.

**The payoff is harddrop's, and the page and the artefact say so.** shiwehi.com names no Tetris after a Kaidan (its next step is
ST積み or よしひろ積み, which nothing measures); harddrop's Kaidan_Setups page says the column should be open again and its Anchor_Set page
draws the I clearing four into it (`payoff:` checks that drawing: one vertical I in the re-opened column, four rows filled). The
page draws its well three deep, so the facts test's payoff digest on the page's own board gives `i_in_well_not_quad`, and the board
on which the payoff fires is CONSTRUCTED (the bottom row repeated once) and says so.

**The window is the agreement box, and it holds the one choice.** Over the page's three builds and two DT砲 boards (mirrored),
harddrop's four Kaidan_Setups drawings, Anchor_Set's Kaidan (mirrored) and the Kaidan BT砲's harddrop record holds (mirrored,
read from `btcannon-technique.json`), there are three maximal boxes on which every drawing agrees: the cleared rows alone, the
cleared and well rows (no roof), and the window, which is the only one holding the roof. The facts test measures the other two as
controls (`OTHER_MAXIMAL_BOXES`) and asserts nothing about them. Both harddrop pages are pinned revisions (`revision_sha1`), read
with `kd_cell` (blank/`-`/`--` empty; a digit filled; `P`/`SP` the T; `'X` the next piece, empty before it; every other code
`hd_cell`'s), and `check_wikitext_sources` discovers both by structure and re-reads them weekly with `--wikitext-dir`; the
shiwehi page is re-read only by a person with `--html-dir`. harddrop STMB_Cave's last table (a Kaidan beside an STMB Cave
variation) is recorded by pointer to 社畜トレイン's pin, not re-pinned: its window leaves that board.

**Relations, measured both ways (`other:`).** This window over every board of every other committed technique transcription,
and every other technique window over every drawing this one holds, are recorded complete both ways. With 社畜トレイン's window,
anchored on the same flat T in the same hand, it clashes on NO cell: the Kaidan window fires on 社畜トレイン's 2x2-hole builds'
first TSD, on its DT社畜 (mirrored) and on several of harddrop's Shachiku_Train drawings of the shape itself (every board listed
in `other_windows`), and cannot tell them apart, and the common corpus hits are a named list (`SHACHIKUTRAIN_ALSO_KAIDAN`), never asserted
absent. STMB Cave, ダブルダガー, BT砲, 千鳥格子 and 欄干 clash in every pairing of hands and their hit sets are disjoint;
STSD's and インペリアルクロス's T stands up. The hits are checked against harddrop's Donation predicate (`technique-donation-checks.ts`,
lifted out of `parapet.test.ts` and shared): every hit that is not a donation fails only a clause outside the window.

**No demo is built, and every board says why** (`kaidan-demos.test.ts` re-derives each): the four-step staircase has an ODD
cell count (a proof); the three-step staircases tile, but never without a T, and the planner's dealing keeps the T's for the spin
(its 「no cover by non-T pieces」 is the measurement, not a proof); the DT砲 boards are even but not multiples of four and drawn
mirrored, so the as-drawn window would not fit them even built (measured). Named lists and their sizes live in the two tests.

### 途中DT砲（mid-game DT Cannon）

The same deliverable for `template/dtcannon.php` (「2024-08-29更新」): `pipeline/openers/dtcannon-technique.json` (held as a
literal in `extract_dtcannon_shapes.py`, gated by the shared `technique_transcription.py`), `technique-profile-dtcannon.ts` →
`analysis/dtcannon-facts.json` (`dtcannon.test.ts`), `technique-demos-dtcannon.ts` → `analysis/dtcannon-demos.json`
(`dtcannon-demos.test.ts`), and `docs/dtcannon.html` + `docs/dtcannon-demos.html` from `dtcannon_page.py` + `dtcannon_prose.json`,
the tenth card under 中盤手法 (yachi's pick, 2026-10-24). Every figure is read off the artefacts and tests, never typed here.

**No shared RULE file changed**: the flat, nub-down T into a TSD whose follow-up is a TST standing on its nub column is BT砲's
shape of record (`followup.lines` 3, the slot split by the two cleared rows and joined by the row map). The one shared edit is a
`dtcannon` entry in `technique-qualify.ts`'s `QUALIFY_OPTIONS` (and a docstring clause naming it), which every technique
artefact hashing that module re-emitted for: the eight facts and demos moved in their hash lines only, and `cutcopy-own.json` /
`cutcopy-selfplay.json` in `classifier_md5` only. Like BT砲 it is also an opener (開幕DT砲), so a hit in the opener window is a
column, never filtered; the opener hits are exactly the rounds `DT_ORDER_IN_OPENER` already names as DT Cannon first bags, which
`dtcannon.test.ts` checks against `ordering.per_round`.

~~**Its snapshot is MARKDOWN, not HTML, and it is the weakest pin of any technique.** … An open item: refetch the raw HTML and
pin harddrop's DT_Cannon revision once a session can reach them.~~ **Closed 2026-10-24.** The snapshot is the page's raw HTML
(`dtcannon.html`, fetched with curl and the YE2 intermediate, TLS verification on, as 山岳積み2号's), and its renderer's colour map
(`column-exp.js`, hashed in `source.renderer`) was read: `p` is #ff33ff and `y` the pale Z, the mirror partner of `r`. Every board
and quoted sentence is the markdown transcription's, letter for letter; the one metadata fix was the page's created date. harddrop's
DT_Cannon is a redirect to Double Triple Cannon Setups, whose revision is pinned in `cross_source.harddrop` (oldid,
`revision_sha1`, sha256, bytes; read with urllib through `api.php`), so `check_wikitext_sources` discovers it and refetches it
weekly with `--wikitext-dir`. Its drawings the window fires on are agreement drawings, every other drawn T on it is in
`drawn_t_not_fired` with why the window misses, its no-T boards the window fires on in `fires_without_slot`, and the boards that
nearly fire in `near_misses` (the DT STSD form differs at exactly the cell harddrop draws empty; the Higher Notch board leaves the
window off-board) — all complete both ways, measured by the gate. The window and the corpus hits did not move; the artefacts moved
in `transcription_md5` only.

**The window is the agreement box** of the page's eight drawings and the two SDPC Spin boards. It reads no `B`; `p` (pink) and `y`
are read from the page's renderer. One measured relation the gate's miss rule does not see: `dtdt.tst` draws the first DT's TST
with the second DT already stacked above it, and the window fires there, as drawn, at that second DT's TSD slot —
`dtcannon.test.ts` pins it (`SECOND_DT`). **Qualify**: the key cell is the overhang over the TST stem alone, the one window cell
every build places as a piece. `noRoof` makes a lock match both hands and is refused (asserted to throw); `followupAnyT` is
measured equivalent and named. **No demo is built**: odd cell counts (a proof), boards even but not multiples of four (a planner
limit), the DTDT residue boards, and のそみ砲's illustrations, which do not separate terrain from page pieces (a reading, not a
measurement); `dtcannon-demos.test.ts` re-derives each.

### 基本的なドネイト（basic donating）

The same deliverable for `template/basicdonating.php` (「脱初心者のための基本的なドネイト」, 2024-10-07 版; yachi's 「下一個中盤」,
2026-10-24): `pipeline/openers/basicdonating-technique.json` (held as a literal in `extract_basicdonating_shapes.py`, gated by the
shared `technique_transcription.py`), `technique-profile-basicdonating.ts` → `analysis/basicdonating-facts.json`
(`basicdonating.test.ts`), `technique-demos-basicdonating.ts` → `analysis/basicdonating-demos.json`
(`basicdonating-demos.test.ts`), and `docs/basicdonating.html` + `docs/basicdonating-demos.html` from `basicdonating_page.py` +
`basicdonating_prose.json`, the eleventh card under 中盤手法. Raw-HTML snapshot, fetched like 途中DT砲's; some boards are indented
with a tab, which the opt-in `snapshot_indented` reads. Every figure is read off the artefacts and tests, never typed here.

**Since 2026-10-26 it is matched by a RULE, not by windows (yachi: 「取代基本的なドネイト嘅認法」).** 「TSDで消える2列だけを埋める」,
as yachi states it: a piece overhangs empty cells inside the rows the T-spin clears, and the clear opens them from the top
again — any column, any depth, any distance from the T. `pipeline/sim/basicdonating-rule.ts` (`donationColumns`,
`donationDetector`) is the profile's `detect`, and a variant with `window_basis: rule` has no window: a column DONATES when, at
its topmost empty cell outside the cleared rows and directly under a cleared-row cell, (1) every filled cell of the column above
it is in the cleared rows (so the clear re-opens it), (2) each is the T or a cell of a complete piece, never garbage or a
fragment, (3) the cell above it is not the T's nub (yachi: 「呢個係普通tspin」), and (4) THE HOLE CAME FIRST: when the piece
directly over the hole locked, the cell under its lowest cell in that column was already empty, read on the ownership board
before that lock (since 2026-10-27, yachi on 10-22 m8r3 lock 31, whose covering I sat on the floor until garbage rose under it:
「呢個唔算，唔係完整piece，唔夠elegant」; the 捐窿 table's `wellAtPlug` is the same idea, kept separate). A covering piece may keep cells above the
cleared rows (yachi: 「算」); `cover` records `cleared` / `kept`. The hit's own column (its payoff well and its box) is the one
nearest the T, then the leftmost; the box runs from the row over the cleared rows to the row under that hole. Ablations are
the four clauses dropped (`allow_t_nub`, `allow_fragment`, `no_reopen`, `allow_late_hole`); the Python twin reads no ownership, so rules 2 and 4 are TS only. The six hole windows `k1`..`k6` and the `nub`
window that came before were retired: they matched the page's own distances only, and yachi's review of their hits found holes
the build never covered and overhangs that were never holes. The rule's Python twin (`rule_columns`, `rule_own`,
`rule_window`, `rule_accounting` in `technique_transcription.py`) holds every spin board of the page to it both ways (a miss is
a `rule_not_fired` entry with a reason), and `basicdonating.test.ts` holds the TS rule to the Python one on every drawing. The
payoff is 欄干's `well_quad`, harddrop's next step, not the page's. Two older opt-ins in the shared gate stay:
`snapshot_indented` and `muting_slips`.

**Qualify is two rules** (`pipeline/sim/basicdonating-qualify.ts`). `other_page` (yachi: 「有啲已經係其他pattern」): a T at which
any other technique page's window fires (any variant, either hand) is that page's. `opener_route` (yachi's decision card,
2026-10-27, on 10-22 m8r1 pinglamb lock 24, 迷走砲's third-bag 「STMB cave の形」 TSD): the round is a case of an opener route
artefact (`ROUTE_ARTEFACTS`) that matched a bag-2 board, and the T locks within `ROUTE_LOCKS` (14, two bags) after that match,
so it is the route's own continuation — the 迷走砲 page draws those TSDs with placeholder cells, so no window can claim them.
The route artefacts are hashed by this page's facts, so **emit the route facts before 基本的なドネイト's**. The build rules (complete pieces, no
garbage) are inside the donation rule itself, and the whole-shape rule does not apply to a rule variant. `COMMON` in the test
pins how many of each other page's hits are donations here (counts are the test's). Every rule hit
carries `donation: {columns, box, t_cells}`; `t_cells` is what the page's thumbnails draw the T from. The other gates'
`other_windows` records (kaidan, shachikutrain) name the rule's firings as variant `rule`, one-handed.

**The report region and the replay labels see one variant.** **No demo is built**: odd cell counts (a proof), even counts not
multiples of four (a planner limit), and most boards drawing the donated pieces and the T in one diagram with no board of the
pieces placed before the T; `basicdonating-demos.test.ts` re-derives each reason by kind. Named lists and sizes live in the tests.

### King Crimson

The same deliverable for harddrop's `King_Crimson` page (「a T-Spin Triple layered on top of a Super T-Spin Double」):
`pipeline/openers/kingcrimson-technique.json` (held as a literal in `extract_kingcrimson_shapes.py`, gated by the shared
`technique_transcription.py`), `technique-profile-kingcrimson.ts` → `analysis/kingcrimson-facts.json` (`kingcrimson.test.ts`),
`technique-demos-kingcrimson.ts` → `analysis/kingcrimson-demos.json` (`kingcrimson-demos.test.ts`), and `docs/kingcrimson.html` +
`docs/kingcrimson-demos.html` from `kingcrimson_page.py` + `kingcrimson_prose.json`, the twelfth card under 中盤手法 (yachi's
request, 2026-10-29). Every figure is read off the artefacts and tests, never typed here.

**The first technique page whose primary source is not shiwehi.com**, which draws no King Crimson (measured 2026-10-29: its
template index lists none). The page is a pinned MediaWiki revision (oldid, `revision_sha1`, our sha256 and bytes, read with
urllib through `api.php`, never curl), and so are the two other harddrop pages whose King Crimson drawings join the agreement
set (T-Spin_Triple_Setups, Super_T-Spin_Double, each selected by that page's own King Crimson label, never by the window);
`check_wikitext_sources` discovers all three by structure and re-reads them weekly with `--wikitext-dir`. harddrop never mutes a
cleared row, so every spin board is a named `:muting` discrepancy (`muting_slips`); the readings (`p` the placed T, `s` one cell
of the S drawn lighter, `Q` the light-grey stack) are in the JSON's `legend` / `reading`, and the page renders `q` muted.

**The spin is a TST and the anchor is the T STOOD UP, nub toward the open side; the follow-up is the STSD under it**, a full
T-spin Double the engine credits (`followup.lines` 2). The TST's cleared rows are all above the lower slot, so the follow-up slot
is not split (`followupNoRowmap` is measured equivalent and named). No shared RULE file changed: the matcher already carried a TST
opportunity with a TSD follow-up. **The window is the agreement box** of the four drawings on this page and the two on the other
pages; what discriminates is the STSD slot under the T alone (the rows above and the cleared rows each admit every scored full
TST), measured per part in the test. The follow-up lock of a King Crimson is an STSD hit in the OPPOSITE hand (STSD draws its T
nub left, King Crimson its STSD nub right): `kingcrimson.test.ts` pins every such pair (`STSD_FOLLOWUPS`) and the hand flip.
**Qualify**: the key cells are the overhang row over the well (`QUALIFY_OPTIONS.kingcrimson`), not the default roof cells, whose
third cell is the well's wall the drawings show as grey stack. The `kingcrimson` entry in `technique-qualify.ts` moved every
artefact hashing that module (the other eight pages of the section below, plus `cutcopy-own.json` / `cutcopy-selfplay.json`'s `classifier_md5`) in
its hash lines only. Named lists and their sizes live in the two tests. The demo page's quarantine sentence names the profile's
`opportunity` (`technique_page.py`'s `OPP_WORD`; every other page's is TSD, so their pages did not move).

### Cave TSS 接 TST

The same deliverable for the 「Cave TSS to TST」 board of harddrop's `T-Spin_Triple_Setups` page (Garbage Manipulation),
added because yachi sent a YouTube short (`vr1N137z038`, Tetris Effect: Connected) that plays it (2026-11-12):
`pipeline/openers/cavetsstst-technique.json` (held as a literal in `extract_cavetsstst_shapes.py`, gated by the shared
`technique_transcription.py`), `technique-profile-cavetsstst.ts` → `analysis/cavetsstst-facts.json` (`cavetsstst.test.ts`),
`technique-demos-cavetsstst.ts` → `analysis/cavetsstst-demos.json` (`cavetsstst-demos.test.ts`), and `docs/cavetsstst.html` +
`docs/cavetsstst-demos.html` from `cavetsstst_page.py` + `cavetsstst_prose.json`, the thirteenth card under 中盤手法. Every figure
is read off the artefacts and tests, never typed here. The harddrop page is the same pinned revision King Crimson's
transcription records, so `check_wikitext_sources` re-reads it weekly; the short was downloaded through Tailscale, read by
eye off one frame (palette sampling misread Tetris Effect's lit cells), and is not committed or refetched (its sha256 is ours).

**The first technique whose opportunity is a MINI T-spin.** A T goes into a cave under an L roof; three of its centre's
corners are filled but only one on the nub side, so the engine credits a mini T-spin Single, and that clear opens the TST
slot beside it. The variant carries `credit: mini` (with `credit_note`), and four shared files read it, each
default-preserving: `technique-facts.ts` (`Variant.credit`, `variantOpp`: the opportunity is `mini_TSS`, so the denominator is
the scored mini TSSs, and the follow-up TST must still be full), `technique_page.py` (`audit_replay_links` wants spin code 1,
and the opt-in `opportunity_word` names the spin on the demo page), `replay_labels.technique_matches` (the same spin code, and
the label says 「mini TSS」) and `routes_techniques_section` (the cell says 「mini TSS」). `technique-facts.ts` and
`technique-qualify.ts` (its `cavetsstst` entry) are hashed, so every technique artefact, `cutcopy-own.json` and
`cutcopy-selfplay.json` moved in their hash lines and nothing else (checked with `git diff`), and every report moved only in
its routes-techniques row list. The window is the agreement box of harddrop's board and the short's; no routes board and no
other technique's board fires it. No demo is built: the terrain and the board before the TSS are not multiples of four (a
planner limit), the board after it has covers only with a T (enumerated in the demos test), and the TST board is odd. The
corpus has one hit, which qualifies; whether its follow-up fired, and the named lists and mutants, are the tests'.

### ハンバーガー（Hamburger）

The same deliverable for harddrop's `Hamburger` page (「a form of sustainable T-Spin Single stacking」), pinned by revision
like King Crimson's (oldid, `revision_sha1`, sha256 and bytes, urllib through `api.php`), so `check_wikitext_sources`
discovers it and re-reads it weekly: `pipeline/openers/hamburger-technique.json` (held as a literal in
`extract_hamburger_shapes.py`), `technique-profile-hamburger.ts` → `analysis/hamburger-facts.json` (`hamburger.test.ts`),
`technique-demos-hamburger.ts` → `analysis/hamburger-demos.json` (`hamburger-demos.test.ts`), and `docs/hamburger.html` +
`docs/hamburger-demos.html` from `hamburger_page.py` + `hamburger_prose.json`, the fourteenth card under 中盤手法. Every
figure is read off the artefacts and tests, never typed here.

**A full TSS, the T flat and nub down, whose clear opens a well two columns from the nub.** A piece covers the hole and the
cell between it and the nub (the row the TSS clears); the window is the agreement box of the page's three drawings of the
shape and SDPC Spin's and stick spin's bag 1 (`cross_source.fires`, measured both ways; their bag-1 TSS IS this shape, so
the opener hits are pinned by name in the test against both route artefacts and counted in the `in_opener` column). **They
never qualify** (yachi: 「開局唔洗計啦，叫得中盤」): `hamburger-cover.ts`'s `withMidGameOnly` adds the qualify reason
`in_opener` to every hit inside the opener window, outside `technique-qualify.ts`'s rules, so `technique-qualify.test.ts`
reads verdicts without it and `hamburger.test.ts` checks the wrapper. Garbage is filled, so a garbage row's hole counts as the hole. The payoff is 欄干's `well_quad`: the page stacks
the shape again over the well several times before the I (「After a few iterations, use an I piece to clear the
excess.」), so the prose words `well_covered` / `well_filled_not_i` as 「再疊多層（重複）」, never as a miss. The payoff board
is DERIVED (`spin.after`, the page draws no after board), which needed one opt-in in `technique_transcription.py`'s payoff
rule; every other gate's output is byte-identical.

**The cover is yachi's rule (「用S/Z 砌hamburger 先算，除非有其他完整piece 砌到」).** The two cover cells and the roof are
`QUALIFY_OPTIONS.hamburger`'s key cells, so `fragment` / `garbage_in_shape` refuse a cover of garbage or a cut piece, and
no single piece is required. `hamburger-cover.ts` adds a `cover` field to every hit (`one_sz`, `complete_pieces`,
`not_complete`, or null when ownership is unverified), and the overview and the index card split the qualifying count by it
through `technique_page.py`'s opt-in `split_field` (`qualify.split` and `index_card.split` in the prose; a qualifying value
the prose does not name is a build error). `bin/build-docs` prints a card's optional `meta_note`; every other card is
byte-identical. A coordinator probe scored only locks strictly inside the verified prefix; the hits on its last lock are
named in the test (`AT_VERIFIED_EDGE`) and are the whole difference.

**It must be at least the second layer (since 2026-11-28, yachi: 「要起碼食兩次TSS 整到右下一層層顏色咁先算係
hamburger」).** `hamburger-cover.ts`'s `withStackedOnly` adds `not_stacked` unless the three cells two rows under the
T's nub (the nub column and its two neighbours, the place harddrop's Repeat and Tetris boards draw the previous layer's
residue) are owned by ONE earlier T lock that was a full spin clearing one line and keeps exactly those three cells;
each hit carries `stacked_on` (that lock, or null). Which hits stand on a layer is the test's named `STACKED` list, and
the overview prints no split when no hit qualifies (`technique_page.py`, default-preserving for every other page).

**Overlaps, measured in the test:** 欄干's TSS (its T stood) and Cave TSS 接 TST (a mini) share no hit; 基本的なドネイト's TSS
rule fires on many of the same T's, and since `hamburger` joined its `OTHER_PAGES` those are this page's, so
基本的なドネイト's artefact moved in content and its tests were repinned. Adding `hamburger` to `technique-qualify.ts`
moved every artefact hashing it in its hash lines only (checked with `git diff`). No demo is built: every board but the
Tetris one has an odd cell count (a proof); the Tetris board is even but over the planner's limit. Named lists and their
sizes live in the two tests.

### 意外 T-spin（accidental TST）

A page with no source site (yachi, 2026-11-20: 「Add 中盤，accidental tsd tst」, with a phone recording of a TSD
then a TST): `pipeline/openers/accidental-technique.json` (held as a literal in `extract_accidental_shapes.py`, gated
by the shared `technique_transcription.py`), `technique-profile-accidental.ts` → `analysis/accidental-facts.json`
(`accidental.test.ts`), `technique-demos-accidental.ts` → `analysis/accidental-demos.json` (`accidental-demos.test.ts`),
and `docs/accidental.html` + `docs/accidental-demos.html` from `accidental_page.py` + `accidental_prose.json`, the
fifteenth card under 中盤手法. Every figure is read off the artefacts and tests, never typed here.

**The rule is yachi's, and the first reading was wrong.** The first version matched any mid-game TST (and any
stood-up TSD) that no other page names; yachi corrected it: 「係TSpin 完意外地有個tst 形，再加個屋頂就食得」, then
「打完一個T-spin,佢清行之前 TST 嗰四格係被蓋住嘅。清完之後,嗰四格啱啱變成一個露天嘅TST位。再加多一粒就即食tst」. So
there is ONE variant, `tst`, `window_basis: spin_rule` (no window): a full TST at lock j, inside the verified prefix;
the previous T-spin i of the round cleared at least one line; no T locks between them; j's four T cells, carried back
through every clear and garbage insertion between, sit on rows that stood right after i's clear (none is a new row),
were COVERED before it (a filled cell over them, a row i cleared, or i's own T) and empty right after it. That much
is yachi's statement; the rest was RELAXED on 2026-11-21, because yachi's own video pair failed the first reading
(every TST column open to the sky after i's clear, and the cell over the nub roofed by one piece placed after i: by
our frame read the cell over the TST's nub was filled before the TSD). Now ACCESS: at least one T column's top cell
is open to the sky right after i's clear; and ROOF: over every such column, the lowest filled cell above the T on the
board before j belongs to a piece placed after i, any number of roof pieces. No gap cap. Each hit's `rule` records
`prev_spin_lock`, `roof_locks` (sorted), the box (full width, display and `garbage_in_window` only) and `t_cells`.
**Then TIGHTENED the same day** (yachi on the relaxed hits: 「影片食完tst ,擺完頂就食得，唔洗點砌，啲examples 要砌好多，
唔算」; he chose the tight version on a decision card knowing it leaves the corpus with no hit): SLOT BUILT, every
filled non-T cell of the slot box (the T's rows and the row under them, its columns and one each side) on the board
before j maps back to a filled cell of the board right after i's clear, so between the two spins only roof is added.
The ablations drop one clause each (`no_next_t`, `no_exposed`, `no_access`, `no_new_roof`, `no_slot_built`); only
`no_slot_built` moves off zero, and its hits are the relaxed rule's, which `accidental.test.ts` names
(`SLOT_BUILT_AFTER`) and keeps exercised through a LOOSE profile (the detect with `no_slot_built`) so the qualify and
`other_page` tests still run on real hits. The page states that the corpus count is zero and the video is the example. (`technique-facts.ts` and
`technique-profile.ts`, hashed, still type the field `roof_lock`; nothing compiles them with tsc.)
`accidental.test.ts` re-derives the hits, their locks and every ablation count with a second implementation that
plays the board FORWARD from i with tagged cells (the profile maps backward through the row maps); the two disagreed
once, on a row i's own clear brought in, and the profile was fixed. Then `accidental-qualify.ts` excludes `in_opener`,
`other_page` (another technique page's window fires at the T), `opener_route` and `opener_spin`; the page is
`corpus_qualified_only`. No follow-up and no payoff: every hit's `followup` is `no_followup`.

**The recording is not committed.** The transcription records its sha256 and size; `snapshot_check` (an opt-in of the
shared gate) re-checks a local copy with `--html-dir` and is the only re-read. Its TSD (`video.tsd.spin`,
`prev_spin_of` the TST) and TST (`video.tst.spin`) are drawn as the pair the rule reads, and the gate checks the pair passes it. The recording is 1920×1080
landscape.

**Shared files it changed, each default-preserving for the others.** `technique-facts.ts` (`isRuleVariant`; a rule
variant may carry no payoff; `detect.match` gets the variant id and may return a `rule` record) and
`technique-profile.ts` are hashed, so every technique artefact (and `dpc-facts.json` / `secondpc-facts.json`'s
`emitter_md5`, `cutcopy-drills.json`'s input md5s) moved in its hash lines only. Also changed:
`technique_transcription.py` (`spin_rule` fires on no drawing, its window rule `spin_rule_window`, the grammar branch
and `snapshot_check`), `technique_page.py` (the thumbnail for a `spin_rule` hit, and an opt-in prose `source_line`
replacing the web-page credit), and `replay_labels.technique_matches` (a `spin_rule` label checks the spin and its
lines; the rest of the rule is the artefact's). Counts and named lists live in the two tests.

### C-Spin（TST 接 TSD）

harddrop's `C-Spin` page (pinned by revision like King Crimson's, so `check_wikitext_sources` re-reads it weekly), added
at yachi's request (2026-12-01, 「加埋cspin 落中盤」; the rule is the one the cspin-miss section already uses, 「C spin
好似係tst + tsd」): `pipeline/openers/cspin-technique.json` (held as a literal in `extract_cspin_shapes.py`),
`technique-profile-cspin.ts` → `analysis/cspin-facts.json` (`cspin.test.ts`), `technique-demos-cspin.ts` →
`analysis/cspin-demos.json` (`cspin-demos.test.ts`), and `docs/cspinmid.html` + `docs/cspinmid-demos.html` from
`cspin_page.py` + `cspin_prose.json`, the sixteenth card under 中盤手法. Every figure is read off the artefacts and
tests, never typed here.

**A full TST with the T stood up, then a full TSD into the two cells the TST leaves**, carried through the TST's
clear by the row map (the follow-up is data, as for BT砲 and King Crimson). The window is the agreement box of the
page's drawings. C-Spin is an opener first, so most hits are inside the opener window; the qualifier is the DEFAULT
one wrapped in `withMidGameOnly(withWholeShape(...))`, and every opener hit fails `in_opener`. No `QUALIFY_OPTIONS`
entry was added: `technique-qualify.ts` is hashed by every technique artefact, and the default key cells (the roof)
were judged enough. **What to know before reading the mid-game count**: most qualifying mid-game hits have garbage
inside the window (garbage reads filled, and only the roof cells are key cells), and the `no_roof` ablation equals
the headline; both are pinned in `cspin.test.ts` (`GARBAGE_IN_WINDOW`, `CONTROLS`). C-Spin is not in
基本的なドネイト's or 意外 T-spin's `OTHER_PAGES` (adding it would move both artefacts in content). No demo is built
(`cspin-demos.test.ts` re-derives each reason: the TST board needs more non-T pieces than two bags deal, the after
and TSD boards are not multiples of four). Named lists and their sizes live in the two tests.

### 用完整方塊砌出嚟先算 — the shared `qualify` hook of the other nine pages

STSD, STMB Cave, インペリアルクロス, ダブルダガー, BT砲, 千鳥格子, 階段のドネイト, 途中DT砲, King Crimson, Cave TSS 接 TST and ハンバーガー carry the same build rules as 社畜トレイン
and 欄干 (yachi, 2026-10-23: 「睇埋其他中盤」), through ONE module, `pipeline/sim/technique-qualify.ts`
(`techniqueQualifier`, `QUALIFY_OPTIONS`), gated by `pipeline/openers/technique-qualify.test.ts`. A hit qualifies iff each of
its variant's KEY cells is a cell of a complete piece and never garbage (`fragment`, `garbage_in_shape`), a piece the page
names as one is one piece (階段のドネイト's 「Zを縦置き」: `z_not_one_piece`), and no Perfect Clear lies within `DPC_LOCKS`
locks either side of the T (`dpc`); `ownership_unverified` as for the other two. The key cells default to the transcription's
`roof_cells` + `window_extra` (the pieces above the cleared rows, which every page draws as what it builds); STSD, STMB Cave,
千鳥格子's `uncut` and 階段のドネイト name theirs in `QUALIFY_OPTIONS`, each with its reading beside it. The cleared rows and
the stack under them are NOT required to be fresh: measured on 2026-10-23, fragments there are the ordinary old stack every
page draws grey, while the cells above the cleared rows were whole pieces in almost every hit — so requiring the whole window
fresh would have failed hits nobody would call accidental. No overlap rule was added: of the window relations the pages
name (BT砲 / 欄干, 千鳥格子 uncut / STMB Cave, 階段 / 社畜), BT砲 and uncut hold no corpus hit and the last is excluded on
社畜's side. The test pins each artefact's per-player tally and, where few fail, every failing hit by name; re-derives every
committed verdict from the digests; and turns each rule off to see it qualify exactly the hits failing only that rule, and
requires each rule live somewhere in the corpus. Every one of the nine pages is `corpus_qualified_only`; on 千鳥格子 the
精選 set is drawn from qualifying hits only. Which hits fail, and how many, is the test's, never this file's — only that
階段のドネイト is the page where most fail (its Z split by a clear, or garbage in its steps). Editing `technique-qualify.ts`
moves all nine pages' facts and demos hash lines (and `cutcopy-own.json` / `cutcopy-selfplay.json`'s `classifier_md5`); 社畜トレイン's and 欄干's artefacts do not hash it.

### 成個形狀 — the whole drawn shape, a rule every page adds (since 2026-10-25)

The window is the box every drawing agrees on, so it is small: STMB Cave's reads three rows and a one-deep dimple
passes it, and yachi read the hits as ordinary stacks (「人哋係睇特定形狀，你就求其話 TSpin 就算」). So every technique
page's `qualify` check is wrapped by `pipeline/sim/technique-wholeshape.ts` (`withWholeShape`), which adds
`not_whole_shape`: a hit qualifies only if ONE of the source's own drawings of the variant (its board and every
`agreement` / `drawings` entry that names a node of the same transcription) stands around the T cell for cell by
occupancy, colour ignored, in either hand. A drawing's region is its T, every enclosed empty component (empty under a
filled cell in the same column) that touches the T or reaches into the rows from one above the T to three under its
lowest cell, and a one-cell margin, clipped to the drawing (nothing under its bottom row is read). On the board a cell
under the floor is filled, above the top empty, past a wall no match. Drawings another site holds only by reference
are not read. The rule is one module, so editing it moves every technique facts and demos artefact's
`classifier_md5` (and `cutcopy-own.json` / `cutcopy-selfplay.json`'s); every test that re-derives verdicts wraps its
qualifier the same way and turns the rule off (`{ off: true }`) like the others. Which pages it bites on, and by how
much, is the tests' (the tallies and named lists), never this file's; on STSD, インペリアルクロス, 千鳥格子, 欄干's TSD,
階段のドネイト and 途中DT砲 it removes no qualifying hit, because their windows already hold the drawing. Mining every
verified full T-spin by the same regions (2026-10-25, scratch only) found no repeated mid-game shape that no page
draws: plain TSD slots, the donations, a ダブルダガー-like pair of slots, 欄干 and covered-well TSDs. The 建議 tagged items that cited STMB Cave and
ダブルダガー counts were rewritten against the new cells on the same pass, and the ones whose count went to zero deleted.

**STMB Cave and ダブルダガー read the row above the T more loosely (since 2026-12-09, yachi's choice on a decision card,
after Neon suggested it on the cFcBAIvuQjU video near-misses).** For those two pages only (`OPEN_ABOVE` in
`technique-wholeshape.ts`), a drawing's region drops the cells in the row directly above the T, outside the T's
columns, that the drawing leaves EMPTY: the stack there is free. Filled cells in that row (the roof) are still
required, and every other row is read as before. Every technique artefact moved in its hash lines; only those two
pages' qualifying hits moved, and the 建議 tagged items citing them were rewritten against the new cells. Counts are
the tests' (`technique-qualify.test.ts`), never this file's.
