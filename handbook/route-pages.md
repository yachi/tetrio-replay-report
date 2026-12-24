# Opener route pages

Moved out of CLAUDE.md on 2026-12-22 under the same heading.

## 定式路線頁（迷走砲、はちみつ砲、山岳積み2号、stick spin、ガムシロ積み（兩個版本）、SDPC Spin）— the opener route pages, quarantined like the replays

Six opener pages are transcribed and matched against the corpus — five from shiwehi.com, 迷走砲
(Stray Cannon, `meisou.php`), はちみつ砲 (Honey Cup, `honeycup.php`), 山岳積み2号 (Mountainous
Stacking 2, `mountainous2.php`), stick spin (SDパフェ, `stickspin.php`) and ガムシロ積み (Gamushiro
Stacking, `gamushiro.php`), and one from harddrop, SDPC Spin (`SDPC_Spin`, read as wikitext). **One implementation per rule, one profile
per opener**, because a rule kept in two implementations drifts (「Three backends」): the classifier
is `pipeline/sim/route-facts.ts`, the demo planner `pipeline/sim/route-demos.ts`, the transcription
gate `pipeline/openers/route_transcription.py`, the page renderer and audit `pipeline/route_page.py`,
and the shared test checks `pipeline/openers/route-facts-checks.ts` / `route-demo-checks.ts`. What
differs per opener is DATA: `route-profile-meisou.ts` / `route-profile-honeycup.ts` /
`route-profile-mountainous2.ts` / `route-profile-stickspin.ts` / `route-profile-gamushiro.ts` /
`route-profile-sdpcspin.ts` (the TS profile: nodes, locks, artefact strings, named lists, the demo
half), and `stray_cannon_page.py` / `honey_cup_page.py` / `mountainous2_page.py` / `stickspin_page.py`
/ `gamushiro_page.py` / `sdpcspin_page.py` (the page profile) with their prose JSON. The CLIs are `emit-route-facts.ts` /
`emit-route-demos.ts --opener <key>`; 迷走砲 keeps its original entry files as shims with their old
signatures, so its tests and commands did not change.

**The md5 inputs are scoped per opener.** `emitter_md5` / `planner_md5` / `classifier_md5` each hash
the shared module, `route-profile.ts`, that opener's own profile file and its entry file
(`hashFiles` in the profile). An edit to one opener's profile stales only that opener's artefacts;
an edit to shared code stales all of them, loudly, and the regeneration must then differ in those hash
lines ONLY — that is the check that a shared-code edit left the other opener's behaviour alone.
The generalisation was landed that way: every 迷走砲 artefact and page byte-identical except the
three hash lines — and 山岳積み2号 was added the same way, moving only the hash lines of the other
two openers' four artefacts and none of their pages. stick spin moved the other three openers' six
artefacts in their hash lines only (`emitter_md5`; `planner_md5` and `classifier_md5`) and none of
their pages, because it changed `route-facts.ts`, `route-profile.ts` and `route-demos.ts`.
ガムシロ積み changed no hashed file — one registration line in `route-openers.ts`, which no profile
hashes, and a Python-only cross-source route in `route_transcription.py` — so every other opener's
artefacts and pages are byte-identical, hash lines included. SDPC Spin changed no hashed file either:
one registration line in `route-openers.ts`, an additive wikitext reader and cross-source route in
`route_transcription.py`, and four default-preserving branches in `route_page.py` (both Python, which
no profile hashes). The five sibling transcription gates printed byte-identical output under the
edited and the pre-edit `route_transcription.py` (compared with `cmp`), and `bin/build-docs --check`
passed against the edited `route_page.py` before SDPC Spin was registered, so no sibling page moved.

**Adding or editing a route.** The catalogue node (`catalogue.nodes`, rule 2 in
`route_transcription.py`) is the hole-empty base: the check places a T in its `U` cells and compares
occupancy with `opener-fields.json`. That `U` is the empty hole. An illustration that draws a `U`
overlay, and a second colouring of the same occupancy, stay their own nodes. `pc_lines` is the height
of the drawn body; `total_lines` is that height plus every earlier spin along the list's base chain
(the extractors' `lines:` check, which `route_page.pc_lines_of` reads for the demo end). An opening
TSD contributes 2, so a body of 2 is a total of 4 and a body of 4 is a total of 6. The classifier's
height is `ROWS = 8` (`match.ts`, the same constant in `route_transcription.py`). A board with more
than 8 non-empty rows carries an `unmatchable` reason. `matchAgainst` skips a taller board, and
the grammar rejects a taller board that has no such reason. The facts artefact stores `routes_md5` of the whole routes
JSON, so a metadata field such as `total_lines` moves that hash, and 意外 T-spin and 基本的なドネイト
hash the route facts artefacts (`ROUTE_ARTEFACTS`). An edit to `route-facts.ts` itself is in every
route profile's `hashFiles.classifier` and in each technique profile that lists the file, Double
Dagger among them, and in the DPC and Second PC facts that share the technique digest. `bin/emit-corpus`
rebuilds that corpus tier, which the daily schedule runs in full; follow it with
`bin/verify-repo --check`. The hash-line check in the paragraph above is the sibling openers' pages.

### 迷走砲

shiwehi.com's 迷走砲 page draws a tree: bag 1, five bag-2 branches, and the bag-3 Perfect Clear
and T-spin patterns under each. These pages match every corpus round against that tree and say how
deep it got. **Simulator output, quarantined exactly like 重播**: which bag-2 and bag-3 shape was
built comes from one engine, so the artefact says `report_eligible: false` and no page carries a
claim id, a ✓ or a `data-claim`. Counts only, always 「N / M」 with the denominator; the source
page's own percentages appear only inside quoted source text.

| piece | where |
|---|---|
| route transcription | `pipeline/openers/meisou-routes.json`, hand-checked and held as a literal in `pipeline/openers/extract_meisou_routes.py`, which gates it (grammar, `bag1.z_hold` against harddrop's `stray_cannon` field, parent/child consistency, distinctness, the named source discrepancies). The page HTML is never committed — CI cannot fetch it — so provenance carries the fetch date, a hash of the fetched markdown and the site's terms (non-commercial use allowed with a URL credit; the source link in every page header is that credit) |
| artefact | `pipeline/sim/emit-stray-cannon-facts.ts` → `analysis/stray-cannon-facts.json`, corpus-wide like `rate-records.json`; it records md5s of every session's replays, the routes file and itself, so it goes stale loudly |
| test | `pipeline/openers/stray-cannon.test.ts` — byte rebuild, the `matched_at_6` flag against each (session, player)'s `opener-facts.json` `stray_cannon.exact`, the named lists, and the emitter's mutants |
| pages | `pipeline/stray_cannon_page.py` + `stray_cannon_page.js` + `stray_cannon_prose.json` → `docs/stray-cannon.html` (every node, every count, the case index; no player) and one replay page per bag-2 node, `docs/stray-cannon-<node>.html`. Rendered by `bin/build-docs`, so `--check` byte-compares them and a `docs/stray-cannon*.html` nothing renders is drift. No name ends in `-replay.html`, which `bin/build-docs` owns |
| audit | reuses `replay_page.audit_quarantine` / `audit_player` (one copy of each rule), plus completeness: every route node appears with a count or a reason it has none, every case is embedded once and indexed once; `--selftest` plants the corruptions |

The named lists in the test are `Z_HOLD_BAG1`, `Z_PLACED_ELSEWHERE_BAG1`, `Z_LEFT_BAG1`,
`I_EARLY_CASES`, `TST_DONATE_CASES`, `PC_OFF_PAGE`, `MULTI_COLOUR_RESOLVED_BY_BRANCH`, and the
measured-empty `BAG2_HANDEDNESS_MISMATCH`, `COLOUR_DISAGREE` and `PC_GARBAGE_IN_WINDOW`. Each is a
named exception list, not a bound, following `DT_ORDER_IN_OPENER`: a new entry is a red build to
investigate. Their sizes are read off the test, never typed here.

Four rules the code depends on, each of which an obvious simplification would break:

* **Bag 1 tries the placed variants first.** The 7-lock boards (`z_right`, then `z_left`, as drawn
  or mirrored) are compared before the 6-lock `z_hold` field, because most rounds that match
  z_right at 7 locks also matched the 6-lock field. Trying z_hold first swallows them.
* **「Matched at 6 locks」 is a FLAG, not a node.** It is what the 六個具名定式 table's Stray Cannon
  column counts, and the test compares it with that column per (session, player). A 6-lock match
  says nothing about whether Z was held, which is why this page's bag-1 total and that table's
  differ, and the overview says so.
* **A hold is asserted only where the predicate tests one.** After a 6-lock-only match the emitter
  reads the piece placed 7th and compares it with the mirror-aware bag-1 Z (S when mirrored). Not Z
  → `bag1.z_hold`; Z → the outcome `bag1.z_placed_elsewhere`. The first version called every
  6-lock-only round a hold and never tested it; re-reading those rounds' placement order showed
  some of them placed Z 7th. That is 冇第二份's sixth instance (prose saying more than the spec
  proves), and the page audit enforces it: 「hold」 may appear only in the z_hold row and the bag-1
  sentence.
* **Bag-3 PC detection does not wait for a bag-2 match**, and is scoped to the matched branch's
  patterns before it throws on an ambiguous colour match. A PC under an unmatched bag 2 is recorded
  under `bag1.<node>.other`; gating it on bag 2 drops a real off-page PC from `PC_OFF_PAGE`, and an
  unscoped throw fails on the round in `MULTI_COLOUR_RESOLVED_BY_BRANCH`. A case's `match` is the
  replay-facts POSITION, never a filename-sort index.

A mirrored round is read with J↔L and S↔Z swapped before the page's bag-2 condition is tested.
Upper-case `Z` read as the bag-1 Z, and the derived bag-1 `z_left` board (the page draws it only
inside its bag-2 board), are this repo's readings, and the pages say so.

#### 示範重播 — a constructed replay for every drawn node, and why it is not corpus data

Beside the corpus cases, every route node that has a drawn board gets a **constructed** demo: from
an empty board, one piece at a time, from a queue and key inputs WE choose, through bag 1 → bag 2
(→ the TST) → bag 3, ending on the page's drawing. Nobody played these games, so they are quarantined
harder than the corpus pages: the artefact says `report_eligible: false` and `constructed: true`, the
page's player is labelled 示範, no figure from them enters any count, and nothing carries a claim id,
a ✓ or a `data-claim`.

| piece | where |
|---|---|
| planner | `pipeline/sim/route-demos.ts` (`stray-cannon-demos.ts` is 迷走砲's shim) — per bag, a DFS over placement orders; per piece, a BFS over the ENGINE's own moves (its `rotateCW/CCW/180` through SRS+ kicks on a scratch engine, lateral steps, one-row falls copied from `#__internal_fall`), keyed by the engine's `lastSpin` because a sideways step keeps it and a fall clears it |
| emitter | `pipeline/sim/emit-stray-cannon-demos.ts` → `analysis/stray-cannon-demos.json` (argv and file IO only); md5s of the routes file, the planner, `emit-replay.ts` and the classifier, so it goes stale loudly |
| test | `pipeline/openers/stray-cannon-demos.test.ts` — byte rebuild; every demo re-run through `instrumentEngine` to its committed locks; the corpus `classify()` reaching the node; board equality against the drawing; spins; whole 7-bags; prefix sharing; completeness; planner and data mutants, and two measured controls |
| page | `docs/stray-cannon-demos.html`, from `stray_cannon_page.render_demo_page`; every node block on the overview and node pages links to it (or says there is no demo). The page re-checks each EMBEDDED demo's end state with its own decoder (`replay_section.decode_boards`), a second implementation that runs in the bun-less `docs` job |

Five rules the code depends on:

* **The engine is the arbiter; the planner only proposes.** `build()` replays the whole input script
  on a fresh engine through `instrumentEngine` (factored out of `emit-replay.ts`'s `runPlayer`, so a
  demo lock and a corpus lock are recorded by the same hooks) and throws unless every lock lands on
  the planned cells with the planned spin and lines. A planner bug cannot reach the artefact.
* **The row map is `composite()`'s inverse and lives beside it** (`initialRowmap` / `advanceRowmap`
  in `emit-stray-cannon-facts.ts`). A bag-3 drawing is a kept-rows composite, so a piece is placeable
  only while every row it is drawn on is still on the board; without the map the split-piece
  patterns cannot be built at all (the `noRowMap` mutant).
* **A drawn `U` is the slot the T goes into, and the demo fires it.** On a bag-2 board and the two
  mid-route drawings (TST 捐窿, STSD) the T is the bag's LAST piece and the board just before it is
  the drawing; in a PC pattern the T goes wherever the order allows and the last lock is the Perfect
  Clear.
* **The shared player takes one board or two.** `replay_player.js` sizes its per-player state by
  `players.length`, and a payload whose `verified_to` is null (a demo: no recorded game, so no prefix
  to verify) draws no boundary band and no checked/unchecked state; `replay_section.player_box(…,
  bands=False)` emits no band and no legend for it. Two-player output is byte-identical.
* **「hold」 only where an input holds.** Only `bag1.z_hold` presses hold (its Z, held on arrival
  just before J). The demo page may say the word only inside that demo's own `scp-hold` span, and
  only while its locks carry a `held` flag; the overview's existing rule is unchanged.

The named lists are `DEMO_UNBUILT` (a drawn node with no demo, and the planner's own measured reason
— a placeholder template, a T that cannot reach its drawn slot from spawn when it must go last, and a
pattern whose pieces wait on each other's row clears in a cycle), `DEMO_SPIN_LINES` (the U line counts
the drawing does not fix), `DEMO_SPIN_EXCEPTIONS` (a plain `t` the engine credits as a spin; measured
empty) and `DEMO_PIECE_READINGS`. Their sizes are read off the test, never typed here.

**Two measured controls, not mutants, and the reason is the finding.** `ignoreConditions` changes
which queue is dealt and every check still passes: in every drawing the page's order conditions
(%J>%O, %O>%S, %S>%O, the bag-1 %J>%Z) are what gravity already requires, so the conditions are
entailed by the boards. `no180` changes paths and breaks nothing: no demo needs a 180. Either one
failing a check later means it has become a mutant.

**The page colours two PC patterns inconsistently** (`2.ideal.pc#16`, `2.i_early.pc#11`): one
piece's cells are drawn in another piece's colour across cleared rows. `extract_meisou_routes` rule 7
(every letter is whole pieces of that letter in the kept-rows frame) now finds exactly these two and
they are named in `known_discrepancies`; `PIECE_READINGS` in the planner is the ONE table that reads
them as the piece they must be, and the demo artefact carries it to the page. **The corpus classifier
does not apply it, on measurement**: the `2.ideal.other` off-page PCs share those patterns'
occupancy, but none of them matches either drawing under the reading by colour, so colour-matching as
drawn files nothing wrongly.

### はちみつ砲

The same deliverable for `honeycup.php`: `pipeline/openers/honeycup-routes.json` (gated by
`extract_honeycup_routes.py` through the shared gate), `analysis/honey-cup-facts.json`
(`honey-cup.test.ts`), `analysis/honey-cup-demos.json` (`honey-cup-demos.test.ts`), and
`docs/honey-cup.html` plus `honey-cup-bag1-only.html`, `honey-cup-ideal.html`,
`honey-cup-compromise.html` and `honey-cup-demos.html`, rendered by `bin/build-docs` from its
`ROUTE_SITES` list and linked as the second card under 定式路線 on the index. Counts are read off the
artefacts and tests, never typed here or in `honey_cup_prose.json`.

What this page needs that 迷走砲 did not, each a generic rule a profile switches on:

* **Bag 1 reuses the hold split with J for Z.** The 7-lock board `bag1.j_right` (harddrop's Honey
  Cup field) first; only if it misses, the 6-lock field, split by the piece placed 7th against the
  mirror-aware J (L when mirrored). The page's right-hand bag-1 board is the left one mirrored
  (`bag1.l_hold`, `mirror_of`), so it is one node, never a second branch. **The FLAG is
  `matched_harddrop`** — the 7-lock board by occupancy — and `honey-cup.test.ts` compares it with the
  六個具名定式 Honey Cup column (`opener-facts.json` `honey_cup.exact`) per (session, player). So this
  page's bag-1 total is that column plus the 6-lock-only rounds, and the overview says so. **Both
  players mirror Honey Cup**, unlike 迷走砲; `MIRRORED_BAG1` pins it per player.
* **Group scoping.** The five 理想形 forms (`2.ideal#1..#5`, `group: "2.ideal"`) share one occupancy
  and one PC list (`parent: "2.ideal"`), so COLOUR decides which form a round built, and a bag-3
  pattern is scoped by the matched form's group. One node page (`honey-cup-ideal.html`) holds the
  whole group. `MULTI_COLOUR_RESOLVED_BY_GROUP` is measured empty.
* **Bag 2 strips garbage, for this opener only** (`bag2Garbage: 'strip'`). Garbage lands under the
  13-piece board in a large share of rounds, and boards compare bottom-aligned, so complete garbage
  rows are stripped from the bottom before matching and the count travels in the case
  (`garbage_rows_stripped`, named in `BAG2_GARBAGE_STRIPPED`). A bag-2 OPPORTUNITY here is therefore
  "inside the verified prefix, no line cleared by the player before the sample", and the artefact's
  `caveat` / `rules` say so. 迷走砲 stays on `'refuse'`, which is why its artefact did not move.
* **A missed bag 2 is EXPLAINED, never matched** (`bag2Explain`). For a bag-1 round with no bag-2
  match, the board before its TST is compared by occupancy with every bag-2 board:
  `BAG2_NONE_TST_BEFORE_COMPLETE` (a strict subset — the TST came first), `BAG2_NONE_EXTRA_PIECE`
  (the board plus four cells) and `BAG2_NONE_MOVED_PIECE` (one piece's four cells elsewhere). The
  route is not relaxed; the bag-1-only page shows the reason beside each case.
* **The compromise form's condition is illustrative.** The page writes 「%L・%Z>%J・%Oの場合など」 —
  an example. It is evaluated and recorded (`condition_met`, the `CONDITIONS` table) but never
  presented as the reason a form was built, and the transcription marks it `illustrative: true`,
  which the page renders as 「係例子，唔係揀形嘅條件」.
* **The PC lists hidden in the page's HTML comments are provenance, never nodes** (Heart, and the
  compromise PCs): hand-copied from one raw-HTML fetch, outside the snapshot hash. A PC on no drawn
  pattern goes to `PC_OFF_PAGE` even when one of those hidden boards would match it.

**The demos needed the hold box to carry across bags, and the rule is one swap scheme.**
`bag1.j_hold` holds J (it arrives after L: the page's 遅いほうはホールド), and the hold box can never
be emptied again, so the planner (`route-demos.ts`) now plans a bag that STARTS with the box full:
the held piece comes out at its slot in the placement order, swapped for the piece the bag places
LAST (the T into the TST slot, which therefore arrives at that slot), and that T comes out when the
next bag's first piece arrives; in a Perfect Clear bag that piece is the pattern's unused one and
stays held, which the test asserts. Three more profile hooks: `spin_board` (this page draws its
bag-2 boards with the TST slot empty and the T on a separate board, whose U cells the demo fires
into and the test checks), `spinLetter` (the PC patterns draw the TSD's T as a plain `t`; only
pc#1-#10 have `t_in_tsd_slot`, which the page's own sentence gets wrong — a named discrepancy), and
`chainVia` (the PC patterns hang under the shared after-TST illustration; their demos run through
`2.ideal#1`). 迷走砲 uses none of them, and its demos artefact moved in its hash lines only.

`DEMO_UNBUILT` names the illustrations, the mirror, the STMB template's placeholders, the REN board's
B cells, and `2.compromise.roof.after`, which the planner measures as unbuildable (the page draws it
after its TSD cleared the two rows under it). The demo test's `ignoreConditions` is a **mutant here,
not a control** — the reverse of 迷走砲: dropping the bag-1 order deals J before L, so the held J
would be the earlier one, against the page's rule. `no180` stays a control.

### 山岳積み2号

The same deliverable for `mountainous2.php`: `pipeline/openers/mountainous2-routes.json` (gated by
`extract_mountainous2_routes.py` through the shared gate), `analysis/mountainous2-facts.json`
(`mountainous2.test.ts`), `analysis/mountainous2-demos.json` (`mountainous2-demos.test.ts`), and
`docs/mountainous2.html` plus `mountainous2-bag1-only.html`, `mountainous2-ideal.html`,
`mountainous2-normal.html`, `mountainous2-compromise.html` and `mountainous2-demos.html`, rendered by
`bin/build-docs` from `ROUTE_SITES` and linked as the third card under 定式路線. It is the page for
yachi's most-played named opener (the 六個具名定式 MS2 column). Counts are read off the artefacts and
tests, never typed here or in `mountainous2_prose.json`.

**Its snapshot is the page's RAW HTML, and that hash is not comparable with the other two.** curl
works here (with TLS verification on and a CA bundle adding the Let's Encrypt YE2 intermediate the
server omits), so the transcription is checked against the HTML byte for byte, while 迷走砲 and
はちみつ砲 hashed a markdown rendering. Board rows are read off the raw lines; sentences are compared
against the page with its tags dropped. Any byte of the page moves the hash, so a moved hash means
「read the board diff」, which `--html-dir` prints.

What this page needs that the other two did not:

* **The harddrop field is the 6-lock board, and the page never draws it.** The page draws bag 1 with
  the L stood on end (`bag1.l_top`, 7 locks); harddrop's Mountainous Stacking 2 field is that board
  with the L held, so `bag1.l_hold` is DERIVED (`bag1.l_top` less its four `l` cells, checked) and
  carries no source label. The hold split is はちみつ砲's with L for J. **The FLAG `matched_harddrop`
  is the 6-LOCK match** — the reverse of Honey Cup's — compared per (session, player) with
  `opener-facts.json` `mountainous_2.exact`; the page's bag-1 total is that column plus the rounds
  that match only at 7 locks (the L landed inside the first six). Upper-case `L` has no legend on the
  page and is read as the held bag-1 L; the gate checks every board drawing it sits on exactly the
  6-lock board. Both players mirror it (`MIRRORED_BAG1`).
* **Three Perfect Clear kinds** (`pcKinds` in the TS profile): a 4-line PC in bag 2 with no spin
  before it (`2.pc4`, on the L-held board, scoped to `bag1.l_hold`), the 8-line PC after the TST, and
  a 14-line 5巡パフェ whose frame starts after the last TSD (scoped to `2.compromise`, because the
  bag-4 boards between are 9 rows and unmatchable). A list carries its own `pc_lines` /
  `total_lines` in the transcription, and `route_page.pc_lines_of` reads them for the demo end check,
  which now tests a list BEFORE the bag-2 rule (a bag-2 list is a PC, not a TST board); the page
  selftest plants the profile's single count back and must see the 4- and 14-line demos fail.
* **A held piece comes out at the next piece DEALT, which is not always the next bag's.** In the
  4-line PCs the bag's unused pieces follow its last placement, so the piece swapped into the hold
  comes out when the first unused one arrives, and that one stays held. The planner's `out@next`
  token is unchanged (it is in はちみつ砲's artefact bytes); `route_page` words it with the prose
  key `hold_out_next_unused` whenever the bag has unused pieces, which only this opener does.
* **Boards past bag 2 are matched mid-round** (snapshots up to the bag-4 board); the 9-row ones are
  `unmatchable` with the reason saying 「non-empty rows」.
* **The TSD's T is the `t` in the slot, not the flat T shape.** `spinLetter` counts a `t` only when
  its cells are exactly the empty slot in the bottom two rows of the pattern's base board, which the
  demo test pins as `TSD_T_PATTERNS`; the patterns that do not are the two `no_tsd` discrepancies.
* **Cycle diagrams are `cycle_fragment` nodes, never boards.** Six 4- and 3-wide diagrams; the
  first of each set is checked against the board it is drawn from. A fragment's `c` means 「not one
  of these pieces」, so a `c` over an EMPTY board cell is the page's convention (all four O/S/Z
  cycles draw it in their corners) — the first transcription filed one as a drawing slip and the
  independent audit showed it was not, so it is no discrepancy.
* **Readings are marked, not smoothed.** 「%S%O」 and 「%O%S」 are read as ORDERS (as sets the two
  triggers would be one), the 通常形 trigger as two early pairs (it is a group condition, not tallied
  in `CONDITIONS`), the bag-1 condition is `illustrative`, and calling the second pair of 5巡パフェ
  boards bag 4 is ours (`heading_note`: the page gives them no heading). A `label_jp` is page text or
  a heading path, never an invented caption; the after-the-spin boards and the derived board have
  none.

The named lists are `L_HOLD_BAG1`, `L_PLACED_ELSEWHERE_BAG1`, `BAG2_GARBAGE_STRIPPED`,
`BAG2_NONE_TST_BEFORE_COMPLETE` / `_EXTRA_PIECE` / `_MOVED_PIECE`, `PC_OFF_PAGE`, and the
measured-empty `BAG2_HANDEDNESS_MISMATCH`, `COLOUR_DISAGREE`, `PC_GARBAGE_IN_WINDOW` and
`MULTI_COLOUR_RESOLVED_BY_GROUP`; demos `DEMO_UNBUILT` (the mirror, the after-the-spin illustrations,
and the planner's measured failure on one PC pattern), `DEMO_SPIN_LINES`, `DEMO_SPIN_EXCEPTIONS`,
`DEMO_PIECE_READINGS`. Sizes are read off the tests. **`ignoreConditions` is a control here**, as for
迷走砲 and unlike はちみつ砲: every order the page states is already forced by its boards; `no180` is
a control too. One wording leftover is deliberate: the off-page reason string says 「garbage between
the TST and the PC」 even for a 14-line PC, because that string is part of the other two openers'
artefact bytes.

### stick spin（SDパフェ）

The same deliverable for `stickspin.php` (「2022-08-06更新」): `pipeline/openers/stickspin-routes.json`
(gated by `extract_stickspin_routes.py` through the shared gate), `analysis/stickspin-facts.json`
(`stickspin.test.ts`), `analysis/stickspin-demos.json` (`stickspin-demos.test.ts`), and
`docs/stickspin.html` plus `stickspin-sd.html`, `stickspin-bag1-only.html` and `stickspin-demos.html`, rendered by
`bin/build-docs` from `ROUTE_SITES` and linked as the fourth card under 定式路線. Its snapshot is raw
HTML, fetched the way 山岳積み2号's was (YE2 intermediate, TLS verification on). It is the page for
the Double-first opener yachi repeats from 2026-09-17 on (see 「C-Spin 同 DT 砲」). Counts are read off
the artefacts and tests, never typed here or in `stickspin_prose.json`.

**Nearly every corpus case stops at bag 1, and that is the page's main measurement.** The bag-2 boards
are compared (they have opportunities) and through twenty-eight sessions none matched; the reasons are
per round in the artefact's lists and the test's `STOPS_AT_BAG1`, so the page set had no per-branch node
page (the shared renderer refuses a node page with no case). **2026-11-27 ends that absolute with one
round**: yachi's m1r10 matches `2.sd` at lock 12, verified, and nothing past it matches. It is named in
`REACHED_BAG2` rather than absorbed, and `node_pages` now holds `sd` (`stickspin-sd.html`) beside
`bag1-only`. That a yachi round reaches stick spin's own bag 2 is new; his usual bag 2 is SDPC Spin's
`2.tsd`, a few cells off `2.sd` (`BAG2_NONE_NEAR`).

What this page needs that the other three did not:

* **No harddrop field, so no flag — and the cross-check that replaces it.** `wiki-openers.json`
  draws no stick spin board and adding one would re-emit every session's `opener-facts.json`, so
  the transcription's cross-source is Ivan's opener database instead (`opener-fields.json`, the
  "Single Double PC … / Stickspin …" entry, whose four fields are `bag1.fire` and `bag1.pc` with the
  T placed, as drawn and mirrored): `route_transcription.py`'s spec takes `harddrop=None` and a
  `catalogue` route, and a spec with neither fails. On the corpus side the profile has no
  `bag1.flag` and no `lockPieceField`, the page profile `flag_field=None`, and `stickspin.test.ts`
  checks the ordering metric instead, both ways: every Double-first round (`opener-facts.json`
  `ordering.per_round` `dt_order`) is a stick-spin bag-1 case or named in `DT_NOT_STICKSPIN` with a
  reason the test verifies (`dt_cannon` against the first-bag metric, `both_orders` against
  `cspin_order`, `jl_split` against the board at 6 locks), the positives are pinned per player in
  `DT_AND_STICKSPIN`, and every stick-spin case with a complete window that is not Double-first is
  named in `STICKSPIN_NOT_DT` with no Triple in its window. The probe that motivated the page matched
  by shape alone; the colour check is what moves the J/L-split rounds into the exception list.
* **A bag-1 spin step** (`bag1.spin` in the TS profile). Bag 1 is six pieces (`bag1.left`) and then
  the T into a T-spin Single, stood up (`bag1.fire`, 火力派生) or laid flat (`bag1.pc`, パフェ派生);
  both children draw the T as `U`, so the step reads the 7th lock's own cells (exactly one child's U
  cells, mirror-aware, a full spin clearing one line). That clear is the route's own, so it does not
  stop the bag-2 sample (`spinClearStops` is the mutant). `bag1.left` keeps the rounds whose 7th lock
  is no drawn TSS; the off-page spins are `BAG1_SPIN_OFF_PAGE`. The three bag-1 nodes partition the
  bag-1 cases, which is what the overview's total is checked against in place of the flag split.
* **A fourth bag-2 explanation, `near`** (`bag2Explain: { nearCells: 8 }`): after subset, extra piece
  and moved piece, the nearest bag-2 board(s) within eight cells, with the missing and extra letters
  — measured, never a match, and never a relaxation of the route. yachi's bag 2 is this kind against
  `2.sd` (`BAG2_NONE_NEAR`) — because it is SDPC Spin's bag 2, which that page explains as a match
  (see ### SDPC Spin); the rest are `BAG2_NONE_UNEXPLAINED`. The other openers keep
  `bag2Explain: true`, so their artefacts did not move. The explanation reads the oracle board even
  past the verified prefix, as the shared code already did (10-09 m2r3, verified only to its TSS, still
  gets a near entry) — left alone so the other artefacts stay byte-identical, and an open item.
* **The denominator is every player with an opportunity, not every player with a case.** The shared
  `assemble` used to build its per-player tally from the cases, so pinglamb — bag-1 opportunities,
  no case — vanished and `bag1.left` read yachi's denominator alone. Found on this page because it is
  the first where a player has no case; the other three artefacts moved in `emitter_md5` only.
* **Colour-drawn after-the-spin boards and muted upper case.** The source draws its cleared rows in
  muted upper-case letters (no legend; the gate checks every upper-case row is a row the spin
  clears) and its after-the-TSS boards in colour with `U` for the T's surviving cells, so rule 7
  (whole pieces) skips `after_of` boards and the page-specific check compares each, letter for
  letter, against the board before it cleared. The page renders the upper case through `cell_classes`
  in its own CSS only.
* **Demo end states the renderer had no branch for**, in both implementations (`route-demo-checks.ts`
  and `route_page._demo_end`): a bag-1 board drawn with `U` ends on its named spin, and a board past
  bag 2 drawn with a separate `spin_board` (the TST / Imperial Cross / STMB Cave fallbacks) is the
  board before the last lock, the last lock its spin. The page selftest clears that lock's spin flag
  on three demos (`demo_spin_last`) and must see each fail. Its PC lists carry `total_lines` 8, which
  equals the profile's count, so the shared 「lists checked at the profile's count」 mutant is skipped
  as equivalent for them rather than counted.
* **No hold anywhere** (`hold_node=None`). The page's no-hold conditions (O before Z, J before L) are
  read as orders and checked against `bag1.left` by support; no input holds, and 「hold」 may appear
  only in the bag-1 sentence that reports them.
* **`t_flat_shape`, not `t_in_tsd_slot`.** This page's PC body is framed after the TSD, so a PC
  pattern's `t` is never the TSD's T; the flag is the flat ttt-over-t shape anywhere on the board
  (the independent audit found it true with the t on the surface), named for what it tests and
  defined in the routes JSON's `slot_flags`. Nothing downstream reads it.

The named lists are `BAG1_SPIN_OFF_PAGE`, `BAG2_NONE_NEAR`, `BAG2_NONE_UNEXPLAINED`,
`COLOUR_DISAGREE`, `DT_NOT_STICKSPIN`, `STICKSPIN_NOT_DT`, and the measured-empty
`BAG2_GARBAGE_STRIPPED`, `BAG2_NONE_TSD_BEFORE_COMPLETE` / `_EXTRA_PIECE` / `_MOVED_PIECE`,
`PC_OFF_PAGE`, `BAG2_HANDEDNESS_MISMATCH`, `MULTI_COLOUR_RESOLVED_BY_BRANCH` and
`PC_GARBAGE_IN_WINDOW`; demos `DEMO_UNBUILT` (the mirror and the illustrations ~~, and the planner's
measured failures on two SDパフェ patterns whose T stands under an S that only becomes whole after
it~~), `DEMO_PIECE_READINGS` (the もっちパフェ pattern drawn with one L cell in J's colour),
`DEMO_SPIN_LINES` and `DEMO_SPIN_EXCEPTIONS`. Sizes are read off the tests. `ignoreConditions` and
`no180` are controls here, as for 迷走砲 and 山岳積み2号; `noSpinCheck` is equivalent.

**Those two SDパフェ patterns (`2.sd.pc#7`, `2.sd.pc#16`) are built since 2026-10-28, through a spin
reading and not an order reading.** Their T stands upright in the column-6 well under bag 2's J, and
on the board before it every arrival `reach()` finds at the drawn cells is a rotation the engine
credits as a full T-spin Single (no plain or mini arrival); a PC bag already lets the T go anywhere,
so no order rule can help (a 2026-10-28 hand probe found no set of pieces placed after a plain T that
builds either). The profile's `spinLetter` (`PC_T_TSS` in `route-profile-stickspin.ts`) reads their
drawn `t` as the bag's spin slot, one line, so the chain is TSS TSD TSS PC. What establishes that no
plain order builds them is `stickspin-demos.test.ts`'s mutant removing the reading: the planner then
searches every order of the PC bag and exactly those nodes go back to unbuilt with its reasons. The
test also measures, on each committed board, that the two named `t`'s have no plain arrival (the
other PC patterns' plain arrival is entailed by the shared check), and mutates the reading under the
committed demos, which the shared spin-slot check catches by name. No shared file changed; the two stick spin
artefacts moved, and 基本的なドネイト's two only in the md5 lines that hash `stickspin-facts.json`.

**影片實戰例子 (2026-12-23).** `pipeline/openers/stickspin-video.json` is yachi's 8-second Puyo Puyo
Tetris phone clip read into the shared `route_video.py` file format: the board before the bag-1 T
(`spin_node` `bag1.pc`; the clip's L and J are the page's J and L, same cells), the TSS
(`spin.kind: tss`, leaving `bag1.pc.after`, whose `U` cells count as filled), then every lock to a
6-line PC: a bag-2 TSS (`spin: tss`) and a vertical I Tetris. That bag 2 is none of the page's
drawings, so it is checked by rule only, and the section says so. Cells were read by sampling each
cell's colour on every frame, then checked by eye against stills. `route_video.py` took the TSS route
by generalising, not forking: the first spin is `tst` (山岳積み2号, unchanged) or `spin`; the ranking
and sampled-rate parts run only when the file names `bag1_cells`; every 山岳積み2号 page rendered
byte-identical after the change.

**The video route's odds and every route of its kind are counted EXACTLY, not sampled (2026-12-23, yachi:
「機會率，同埋類似嘅所有可能性，同所有 animation replay」).** The board the video's TSS leaves holds 18 cells, so a
5-row PC takes eight more pieces, which with hold use at most nine dealt: bag 2 (5040) times bag 3's first two (42)
is 211680 streams, few enough to decide every one. `pipeline/sim/route-pc-rs/src/bin/route6.rs` (a second binary in
the crate, so it shares the locked deps and leaves `main.rs` alone) runs `groups::single`'s memoised label DFS with a
TSS where that has a TSD, memoised on (board, hold, remaining deal) so one memo serves every stream; it reports `pc`,
`tss`, `route` (TSS and Tetris) and every (first TSS's T cells + rows cleared before it, first Tetris column) group
with its stream count and one worked play, replayed in Rust, plus every first-TSS place on its own (`tss_groups`, Tetris or not, each with a worked play). Result: pc 211160, tss 109064, route 27720 of 211680; 2 route groups, 16 TSS places (read them off the artefact, not here). `emit-route6.py` wraps it into
`analysis/stickspin-video-routes.json` with the md5 of `route6.rs`, `Cargo.lock` and `Cargo.toml`. It was run on 4
local cores (~40 min) because the research CI group was held by a 2000-deal run that day; it is deterministic, so a
re-run must reproduce it byte for byte. The page (`video_exact` in the profile, `route_video.exact_lines`) refuses a
stale or wrong-board artefact, replays every worked play again in Python by its own rules (hold, `lock`, three T corners
filled, the group's label, the empty end; full-vs-mini is the engine's, because TETR.IO upgrades a mini by its last
kick, which one TSS place's example needs), finds the video's own group by replaying the video (exactly one), and draws a
step player per group. `python3 -m pipeline.route_video --selftest` (verify.yml) plants the corruptions. The player's
JS is a sibling of ネッシー砲's route player on the unmerged `claude/project-thread-s8497r` branch; fold the two into
one when both are on main.

### ガムシロ積み

The same deliverable for `gamushiro.php` (「2024-08-01更新」): `pipeline/openers/gamushiro-routes.json`
(gated by `extract_gamushiro_routes.py` through the shared gate), `analysis/gamushiro-facts.json`
(`gamushiro.test.ts`), `analysis/gamushiro-demos.json` (`gamushiro-demos.test.ts`), and
`docs/gamushiro.html` plus `gamushiro-bag1-only.html` and `gamushiro-demos.html`, rendered by
`bin/build-docs` from `ROUTE_SITES` and linked as the fifth card under 定式路線. Its snapshot is raw
HTML, fetched the way 山岳積み2号's was (YE2 intermediate, TLS verification on). Counts are read off the
artefacts and tests, never typed here or in `gamushiro_prose.json`.

**It is a REFERENCE opener, and the pages say so before anything else.** The corpus barely plays it
(the bag-1 total is rendered on the overview from the artefact, and the one case is pinned by name in
the test), so it is not here for the two players. It is here because shiwehi.com's
`strongertemplate.php` (「強い人はどんな開幕テンプレを使っているのか(2024年)」, 2024-08-21 版, surveying
July 2024 streams) names it the most-used opener of the winner of the 2024-07-28 Tetris Block Party
PPT2 GRAND MASTERS tournament. The overview quotes that page's own two counts and its OWN caveat
about the sample (little data; the tournament-only games split about evenly with はちみつ砲; most games
against a player who plays ガムシロ積み almost exclusively) and nothing beyond it. Those are the only
typed figures in the prose, and they are the source's; the page's provenance (URL, dates, sha256,
size, the counts as printed) sits in the routes JSON's `source.why_this_opener`, hand-read and gated
by nothing — re-read it if a sentence about it changes.

**The cross-source is a second DRAWING, not a field or a catalogue entry.** harddrop's transcription
(`wiki-openers.json`) lists Gamushiro Stacking only as a `Triple Double openers` category member and
draws no field; Ivan's catalogue has no entry. So `route_transcription.py` gained a third route,
`harddrop_page`: harddrop's own Gamushiro_Stacking page (oldid and hash recorded), its four 「First
Bag setup」 diagrams read with the same parser `wiki-openers.json` is built with and compared with
`bag1.left` / `bag1.l_top`, as drawn and mirrored, cell for cell. The gate fails when none of the
three routes is given, and `--html-dir` fails when the harddrop page is missing beside the shiwehi
one. Two further ties are checked: the category membership (the normal route fires the TST first),
and the source's own sentence 「山岳積み2号と%Iの位置がずれた形」 against harddrop's Mountainous
Stacking 2 field (delete the I's column from each; the rest is equal letter for letter). Adding a
field to `wiki-openers.json` instead would have re-emitted every session's `opener-facts.json`.

What this page needed that the other four did not, and the readings that came out of an independent
audit of the transcription:

* **山岳積み2号's hold split with stick spin's no flag.** `bag1.l_top` (7 locks, the L stood on the O,
  drawn only as 基本形 1) first, then `bag1.left` (6 locks, L held) split by the 7th piece against the
  mirror-aware L; `bag1.left` is the page's `hold_node`. No 六個具名定式 column, so no flag: the
  corpus cross-check is the ordering metric — every bag-1 case with a complete opener window must hold
  a T-spin Triple and no Double-first order, and be Triple-first or named in `NOT_TRIPLE_FIRST` with
  a reason the test verifies on the round's own locks. Only that direction is checked: Triple-first
  is most of the corpus, so the reverse would test nothing.
* **A heading that cannot be an order.** The 妥協 board is headed 「%L>%Oの場合」, but its bag-2 l
  rests ON the O and only the held bag-1 L lies under it; with the T already in the hold (the trigger
  「%T>%L%O」), a bag-2 L dealt before the O has nowhere to go. The first transcription encoded the
  heading as a bag-2 order backed by the held L's support — evidence for a different piece — and the
  demo planner then measured the board unbuildable. It is now the named discrepancy
  `2.compromise:heading_vs_board` and no condition; the selftest puts the order back and must see the
  discrepancy vanish. **The demo is built**, and it is the one place the planner had to learn that a
  `before` pair is an order of DEALING. With the hold box full, the queue builder already dealt the
  bag's last placement (the spin's T) at the swap slot, but the search's wait check read the pair in
  PLACEMENT order, where the T is last, so 「T 早過 L、O」 could never be met and the board was reported
  unbuildable (「O 要等 T；L 要等 T」). The wait check now credits the swap slot by the queue builder's
  own rule (`dealtEarly` in `planBag`): the bag-2 T is dealt fourth, held, swaps out the bag-1 L, and
  is fired last as the TST. `noSwapDeal` turns the rule off; it is a MUTANT here (the demo goes back to
  unbuilt) and, measured on 2026-10-14, an EQUIVALENT mutant on the other four openers, whose demos
  build byte-identically with it — so the shared-code edit moved their artefacts in `planner_md5`
  only and none of their pages. The demos test reads the result off the ENGINE's record (the dealt
  queue, the hold key on the bag-1 L's lock, a full 3-line spin out of the hold on the last lock), and
  `route-demo-checks.ts` gained the branch an unmatchable BAG-2 demo needs: the board is too tall for
  the classifier, so the drawing check is what shows the demo reached it, and the classifier must file
  it under no bag-2 node at all.
* **A blank top row is not a ninth row.** `2.normal.imperial#2` is drawn nine rows tall under a blank
  row; it was first marked unmatchable for 「9 non-empty rows」, which is false (8). It is compared now,
  as both the gate's `bottom()` and the classifier's `occGrid` already allowed. `2.normal.imperial#1`
  (nine real rows), `2.compromise` and its spin board (ten) stay unmatchable, so the 妥協 branch is
  drawn among `bag2_extra` rather than in `bag2_order`, which reads every node's case count.
* **Muted cells.** `L` the held bag-1 L and `C` the rows a TST clears, checked by the gate and drawn
  through `cell_classes`. A `label_jp` is page text or a heading path: the after-the-TST board has
  none, as on 山岳積み2号 (the audit caught an invented one).
* **`2.normal.pc#3` is built without its TSD** (`TSD_NOT_FIRED`): its slot is roofed by the J's hook
  and the S, and the planner measured no order in which the engine credits the spin; the drawing is
  the same board either way, and the test re-runs the planner with it read as a TSD to keep that true.

The named lists are `BAG2_NONE_UNEXPLAINED`, `NOT_TRIPLE_FIRST`, and the measured-empty
`L_HOLD_BAG1`, `L_PLACED_ELSEWHERE_BAG1`, `BAG2_GARBAGE_STRIPPED`, `BAG2_NONE_TST_BEFORE_COMPLETE` /
`_EXTRA_PIECE` / `_MOVED_PIECE`, `PC_OFF_PAGE`, `BAG2_HANDEDNESS_MISMATCH`,
`MULTI_COLOUR_RESOLVED_BY_GROUP`, `COLOUR_DISAGREE` and `PC_GARBAGE_IN_WINDOW`; demos `DEMO_UNBUILT`
(the mirror, the illustrations and the commented-out template), `TSD_NOT_FIRED`,
`DEMO_SPIN_LINES`, `DEMO_SPIN_EXCEPTIONS` and `DEMO_PIECE_READINGS`. Sizes are read off the tests.
`no180` is a control; `ignoreConditions` is a MUTANT here, as on はちみつ砲: the bag-1 no-hold orders
(J before S, Z before T) are not forced by gravity.

### ガムシロ積み（harddrop 版）

The same deliverable for harddrop's own `Gamushiro_Stacking` page, read as wikitext and pinned by
revision like SDPC Spin's (`source.revision_sha1`, so `check_wikitext_sources` discovers it and
refetches it weekly): `pipeline/openers/hdgamushiro-routes.json` (gated by
`extract_hdgamushiro_routes.py`), `analysis/hdgamushiro-facts.json` (`hdgamushiro.test.ts`),
`analysis/hdgamushiro-demos.json` (`hdgamushiro-demos.test.ts`), and `docs/hdgamushiro.html` plus
`hdgamushiro-bag1-only.html` and `hdgamushiro-demos.html`. It was added because a 2026-10-27 video
yachi sent plays ガムシロ積み into a Perfect Clear, and harddrop draws the PC routes shiwehi.com's
page does not. Counts are read off the artefacts and tests, never typed here.

**It is the same opener as the shiwehi page, so it is a PAGE-ONLY site.** Its bag 1 and its first
bag-2 form (`2.a1`, `2.a2`) equal shiwehi's (`bag1.*`, `2.normal#1/#2`) cell for cell with every `U`
read as empty — that is its cross-source, a new `routes_file` route in `route_transcription.py`
naming the pairs — and `hdgamushiro.test.ts` holds the two artefacts' bag-1 cases, opportunities and
`2.a1` / `2.normal#1` counts equal. So it is in `pipeline.sites.PAGE_ONLY_ROUTE_SITES`: a card on the
index (`INDEX_ROUTE_SITES`, beside gamushiro's) and NO report column and NO replay label, which
would repeat gamushiro's on every session. Forms B, C and D and their PC lists have no second source,
and the page says so. The two pages link to each other (`route_page`'s opt-in `see_also`).

**The PC lists are not exhaustive and the transcription says so.** Each list states a count of
minimal solutions larger than the boards it draws; the rest is a `text_only` node per list
(`2.<x>.pc.rest`), never a board, and the gap is a named discrepancy (`stated_vs_drawn`,
`non_exhaustive`). Boards on the wiki page this repo does not transcribe are recorded with a reason
(`boards_not_transcribed`), and the selftest's synthetic snapshot reinserts them so a skipped board
cannot hide an edit. `TSD_NOT_FIRED` names the three PC patterns the planner builds without their
TSD, each with the measured reason; `ignoreConditions` and `no180` are controls here, `noSwapDeal`
equivalent. Named lists and their sizes live in the two tests.

### SDPC Spin

The same deliverable for harddrop's `SDPC_Spin` page (an opener by Ecchou; categories T-Spin openers,
T-Spin Single openers, Single Double openers): `pipeline/openers/sdpcspin-routes.json` (gated by
`extract_sdpcspin_routes.py` through the shared gate), `analysis/sdpcspin-facts.json`
(`sdpcspin.test.ts`), `analysis/sdpcspin-demos.json` (`sdpcspin-demos.test.ts`), and
`docs/sdpcspin.html` plus `sdpcspin-tsd.html`, `sdpcspin-bag1-only.html` and `sdpcspin-demos.html`,
rendered by `bin/build-docs` from `ROUTE_SITES` and linked as the sixth card under 定式路線. Counts are
read off the artefacts and tests, never typed here or in `sdpcspin_prose.json`. **Emit the facts
before the demos**: the demos artefact hashes the classifier, and its test classifies every demo.

**It is the opener yachi's Double-first rounds are, and that is the page's corpus finding.** The
2026-10-13 reading called them stick spin; a 2026-10-15 probe followed them through three bags and
found SDPC Spin's bag 1, its Second-bag TSD board and its Third-bag TST builds (the correction is at
the original site, 「C-Spin 同 DT 砲」). The probe used a bag-attributed composite and was never
committed, so **none of its figures is quoted anywhere**: the committed route is the classifier's
snapshot rule, and `sdpcspin.test.ts` is what re-derives every count — `NODE_CASES` per node,
`DT_AND_SDPCSPIN` for the Double-first rounds that are SDPC Spin cases (with `DT_NOT_SDPCSPIN` naming
the rest, each with a verified reason: `dt_cannon`, `both_orders`, or `garbage_bag1` for the one
round whose garbage arrived before lock 6), `SDPCSPIN_NOT_DT` for the converse, and `STOPS` for where
every case ends. **The snapshot rule files fewer bag-3 rounds than the composite did, and that is a
definition, not a miss**: a round that fires its TST with one or two bag-3 pieces still to place
never holds the drawn board at any lock. `STOPS_AT_2TSD` measures every round that reached `2.tsd`
and no bag-3 board, as `tst_before_complete`, `tst_off_page` or `no_tst`; the rule is not relaxed.

**The source is wikitext, not HTML, and it is the first route page not from shiwehi.com.** The page
was read with `oc raw` of its `action=edit` page (never curl); `source` in the routes JSON records
the oldid, the sha256 and byte count of the snapshot, and how it was fetched. Boards are
`{{pfstart}} … {{pfend}}` templates, read by a new additive reader in `route_transcription.py`
(`wikitext_tables` / `wikitext_cell` / `wikitext_boards`). harddrop publishes no licence for wiki
content, so `terms` records 「not stated」 and every page credits by link; the header credit comes from
the prose's `source_credit`, a branch `route_page.py` gained for this page (the shared default stays
shiwehi.com's terms). A refetch is re-checked with `--html-dir` holding both `.wikitext` snapshots.

**Both wikitext pins are now MediaWiki's own bytes, and a weekly job re-reads them.** The first
snapshots were oc's whitespace-collapsed renderings, so their sha256 was ours alone. On 2026-10-16
both records were re-pinned to the API's revision content: `revision_sha1` is MediaWiki's sha1 of the
revision, which equals sha1 of the bytes — an authority independent of this repo — and
`snapshot_sha256` / `snapshot_bytes` are of those bytes. (Collapsing whitespace in the API bytes
reproduces the old SDPC_Spin hash exactly, which is how the change was checked to be a re-encoding
and not an upstream edit.) `pipeline/openers/check_wikitext_sources.py` discovers every routes file
whose records pin a `revision_sha1`, fetches each pinned revision through `api.php` (urllib with a
descriptive User-Agent, never curl), checks the API sha1, the bytes' sha1 and the recorded sha1 agree
and the sha256 and byte count match (`snapshot_bytes` is required, not skipped when absent), re-runs
that routes file's extractor with `--html-dir` over the fetched bytes, and **fails when the page has a
newer revision than the pin** or the API returns no revid — an upstream edit means the transcription
has not been re-read, so it is a red build, not a pass. Revisions are immutable, so a green run says
the pinned page is still the one transcribed. It runs in `wikitext-sources.yml`, weekly and on
dispatch only, because a per-push network check would make every build depend on harddrop.com; its
`--selftest` (a fake MediaWiki API: wrong or disagreeing sha1s, a newer revision, a missing revid, a
missing `snapshot_bytes`, HTTP 403, a missing revision, a network error, a board edited under re-pinned
hashes) runs on every push in `docs`. ガムシロ積み's harddrop cross-source pins an oldid but no
`revision_sha1`, so it is not discovered — a control in the selftest.

**Since 2026-10-19 it re-reads the technique transcriptions too, and only their wikitext half.** Every
`*-technique.json` holding, anywhere in it, an object with both `oldid` and `revision_sha1` is discovered
by that structure (the record's role is its dotted path, e.g. `cross_source.harddrop`), never by a list;
each pinned revision gets the same fetch / sha1 / sha256 / bytes / latest checks, and then the extractor
(`extract_<key>_shapes`) runs with `--wikitext-dir`, not `--html-dir`, because the technique's own page is
shiwehi.com HTML that no `api.php` call returns. `--wikitext-dir` runs the spec's opt-in `wikitext_checks`
alone (`technique_transcription.TechniqueSpec`) and FAILS by name when a spec declares none, so a
discovered record is never passed with nothing re-parsed. Every snapshot the file records that is not a
pinned revision is printed as a `gap` line: the shiwehi page (and any other non-wiki page) is still
re-checked only by a person running `--html-dir` with a refetch. The selftest adds the structural
discovery cases (a pin nested inside a list is found at its path; the same record without
`revision_sha1` is not, and is a gap; a file with no pin is not discovered) and, for every discovered
technique whose spec declares the opt-in `synthetic_wikitext`, the record-level mutants and a board edited
under re-pinned hashes, which only the extractor's re-parse can see (a pfrow page loses a filled cell; a page
drawing its board as a fumen has one fumen character changed). A discovered technique missing either hook is a
SURVIVOR of the selftest, so the per-push `docs` job goes red on it: it used to be printed `NOT PLANTED` and
passed, while the live weekly run was red by construction — 欄干's harddrop pin shipped that way for one pass.

**Re-pinned 2026-11-30** (the weekly job's red since 2026-11-02): SDPC_Spin 42723 → 44731 (an additive 「All-spin continuation」 table of two boards, recorded in `source.boards_not_transcribed`, boards 16-17), SingleYou 43398 → 44735 (no boards), and STMB_Cave 41496 → 44685 in 社畜トレイン's `cross_source.stmb_cave` (an inserted `==L,J-spin==` section of two tables after the last table). The STMB record keeps `wiki_pin_oldid` 41496, the revision `wiki-tspin-techniques.json` still pins as rawHTML (not refetchable; checked as a pair, the new oldid must not be older), and 階段のドネイト's STMB table is now `tables_after` 2 from the page's end. No route or window semantics moved; the downstream artefacts moved in hash lines (and sdpcspin-demos' `date`) only.

**Bag 1 has three cross-sources, all checked by the gate; bag 2 onward has none, and every page says
so.** (1) harddrop's SingleYou page, table 0 — the page's 「stacked the same way as SDPC」 is that
equality — through a new `harddrop_wikitext` route of the gate's rule 2; (2) stick spin's `bag1.pc` and
its after board, mirrored; (3) Ivan's catalogue's SDPC-Spin compound entry. `cross_source.bag2_onward`
records the single source, and `page_sentences.source` is a REQUIRED sentence on every page.

What this page needs that the other five did not:

* **Derived 6-lock stage nodes, one per colouring.** harddrop draws bag 1 only with the T placed
  (`bag1.lj`, the L under the J; `bag1.jl`, the J there), so the bag-1 spin step needs a 6-lock board
  to stand on: `bag1.lj.left` and `bag1.jl.left` are DERIVED (each TSS board less its `U` cells,
  checked by the gate's `bag1-derived:` rule, with two selftest mutants), and each TSS board is
  `spin_of` and `parent` its own. They carry no `group`: `bag1.sdpc`'s `drawn` is the page's own
  count of two boards, which the shared grammar rule pins. `bag1.requires` is `{}` (the page states no
  bag-1 order), so the shared demo check reads 「no early piece」 from the transcription itself. Two, not one, because both TSS boards
  draw the same `U` cells, so colour must decide at the stage — 山岳積み2号's `bag1.l_hold` precedent
  and stick spin's `bag1.left` → `bag1.pc` shape. Stick spin's J/L-split exceptions are `bag1.lj`
  rounds here.
* **No flag and no hold**, as stick spin: no 六個具名定式 column draws SDPC Spin, and no input holds.
  The source's transition board says 「hold O and tuck it」; that is quoted source text, which the
  shared 「hold」 audit now exempts exactly as the % rule always did. The siblings' hold mutants plant
  outside quotes and are still caught, so this narrows nothing they test.
* **A tree six bags deep.** Bag 3 has three TST builds (`3.first`, `3.second`, `3.third`) and bags 4
  and 5 hang under them: the STMB Cave and STSD, the Trinity, the C-Spin and its DT Cannon
  continuation, the Imperial Cross and its four 14-line PCs. `bag3_parents` places by id prefix, so
  the three builds are parents of their own and everything from bag 3 to bag 6 is drawn under 第三巡;
  the prose says so. Only one bag-2 board exists, so there is one bag-2 page (`sdpcspin-tsd.html`).
* **The PC frame is `{locks: 28}`, `lines: 14`, `rows: 7`, and the obvious rule cannot work.** All four
  Imperial Cross patterns roof the T slot, so the body's own TSD always fires before the PC's last
  lock and 「after the last TSD」 picks it; and the patterns are drawn seven rows tall, which a six-row
  frame refuses. `route-profile.ts`'s `PcKind` docstring still describes `{locks}` as 「with no spin
  before it」, which this use contradicts and `frameStart` does not enforce.
* **An `at_least` condition** (the STMB Cave's 「J before at least two of T, L and Z」): the board
  forces only J before T, so the other two are marked stated, not forced. The page reads it through a
  new branch of `_condition_words`; the shared planner and `conditionHolds` read only `all`, so the
  demo test checks it on the queue itself.
* **Readings, marked**: `P` and `T` read as `U`; `G` as `c` (earlier cells, checked as the post-spin
  base); an upper-case letter as a muted residue; the apostrophe as `v`. The two DT Cannon boards carry
  `residue_of` and no base, and draw the C-Spin's bag-3 I live beside the new one — the named
  discrepancies `3.second.cspin.dt#1:colour` / `dt#2:colour`. The page does not say which Trinity spin
  fires first (`order_note`).
* **`3.first.trinity.tss` is a STRUCTURAL zero, not a measured one.** Its sibling
  `3.first.trinity.tsd` draws the board the Trinity's TSD leaves, and the classifier files a round at
  the earliest matching sibling, so nothing — corpus or constructed — can reach the TSS node. The demo
  test names it in `CLASSIFIER_SIBLING` and checks the TSS demo is filed under the TSD, the facts test
  labels its 0 in `STRUCTURAL_ZERO`; the page's
  bag-3 note says so beside the count.

The named lists are `BAG1_SPIN_OFF_PAGE`, `BAG2_GARBAGE_STRIPPED`, `BAG2_NONE_TSD_BEFORE_COMPLETE`,
`BAG2_NONE_UNEXPLAINED`, `STOPS_AT_2TSD`, `DEEPEST_UNVERIFIED`, `DT_NOT_SDPCSPIN`, `SDPCSPIN_NOT_DT`,
`STICKSPIN_NEAR_NOT_2TSD`, and the measured-empty `BAG2_NONE_EXTRA_PIECE` / `_MOVED_PIECE`,
`PC_OFF_PAGE`, `BAG2_HANDEDNESS_MISMATCH`, `MULTI_COLOUR_RESOLVED_BY_BRANCH`, `COLOUR_DISAGREE` and
`PC_GARBAGE_IN_WINDOW`; demos `DEMO_UNBUILT` (the two illustrations, the board that draws its Z twice
and the two DT Cannon boards), `CLASSIFIER_PARENT_UNFILED`, `U_BEFORE_SUPPORT`, `DEMO_SPIN_LINES`,
`DEMO_SPIN_EXCEPTIONS` and `DEMO_PIECE_READINGS`. Sizes are read off the tests. The facts test's live mutants are `noMirror`,
`spinMirrorUnaware`, `spinClearStops`, `bag2Early`, `noGarbageStrip`, `noGarbageStop` and `noSwap`,
each with its symptom asserted; the hold-stage, PC/scope and `matchFromFilename` mutants are measured
EQUIVALENT on this corpus and named, so the day one stops being equivalent is a red build. In the
demos, `noRowMap`, `noReach`, `noSpinCheck` and `noUBefore` are mutants, `noSwapDeal` and
`ignoreConditions` are EQUIVALENT here (no demo holds; `3.third`'s S before O is forced by gravity),
and `no180` is a control.

**The TSDs the page fires BEFORE pieces its board draws are built since 2026-10-16, through one
explicit reading per node.** ~~Building the planner-unbuilt nodes would need a shared change … it is
an open item, not done.~~ The shared change is `DemoProfile.uFiresBefore` (`route-profile.ts`): a
map from node id to the pieces the T fires before, and `BagSpec.uBefore` in `route-demos.ts`, which
lets the U go before exactly those pieces and makes them wait for it (「要等 T(U)」); the order reading
records `u_before:<pieces>`. It is a profile reading per node, **never a search fallback** — a
fallback would also build nodes other openers name as unbuilt~~, and stick spin's two SDパフェ
patterns are the obvious candidates for a later, deliberate reading~~ (struck 2026-10-28: they are
Perfect Clear patterns, whose T no order reading can help, and are built through a `spinLetter`
reading instead; see ### stick spin). SDPC Spin names eight boards
(`route-profile-sdpcspin.ts`); the sets are the pieces each board forces after its TSD — the one over
the slot, plus, in the three Z-and-J boards, the Z that only rests on that J (`U_BEFORE_SUPPORT`) —
and the test 「measured: each uFiresBefore TSD fires before the pieces the profile names, and no
fewer」 re-measures each set as minimal with the engine's own `reach()`. The drawing never stands at
any lock of such a demo, so it is checked as the last bag's kept-rows composite in both
implementations (`route-demo-checks.ts` and `route_page._demo_end`): the U is the bag's one U, a T,
with the drawn spin and lines, followed by exactly the named pieces, and the classifier must file NO
snapshot for the node; a test sets a node's drawing to its sibling's and must see the composite check
fail. Their matchable children whose parent is never filed are named in `CLASSIFIER_PARENT_UNFILED`.
The shared edit moved every sibling's artefacts in their md5 lines only and none of their pages
(no sibling profile names a `uFiresBefore` node, so `noUBefore` cannot reach them).
