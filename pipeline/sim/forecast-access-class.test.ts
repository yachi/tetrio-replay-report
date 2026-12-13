/**
 * The step model's `access` mechanism, measured from the boards and pinned by name over the whole
 * corpus. THIS FILE IS NOW A REGRESSION GUARD ON THAT BRANCH. It was written as a report of a gap,
 * and its own header said a repair that landed a fifth `Mechanism` SHOULD break it; the repair
 * landed on 2026-08-16 and the break is recorded below in `ACCESS_CLASS`'s two verdicts.
 *
 * `localiseMechanism` decomposes a step into place -> clear -> insert-garbage and asks which of
 * those edits FORMED the slot the T executed into. Its test for the clear is geometric — "a cleared
 * row outside the slot's own rows displaces the slot rigidly and cannot have formed it". That is
 * sound about formation and silent about ACCESS: `bestTspin` is a BFS from spawn, so availability is
 * REACHABILITY, and a clear also raises it by removing an obstruction ABOVE a slot that already
 * exists, cell for cell, and was merely unreachable.
 *
 * ── WHAT THE MODEL USED TO ANSWER, AND WHY IT MATTERED (history — the reason this file exists) ────
 * Before `access`, the model had nowhere to put that, so the verdict turned on an irrelevance —
 * whether the causing piece happened to sit next to the slot:
 *
 *   piece does NOT touch  ->  `unattributed`   honest, and counted in the artefact
 *   piece DOES touch      ->  `placement`      confidently wrong, and counted NOWHERE
 *
 * The second row is the one that reached a reader: 2026-08-09's published report said
 * 「玩家自己落嗰隻棋整出嚟」 — the player's own piece made that slot — of a slot the Z at lock 20
 * provably did not make. `self_built`'s gloss was simply false for it.
 *
 * AND THE COUNTER COULD ONLY EVER SEE HALF THE CLASS, which is why the fix could never have been a
 * tighter pin on `unattributed`. The artefact's `unattributed` counter is pinned in
 * forecast-facts.test.ts; a third event arriving as `placement` would have passed that guard in
 * silence — the same defect one level down, guarding the half that was already honest. This file
 * detects the CLASS from the boards, so it sees both halves and pins every member. That is the
 * point the deleted `step-model-gap.ts` carried, and it lives here now because the class lives here.
 *
 * DETECTION. For each record whose mechanism was localised to a step t > j, re-derive that step's
 * three edits and ask a counterfactual the model never asks:
 *
 *   clearAlone  = bestTspinLines(A minus the cleared rows) >= target
 *                 — the SAME rows deleted from A with the piece never placed. If this reaches the
 *                 target, the clear sufficed on its own, whether or not it formed anything.
 *   pieceAlone  = bestTspinLines(Bpre) >= target
 *                 — mirrors the engine's own branch order, which tests Bpre before it tests B.
 *
 * NOTHING ELSE IS RECOMPUTED. Whether the clear FORMED the slot is read off `rec.mechanism`, not
 * re-derived: an earlier draft reimplemented the strictly-inside geometry, and mutation testing
 * showed the copy was untestable here — widening `min < cr < max` to `<=` changed no result,
 * because no cleared row in this corpus sits on a slot boundary. A replica cannot disagree with an
 * engine it never calls (the `bfs-cap.ts` lesson), so the replica is gone and only the two
 * counterfactuals remain, both of which mutants do kill.
 *
 * The 17 candidates decompose, and the middle row is the one an earlier draft of this file got wrong
 * by folding it into "formed":
 *
 *  10  formed          the engine says `line-clear` — a cleared row IS strictly inside the slot
 *   3  overdetermined  the PIECE alone also sufficed (Bpre >= target) -> engine says `placement`
 *   4  ACCESS          neither — the clear only removed the lid       -> engine says `access`
 *
 * Overdetermined is not a defect: when the placement on its own reaches the target, crediting it is
 * defensible even though the clear would have done too.
 *
 * THE COUNTS WERE UNCHANGED BY THE 2026-08-16 REPAIR — only the last row's verdict moved, from
 * `unattributed`/`placement` to `access`. That is what says the branch went in at the right place:
 * placed before the strictly-inside test the same counterfactual takes all of them and `formed`
 * collapses to 0 (planted and killed — see MUTATION STATUS); placed after `touches` it takes 1 and
 * leaves the confidently-wrong half exactly as it was.
 *
 * THEY DID MOVE WHEN 2026-08-19 ARRIVED, and that is this file working as designed rather than a
 * regression: 9 -> 13 candidates, splitting 2 more `formed` and 2 more ACCESS, with
 * `overdetermined` and `pieceBlocked` unmoved. The class's share of the candidates is flat
 * (2/9 -> 4/13), so a seventh session did not expose a detector that had been mis-firing — the
 * class simply keeps arriving. Both new members were verified by re-deriving the counterfactuals
 * and their controls, not by trusting the engine; the working is beside them in `ACCESS_CLASS`.
 *
 * THEY HAVE NOT MOVED SINCE. 2026-08-25 added 2 candidates (both `formed`) and 2026-09-03 added 2
 * more (1 `formed`, 1 `overdetermined`); the class stayed at four across both, so its share fell
 * 4/13 -> 4/15 -> 4/17 by denominator alone. Read that as what it is — two sessions with no new
 * member — and NOT as "the class has stopped arriving": four events over nine sessions is too few
 * to carry a rate, which is the same reason the 08-19 pair was recorded with no mechanism proposed.
 *
 * WHAT THIS FILE DOES NOT COVER: whether `localiseMechanism`'s inside test should be strict or
 * inclusive. No cleared row in this corpus sits on a slot boundary, so the corpus cannot answer it;
 * that is fixture territory (forecast.test.ts), not corpus territory. Said out loud so a green run
 * here is not mistaken for evidence about it.
 *
 * NAMED, NOT BOUNDED — the `DT_ORDER_IN_OPENER` and `CAVE_IN_OPENER_EXCEPTIONS` precedents
 * (pipeline/openers/openers.test.ts) and `check_loo.py`'s ANNOTATED. An inequality would be
 * satisfied by any four such events anywhere; this names these four, so a fifth has to be
 * investigated instead of absorbed, and any of them disappearing or changing verdict fails just as
 * loudly. That is not hypothetical: 2026-08-19 arrived with two new members and failed here rather
 * than passing a bound, which is the entire reason the class is pinned by name.
 *
 * MUTATION STATUS, because "a guard no mutant can kill is decorative" applies to this file too.
 * RE-MEASURED 2026-08-16 against the repaired engine — the previous header claimed 13/10 and three
 * survivors, and that claim was about a file whose ACCESS_CLASS held different verdicts, so it was
 * carried forward rather than re-run. **20 planted, 16 killed, 4 survive.** Every previously-killed
 * mutant is still killed; nothing regressed from killed to surviving.
 *
 * PARTIALLY RE-MEASURED 2026-08-19, when the class grew from two members to four. The 20-mutant
 * figure above is NOT re-stated as covering this file, for precisely the reason the paragraph above
 * records: ACCESS_CLASS changed, so a count measured against the old list is a claim about a
 * different file. What WAS re-run are the five mutants that bear on what changed, all killed:
 * a new entry removed, a new entry's verdict flipped to `placement`, a new entry's lock drifted by
 * one, the list padded with an invented fifth member, and `formed` reverted to its old 5. The
 * remaining fifteen — the counterfactual branches and the engine-branch mutants — were not re-run;
 * they exercise code this change did not touch, and saying so is cheaper than implying coverage
 * that was not measured.
 *
 * NOT RE-MEASURED 2026-08-25 or 2026-09-03, and that is a statement rather than an omission.
 * ACCESS_CLASS held the same four entries through both — the candidates grew 13 -> 15 -> 17 and the
 * class did not — so the SET the five re-run mutants were measured against is intact, and the
 * scoping paragraph above still says exactly what it said. A count is void when its pinned set
 * moves; this one has not moved in two sessions. The fifteen that were never re-run are still
 * never re-run, and no session since has changed that either way. 2026-09-10, 2026-09-11 and
 * 2026-09-17 did not move it either: five sessions, candidates 13 -> 20, class unchanged at four.
 *
 * PARTIALLY RE-MEASURED 2026-09-19, when the class grew from four members to FIVE and ended that
 * run. The same rule applies in the same direction and it is now the second time it has bitten:
 * the set moved, so **every count measured against the four-member list is void**, including the
 * five-mutant re-measurement of 2026-08-19 — that one was a claim about a file whose ACCESS_CLASS
 * held four entries. SEVEN mutants were re-run against the file as it now stands, all killed:
 * the new entry removed, its verdict flipped to `placement`, its lock drifted by one, its STEP
 * drifted by one, the list padded with an invented sixth member, `formed` reverted to its old 11,
 * and `clearAlone` reverted to its old 20. (The step mutant is new here — the 08-19 set re-ran a
 * lock drift and not a step drift, so this is one more than that pass, not the same five again.)
 * The control was run too: the unmutated file passes, which is what stops "everything is killed"
 * from meaning "the file always fails".
 *
 * PARTIALLY RE-MEASURED AGAIN 2026-09-18, when the class grew from five members to SIX. Third
 * time, same rule, same direction: **every count measured against the five-member list is void**,
 * including the seven-mutant re-measurement recorded in the paragraph above. FOUR mutants were
 * re-run against the file as it now stands, all killed: the new entry removed, its verdict flipped
 * to `placement`, its STEP drifted by one, and `clearAlone` reverted to its old 25. That is fewer
 * than the previous pass re-ran, and saying so is the point — this is a smaller re-measurement,
 * not the same seven again, and the difference is that the two list-shape mutants (a padded
 * invented member, a drifted lock) exercise exactly the machinery the 09-19 pass had just
 * exercised on an unchanged assertion. The control was run: the unmutated file passes.
 *
 * NOT RE-MEASURED 2026-10-03, and that is a statement rather than an omission. The fifteenth
 * session adds FOUR candidates (clearAlone 30 -> 34: one `formed`, three `overdetermined`) and no
 * member, so ACCESS_CLASS holds exactly the six entries it held after 2026-09-18 — the sweep's first test
 * compares the discovered class against the list as a set, and it passed unchanged with the new
 * session on disk. The SET the four-mutant 09-18 pass was measured against is intact, so that pass
 * still says what it said; nothing was re-run because nothing it was measured against moved.
 *
 * PARTIALLY RE-MEASURED 2026-10-09, when the class grew from six members to SEVEN. Fourth time,
 * same rule: **every count measured against the six-member list is void**, including the 09-18
 * four-mutant pass. The same FOUR mutants were re-run against the file as it now stands, all
 * killed (each one test red, four green): the new entry removed, its verdict flipped to
 * `placement`, its STEP drifted by one (45 -> 44), and `clearAlone` reverted to its old 34. The
 * control was run: the unmutated file passes. The title of the set test is now derived from
 * ACCESS_CLASS.length — it read 「exactly the four named events」 through three additions.
 *
 * NOT RE-MEASURED 2026-10-12, and that is a statement rather than an omission. The seventeenth
 * session adds TWO candidates (clearAlone 37 -> 39: one `formed`, one `overdetermined`) and no
 * member, so ACCESS_CLASS holds exactly the seven entries it held after 2026-10-09 — the sweep's
 * set test passed unchanged with the new session on disk. The SET the four-mutant 10-09 pass was
 * measured against is intact, so that pass still says what it said; nothing was re-run because
 * nothing it was measured against moved.
 *
 * NOT RE-MEASURED 2026-10-20, for the same reason. The eighteenth session adds ONE candidate
 * (clearAlone 39 -> 40, `formed`) and no member; ACCESS_CLASS still holds the seven entries of
 * 2026-10-09 and the set test passed unchanged with the new session on disk. Second consecutive
 * session to leave the set intact, so the 10-09 four-mutant pass still says what it said.
 *
 * NOT RE-MEASURED 2026-10-22 either. The nineteenth session adds TWO candidates (clearAlone 40 -> 42,
 * both `formed`) and no member; ACCESS_CLASS still holds the seven entries of 2026-10-09.
 *
 * NOT RE-MEASURED 2026-10-29 either. The twentieth session adds THREE candidates (clearAlone 42 -> 45,
 * all `formed`) and no member; ACCESS_CLASS still holds the seven entries of 2026-10-09.
 *
 * NOT RE-MEASURED 2026-11-01 either. The twenty-first session adds EIGHT candidates (clearAlone
 * 45 -> 53: five `formed`, three `overdetermined`) and no member; ACCESS_CLASS still holds the seven
 * entries of 2026-10-09 and the set test passed unchanged with the new session on disk.
 *
 * NOT RE-MEASURED 2026-11-05, and this time the SET moved: the twenty-second session adds FIVE
 * candidates (clearAlone 53 -> 58: three `formed`, one `overdetermined`, one `access`) and with
 * them the class's EIGHTH member (replay-2026-11-05-08.ttrm r6 lock 28). By the rule this header
 * states three times above, **every count measured against the seven-member list is void** — the
 * 10-09 four-mutant pass included. It was NOT re-run on this pass; until it is, it is a statement
 * about the seven-member file of 2026-10-09 and nothing more.
 *
 * NOT RE-MEASURED 2026-11-19 either: the twenty-fourth session adds ONE candidate (clearAlone
 * 60 -> 61, `formed`) and no member; ACCESS_CLASS is unchanged.
 *
 * NOT RE-MEASURED 2026-11-25, and the SET moved again: the twenty-seventh session adds ONE
 * candidate (clearAlone 64 -> 65, `access`), the class's NINTH member (replay-2026-11-25-05.ttrm r4
 * lock 17). Every count measured against the eight-member list is void until re-run, as above.
 *
 * NOT RE-MEASURED 2026-11-26 either, and the SET moved again: the twenty-eighth session adds
 * THREE candidates (clearAlone 65 -> 68: one `formed`, one `overdetermined`, one `access`), the
 * class's TENTH member (replay-2026-11-26-03.ttrm r9 lock 24, pinglamb). Every count measured
 * against the nine-member list is void until re-run, as above.
 *
 * NOT RE-MEASURED 2026-11-27, and the SET moved again: the twenty-eighth session adds TWO candidates
 * (clearAlone 65 -> 67, one `overdetermined`, one `access`), the class's TENTH member
 * (replay-2026-11-27-01.ttrm r11 lock 18, pinglamb's). Counts against the nine-member list are void.
 *
 * NOT RE-MEASURED 2026-12-13: the thirty-second session adds ONE candidate (clearAlone 74 -> 75,
 * one `overdetermined`) and no member; ACCESS_CLASS is unchanged and the set test passed.
 *
 * NOT RE-MEASURED 2026-11-17 either. The twenty-third session adds TWO candidates (clearAlone
 * 58 -> 60, both `formed`) and no member; ACCESS_CLASS still holds the eight entries of 2026-11-05
 * and the set test passed unchanged with the new session on disk.
 *
 * The remaining mutants — the counterfactual branches and the engine-branch mutants — were NOT
 * re-run. They exercise code this change did not touch, and the 20-mutant score at the top of this
 * header is a statement about a two-member file and has been void since 2026-08-19; it is kept as
 * the record of when it was measured, not as current coverage. Saying that is cheaper than
 * implying coverage nobody measured.
 *
 * Killed (16): both ACCESS_CLASS entries removed, reclassified and drifted separately (6), the list
 * padded with an invented third (1), and every counterfactual branch — clearAlone disabled,
 * clearAlone asked of B instead of A, Bpre dropped, Bpre always taken, the engine-verdict test
 * inverted, and never firing (6). Plus three aimed at the branch this file now guards:
 *
 *   the `access` return DELETED from `localiseMechanism`  — the class reappears exactly as the two
 *                                        rows above predict, `placement/self_built` and
 *                                        `unattributed/self_built`, and BOTH the entry list and the
 *                                        cross-check fail. This is the mutant that makes this file
 *                                        a regression guard rather than a report.
 *   the `access` branch moved BEFORE the strictly-inside test — `formed` 5 -> 0, i.e. it eats the
 *                                        published `forecast_lineclear` numerator. Kills on the
 *                                        decomposition, which is what that test is for.
 *   the two above combined with the widened cross-check (see the survivor) — still killed, but by
 *                                        the entry list ALONE.
 *
 * Four survive. Three are the artefact the previous header named — an assertion that a SET IS EMPTY
 * cannot be killed by disabling whatever would fill it, when on this corpus nothing does:
 *
 *   `pieceBlocked` branch deleted        — no record takes that branch here, so deleting it and
 *                                          asserting 0 are indistinguishable. It guards a case that
 *                                          does not occur yet, the same way forecast.ts's null-slot
 *                                          return is kept "for the type, not the value".
 *   cross-check collector neutered       — `disagreements` is empty, so removing the recorder and
 *   cross-check predicate forced true    — recording nothing look alike.
 *
 * The fourth is new, and it is an honest correction to the reasoning that tightened `check`:
 *
 *   check's ACCESS branch widened back to `access || placement || unattributed`
 *                                        — SURVIVES on this corpus, because the engine says
 *                                          `access` and the disjunction accepts that too. The
 *                                          tightening does buy something — combined with the
 *                                          deleted-branch mutant it is the difference between two
 *                                          tests failing and one — but the kill is carried by
 *                                          ACCESS_CLASS's verdicts either way. So the tightening is
 *                                          correctness, not coverage, and must not be described as
 *                                          the thing that catches a deleted branch.
 *
 * The cross-check is NOT decorative, and that was checked rather than assumed: mutating the replica
 * itself (`Bpre branch always taken`) fails three tests including `the replica can disagree with
 * the engine, and does not`, and so does deleting the engine's `access` return. It fires on the
 * thing it guards — drift between the counterfactuals and `localiseMechanism` — just not on its own
 * deletion.
 *
 * Cost: ~13s, because it replays every case in every session through the oracle. That is the same
 * work forecast-corpus.test.ts does for one session, and the class cannot be measured any other
 * way — the committed artefacts carry counts, not boards.
 */
import { test, expect } from 'bun:test';
import { readdirSync, existsSync } from 'node:fs';
import { bestTspinLines } from './forecast.ts';
import { cachedForecastMetric } from './oracle-cache.ts';
import { loadCases, runCaseOracle, verifiedIndex } from './verified-prefix.ts';
import type { Board } from './vendor/core/srs.ts';

const H = 40;
const SESSIONS_DIR = `${import.meta.dir}/../../sessions`;
// Discovered, never listed. A hardcoded session list is the failure recorded in
// `new-session-checklist`: the newest session is exactly the one a stale list omits, and every
// member of this class has arrived in one of the three most recent sessions — 2026-08-19 alone
// brought two. A list would have hidden them by construction.
const SESSIONS = readdirSync(SESSIONS_DIR)
  .filter(s => existsSync(`${SESSIONS_DIR}/${s}`)
    && readdirSync(`${SESSIONS_DIR}/${s}`).some(f => f.endsWith('.ttrm')))
  .sort();

type Member = {
  session: string; file: string; round: number; user: string;
  lock: number; step: number; mechanism: string; kind: string;
};

/**
 * The four events this corpus contains, with the verdict each receives. The verdict is part of the
 * pin on purpose: it is what turned this file from a report of a gap into a regression guard on the
 * branch that closed it. The first two read `unattributed`/`self_built` and `placement`/`self_built`
 * until 2026-08-16 — the two ways the model used to answer, recorded in the history above — and are
 * the two halves of the class, which is why they are kept in that order. The last two arrived with
 * 2026-08-19 and were `access` from the moment they were first measured, the branch having landed
 * three days earlier.
 */
const ACCESS_CLASS: Member[] = [
  // A T-spin Single at lock 70 cleared row 33 — `LLLIIII.ZZ`, one open column. The slot is at rows
  // 35-37 and rows 34-39 are bit-identical in A = boards[69] and in B, so nothing was formed:
  // deleting row 33 from A ALONE yields the same 2-line slot [36,36,36,37,35] (best 1 -> 2), where
  // deleting rows 31/32/34 instead gives 0/0/1. The clear removed the lid. The T's own cells sit at
  // B-row 33, outside the slot's 35-37 and its +/-1 margin, so `touches` is false — which is why
  // this half used to fall all the way through to `unattributed`.
  { session: '2026-08-14', file: 'replay-2026-08-14-0.ttrm', round: 4, user: 'yachi',
    lock: 74, step: 70, mechanism: 'access', kind: 'path_opened' },
  // The half that was dangerous. The causing piece is a Z (`spin: 'none'`) at rows 21-23 that cleared
  // row 23; the slot is at rows 24-26 and rows 24-39 are bit-identical either side, so again nothing
  // was formed — A minus row 23 alone gives best 0 -> 2, controls on rows 21/22/24 give 0/0/0. The Z
  // used to be credited anyway, because one of its cells lands at B-row 23, which is slot row 24
  // minus one, and `touches` accepts adjacency. The `access` branch is tested BEFORE `touches`, so
  // the adjacency no longer decides it.
  { session: '2026-08-09', file: 'replay-2026-08-09-6.ttrm', round: 7, user: 'pinglamb',
    lock: 24, step: 20, mechanism: 'access', kind: 'path_opened' },
  // ── 2026-08-19 added TWO, which is the event this file was built to catch ──────────────────────
  // Both are the same shape as the two above and were verified the same way, by re-deriving the
  // counterfactuals rather than by trusting the engine's own verdict:
  //
  //            causing piece   cleared   A    A-cleared   Bpre   target   controls (other rows)
  //   r4/l23   L, spin none    row 35    0    2           0      2        32/33/34/36/37 -> all 0
  //   r6/l32   L, spin none    row 36    0    2           1      2        33/34/35/37/38 -> all 0
  //
  // Read the control column first: deleting ANY other single row gives 0, so what raised
  // availability is that row and not the act of deleting a row — the artefact a bare `clearAlone`
  // could not rule out. And the slot PRE-EXISTED cell for cell: every row below the cleared row is
  // occupancy-identical in A and in B (4 of 4, and 3 of 3), so nothing down there was formed. The
  // clear removed the lid, exactly as for the two above.
  //
  // r6 is the more interesting of the pair and is why `overdetermined` is tested by `>= target` and
  // never by `> 0`: its placement alone reaches 1, so the piece did contribute — just not enough.
  // A rule that credited any non-zero contribution to the placement would have swallowed it.
  //
  // NOTED, NOT EXPLAINED: both are yachi, in the same replay file, two rounds apart, both an L with
  // `spin: 'none'` clearing exactly one row against target 2. Four events is still too few to call
  // that anything, and naming a mechanism for it here is how a coincidence becomes a finding.
  { session: '2026-08-19', file: 'replay-2026-08-19-5.ttrm', round: 4, user: 'yachi',
    lock: 23, step: 22, mechanism: 'access', kind: 'path_opened' },
  { session: '2026-08-19', file: 'replay-2026-08-19-5.ttrm', round: 6, user: 'yachi',
    lock: 32, step: 24, mechanism: 'access', kind: 'path_opened' },
  // ── 2026-09-19 adds the FIFTH, after five sessions that added candidates and no member ────────
  // Derived the same way as the four above, from the counterfactuals rather than the engine:
  //
  //            causing piece   cleared   A    A-cleared   Bpre   target   controls (other rows)
  //   r3/l73   O, spin none    row 20    0    2           0      2        17/18/19/21/22/23 -> all 0
  //
  // The control column rules out the artefact a bare `clearAlone` cannot: deleting any other single
  // row gives 0, so what raised availability is THAT row and not the act of deleting one. The slot
  // pre-existed cell for cell — all 19 rows below the cleared row are occupancy-identical in A and
  // in Bpre — so nothing down there was formed, and the placement alone reaches 0 against target 2,
  // which is why this is `access` and not `overdetermined`.
  //
  // WHAT IT BREAKS is the coincidence the 08-19 pair was NOTED-NOT-EXPLAINED for. Those two were
  // both an L; this is an O. What survives across all five is narrower and duller: yachi (4 of 5),
  // `spin: 'none'`, exactly one row cleared, target 2. Five events is still too few to call even
  // that anything, and it is recorded here for the same reason the pair was — so the next one is
  // read against what actually held rather than against the first shape someone noticed.
  { session: '2026-09-19', file: 'replay-2026-09-19-12.ttrm', round: 3, user: 'yachi',
    lock: 73, step: 71, mechanism: 'access', kind: 'path_opened' },
  // THE SIXTH, and the first to arrive from a session that is not the newest — 2026-09-18 lands
  // before 09-19 in date order. Measured the same way as the five above:
  //
  //            causing piece   cleared   A    A-cleared   Bpre   target   controls (other rows)
  //   r3/l37   S, spin none    row 25    1    2           0      2        22/23/24/26/27/28 ->
  //                                                                       1/0/0/1/1/1, none reaches 2
  //
  // The control column does the same job it does above: deleting any other single row leaves
  // availability below target, so what raised it is THAT row rather than the act of deleting one.
  // All rows below the cleared row are occupancy-identical in A and in Bpre, so nothing down there
  // was formed; the placement alone reaches 0 against target 2, which is why this is `access` and
  // not `overdetermined`. The prefix verifies to lock 90 against a spin at 37, so it is not a
  // prefix-edge artefact.
  //
  // **It breaks the narrow shape the fifth member left standing, on one of its four clauses.**
  // What survived at five was: yachi (4 of 5), `spin: 'none'`, exactly one row cleared, target 2,
  // and — unstated but true of all five — availability rising from ZERO. Here A is 1, not 0: the
  // clear takes it 1 -> 2 rather than 0 -> 2. The other three clauses hold, and yachi is now 5 of
  // 6. The causing piece is an S, where 08-19's two were L and 09-19's an O, so the piece identity
  // continues to be the clause that never held. Six events is still too few to call any of this
  // anything; it is recorded so the seventh is read against what actually held.
  { session: '2026-09-18', file: 'replay-2026-09-18-11.ttrm', round: 3, user: 'yachi',
    lock: 37, step: 34, mechanism: 'access', kind: 'path_opened' },
  // THE SEVENTH, from 2026-10-09 — the sixteenth session in date order AND in arrival, after one
  // session (10-03) that added four candidates and no member. Measured the same way as the six
  // above, from the counterfactuals rather than the engine:
  //
  //            causing piece   cleared   A    A-cleared   Bpre   target   controls (other rows)
  //   r2/l46   S, spin none    row 25    0    2           0      2        22/23/24/26/27/28 -> all 0
  //
  // The cleared row was `LLZZ.SLLZT` in A — one open column, closed by the S. Deleting any other
  // single row leaves availability at 0, so what raised it is THAT row and not the act of deleting
  // one. All 14 rows below the cleared row are occupancy-identical in A and in Bpre, so nothing down
  // there was formed; the placement alone reaches 0 against target 2, which is why this is `access`
  // and not `overdetermined`. The prefix verifies to lock 106 of 111 against a spin at 46, so it is
  // not a prefix-edge artefact.
  //
  // Read against what held at six: yachi (now 6 of 7), `spin: 'none'`, exactly one row cleared,
  // target 2 — all four hold again — and availability rising from ZERO, the clause 09-18 broke, is
  // back (0 -> 2, as in the first five). The piece is an S for the second time (09-18's was too), so
  // the piece identity now has a repeat for the first time — L, L, O, S, S across the five whose
  // piece was recorded. Seven events is still too few to call any of it anything; recorded, as each
  // of the others was, so the eighth is read against what actually held.
  { session: '2026-10-09', file: 'replay-2026-10-09-09.ttrm', round: 2, user: 'yachi',
    lock: 46, step: 45, mechanism: 'access', kind: 'path_opened' },
  // THE EIGHTH, from 2026-11-05 — the twenty-second session in date order AND in arrival, after
  // four sessions (10-12 through 11-01) that added candidates and no member. Measured the same way
  // as the seven above, by a scratch probe that re-derives this file's own counterfactuals on the
  // one record (not committed):
  //
  //            causing piece   cleared   A    A-cleared   Bpre   target   controls (other rows)
  //   r6/l28   T, spin none    row 33    0    2           0      2        30/31/32/34/35/36 ->
  //                                                                       0/0/0/2/0/0
  //
  // The cleared row was `JJJZZ...LL` in A — three open columns, filled by the T laid flat (cells
  // 33,5 33,6 33,7 and 32,6). All 6 rows below the cleared row are occupancy-identical in A and in
  // Bpre, so nothing down there was formed; the placement alone reaches 0 against target 2, which
  // is why this is `access` and not `overdetermined`. The prefix verifies to lock 178 of 183
  // against a spin at 28, so it is not a prefix-edge artefact.
  //
  // **Its control column is the first that does NOT rule out the row-deletion artefact cleanly**:
  // deleting row 34 instead of row 33 ALSO reaches 2 (the other five controls give 0). So for this
  // member "what raised availability is THAT row rather than the act of deleting one" holds against
  // five of the six neighbouring rows and not against the one directly under it. The engine's
  // `access` verdict and this file's own two counterfactuals do not depend on the controls, and
  // both hold; the weaker control is recorded rather than smoothed over.
  //
  // Read against what held at seven: yachi (now 7 of 8), `spin: 'none'`, exactly one row cleared,
  // target 2, availability rising from ZERO — all hold. The causing piece is a T for the first time
  // (L, L, O, S, S, T across the six whose piece was recorded), placed flat with no spin. Eight
  // events is still too few to call any of it anything.
  { session: '2026-11-05', file: 'replay-2026-11-05-08.ttrm', round: 6, user: 'yachi',
    lock: 28, step: 27, mechanism: 'access', kind: 'path_opened' },
  // THE NINTH, from 2026-11-25 — the twenty-seventh session in date order AND in arrival, after
  // three sessions (11-17 through 11-24) that added candidates and no member. Found by the sweep:
  // the engine calls it `access` and this file's replica agrees (the disagreements test passes with
  // it on disk). Unlike the eight above, it was NOT measured by the scratch counterfactual probe on
  // this pass — no causing-piece / control-row table — so nothing here says which piece raised
  // availability or whether the row-deletion controls rule out the artefact. Read against what held
  // at eight: yachi (now 8 of 9). Its lock, 17, is inside the opener window (0-based locks 0-21),
  // the first member there; whether that matters is not measured either.
  { session: '2026-11-25', file: 'replay-2026-11-25-05.ttrm', round: 4, user: 'yachi',
    lock: 17, step: 15, mechanism: 'access', kind: 'path_opened' },
  // THE TENTH, from 2026-11-26 — the twenty-eighth session. Found by the sweep: the engine calls
  // it `access` and this file's replica agrees. Not measured by the scratch counterfactual probe,
  // so nothing here says which piece raised availability. Read against what held at nine:
  // pinglamb (now 2 of 10), the second of his after 2026-08-09's.
  { session: '2026-11-26', file: 'replay-2026-11-26-03.ttrm', round: 9, user: 'pinglamb',
    lock: 24, step: 23, mechanism: 'access', kind: 'path_opened' },
  // THE TENTH, from 2026-11-27 — the twenty-eighth session in date order AND in arrival, pinglamb's
  // second (yachi 8 of 9 before it; his other is 2026-08-09). Found by the sweep: the engine
  // calls it `access` and this file's replica agrees. Like the ninth, NOT measured by the scratch
  // counterfactual probe on this pass. Its lock, 18, is inside the opener window (0-based 0-21).
  { session: '2026-11-27', file: 'replay-2026-11-27-01.ttrm', round: 11, user: 'pinglamb',
    lock: 18, step: 17, mechanism: 'access', kind: 'path_opened' },
];

const key = (m: Member) =>
  `${m.session} ${m.file} r${m.round} ${m.user} lock=${m.lock} step=${m.step} ${m.mechanism}/${m.kind}`;

/** `board` with those rows deleted and the stack shifted down — the same edit `localiseMechanism` makes. */
function withoutRows(board: Board, rows: number[]): Board {
  const out = board.map(r => [...r]) as Board;
  for (const r of [...rows].reverse()) out.splice(r, 1);
  for (let i = 0; i < rows.length; i++) out.unshift(Array(10).fill(null) as never);
  return out;
}

function sweep() {
  const access: Member[] = [];
  const beyondPrefix: Member[] = [];
  const disagreements: string[] = [];
  let localised = 0, clearAlone = 0, formed = 0, overdetermined = 0, pieceBlocked = 0;
  // The two branches this file decides for itself each predict what the engine must already have
  // concluded. Recorded rather than asserted inline, so one drift does not mask the rest of the
  // sweep. This is the only place the counterfactuals and `localiseMechanism` can contradict.
  //
  // `ACCESS` used to be checked as `placement || unattributed` — a disjunction, because before the
  // repair the engine's answer really was either of those depending on `touches`, an irrelevance.
  // It is `access` exactly now: a cross-check that still accepted the two verdicts the repair exists
  // to remove would be strictly weaker than the engine it checks. Measured, not assumed — widening
  // it back SURVIVES the mutation sweep on this corpus, and deleting the engine's `access` branch
  // under the widened version still fails, on ACCESS_CLASS rather than here. So this line is about
  // saying the right thing, not about being the thing that catches a deletion; see MUTATION STATUS.
  const check = (predicted: string, rec: { mechanism?: string }, where: string) => {
    const ok = predicted === 'ACCESS' ? rec.mechanism === 'access' : predicted === rec.mechanism;
    if (!ok) disagreements.push(`${where}: replica says ${predicted}, engine says ${rec.mechanism}`);
  };

  for (const session of SESSIONS) {
    for (const c of loadCases(`${SESSIONS_DIR}/${session}`)) {
      const r = runCaseOracle(c);
      const v = verifiedIndex(r, c.truth);
      if (v < 0) continue;
      for (const rec of cachedForecastMetric(r).records) {
        if (rec.mechanismStep === undefined || rec.mechanism === undefined) continue;
        const t = rec.mechanismStep, j = rec.roofFrom ?? -1, target = rec.availAtSpin;
        if (rec.lockIndex <= v) localised++;
        // the walk halted on the roof; there is no causing step to decompose
        if (t <= j) continue;

        const A = r.boards[t - 1]!, lk = r.locks[t]!;
        const Bpre = A.map(row => [...row]) as Board;
        for (const cc of lk.cells) if (cc.row >= 0 && cc.row < H) Bpre[cc.row]![cc.col] = lk.piece as never;
        const cleared = Bpre.map((row, i) => row.every(x => x !== null) ? i : -1).filter(i => i >= 0);
        if (!cleared.length) continue;                       // nothing was cleared at this step

        // Did the clear alone suffice? This is the whole question the model never asks.
        if (bestTspinLines(withoutRows(A, cleared)) < target) continue;
        if (rec.lockIndex <= v) clearAlone++;
        const where = `${session} ${c.file} r${c.round} ${c.user} lock=${rec.lockIndex} step=${t}`;

        // Branch order is the ENGINE's, not a convenient one: `localiseMechanism` tests Bpre before
        // it tests B, so a step where the placement alone already reached the target never reaches
        // the clear's geometry at all. Those are overdetermined, not misattributed — the clear would
        // also have done it, and crediting the piece is defensible.
        if (bestTspinLines(Bpre) >= target) {
          check('placement', rec, where);
          if (rec.lockIndex <= v) overdetermined++;
          continue;
        }

        if (bestTspinLines(withoutRows(Bpre, cleared)) < target) {
          // The clear alone reaches the target but the placement takes it away again. Not seen in
          // this corpus; counted rather than dropped, so it cannot start happening in silence.
          if (rec.lockIndex <= v) pieceBlocked++;
          continue;
        }

        // "Did the clear FORM the slot" is ASKED OF THE ENGINE, not re-derived here. An earlier
        // draft reimplemented `localiseMechanism`'s strictly-inside geometry, and two mutants
        // proved that a mistake: widening `min < cr < max` to `<=` changed nothing (this corpus has
        // no cleared row on a slot boundary, so the duplicate was untestable), and neutering the
        // replica/engine cross-check changed nothing either. A copy of the engine's geometry cannot
        // disagree with it in a way this corpus can see — the `bfs-cap.ts` lesson. So the only
        // things computed here are the two COUNTERFACTUALS the engine never asks (clearAlone above,
        // Bpre here), and the verdict itself comes from `rec.mechanism`.
        if (rec.mechanism === 'line-clear') { if (rec.lockIndex <= v) formed++; continue; }
        check('ACCESS', rec, where);

        const m: Member = { session, file: c.file, round: c.round, user: c.user,
          lock: rec.lockIndex, step: t, mechanism: rec.mechanism, kind: rec.kind };
        (rec.lockIndex <= v ? access : beyondPrefix).push(m);
      }
    }
  }
  return { access, beyondPrefix, disagreements, localised, clearAlone, formed,
           overdetermined, pieceBlocked };
}

const result = sweep();

test(`the access class is exactly the ${ACCESS_CLASS.length} named events, and the engine calls each \`access\``, () => {
  // Sorted and compared as a SET of keys: an added member, a removed member, a member that moved
  // round or lock, and a member whose verdict changed all fail here. `toEqual` on the strings keeps
  // the failure readable, which matters because the reason lives beside each entry in ACCESS_CLASS.
  expect(result.access.map(key).sort()).toEqual(ACCESS_CLASS.map(key).sort());
  // ...and the list may not be padded with entries the sweep never produced, which is the
  // reciprocal `check_loo.py` keeps for ANNOTATED: an exception satisfied by nothing is stale.
  expect(ACCESS_CLASS.length).toBe(result.access.length);
  // ...and the count the decomposition's own title publishes is the same one, so the two cannot
  // drift apart while both look right.
  expect(ACCESS_CLASS.length).toBe(DECOMP.access);
});

test('the class does not exist beyond the verified prefixes either', () => {
  // If it did, "2 events" would be an artefact of how far the simulator is verified rather than a
  // property of the play, and the count could grow with nothing about the model having changed.
  expect(result.beyondPrefix.map(key)).toEqual([]);
});

/** The decomposition, pinned once so the test NAME can be derived from it.
 *
 *  The title read 「the 18 candidates decompose 10 formed / 4 overdetermined / 4 access」 while the
 *  assertions below had been moved to 20 / 11 / 5 — four numbers of prose beside four that go red,
 *  which is `finesse-counters.test.ts`'s lesson arriving here: a test name cannot fail, so a name
 *  carrying figures is a 冇第二份 figure with a green build next to it. Derived from the same
 *  constants the assertions use, it moves when they do. */
const DECOMP = { clearAlone: 75, formed: 40, overdetermined: 24, access: 11 };

test(`the ${DECOMP.clearAlone} candidates decompose ${DECOMP.formed} formed / `
   + `${DECOMP.overdetermined} overdetermined / ${DECOMP.access} access, and nothing else`, () => {
  // The numbers that make this a finding rather than a curiosity. 13 records corpus-wide are ones
  // the clear ALONE explains; 7 the model credits to the clear because a cleared row lies strictly
  // inside the slot, 2 more are overdetermined (the placement alone also sufficed, so `placement` is
  // a defensible verdict and the engine tests it first), and 4 are the access class. A detector that
  // fired on everything, or on nothing, would look identical in `access` alone — these are its
  // denominator, its true positives and the branch that pre-empts them.
  //
  // 2026-08-19 MOVED ALL OF THESE, and how it moved them is the reassuring part: +4 candidates
  // splitting 2 formed and 2 access, with `overdetermined` and `pieceBlocked` unchanged. The
  // proportion in the access class is essentially flat (2/9 -> 4/13), so the seventh session did not
  // reveal a detector that had been quietly mis-firing — it added members to a class that keeps
  // arriving at roughly the rate it always has. Before this session the decomposition read
  // 5 / 2 / 2 out of 9, and it had been stable across the 2026-08-16 repair.
  //
  // This is also where the branch ORDER is pinned. Placed before the strictly-inside test the same
  // counterfactual reclassifies all 9, i.e. the published numerator; placed after `touches` it
  // reclassifies 1 and leaves the confidently-wrong half alone. `formed` staying 5 is what says the
  // branch went in between.
  //
  // 2026-08-25 adds 2, and BOTH land in `formed` — clearAlone 13 -> 15, formed 7 -> 9, with
  // `overdetermined`, `pieceBlocked` and the access class all unchanged. So `ACCESS_CLASS` holds
  // the same four entries it held before this session, which is the condition under which the
  // mutation score in this file's header is still a statement about the file that exists: the
  // pinned set did not move, so nothing measured against it is void (see CLAUDE.md's rule — a
  // count measured against a pinned SET is void the moment that set changes; this one did not).
  // The access share falls 4/13 -> 4/15 purely by the denominator growing.
  //
  // 2026-09-03 adds 2 more, splitting 1 `formed` and 1 `overdetermined` — clearAlone 15 -> 17,
  // formed 9 -> 10, overdetermined 2 -> 3. `pieceBlocked` and the ACCESS CLASS are both unchanged
  // again, so for the second session running the pinned set did not move and the header's mutation
  // score stays a statement about the file that exists. The access share falls 4/15 -> 4/17, once
  // more purely by the denominator growing: this is the third consecutive session to add
  // candidates without adding a member, which is what "the class keeps arriving at roughly the rate
  // it always has" now rests on — it has NOT arrived in the last two.
  //
  // 2026-09-11 adds 1, and it lands in `overdetermined` — clearAlone 17 -> 18, overdetermined 3 -> 4,
  // with `formed`, `pieceBlocked` and the ACCESS CLASS all unchanged. Fourth consecutive session to
  // add a candidate and no member, so the pinned set has now stood for four sessions and the header's
  // mutation score is still a statement about the file that exists. The access share falls 4/17 ->
  // 4/18, again purely by the denominator. Four sessions is where "it has NOT arrived recently"
  // stops being a gap in the record and starts being the record: the sentence above still may not be
  // upgraded to a rate, because what would falsify it is one member arriving, and nothing here
  // predicts when.
  //
  // 2026-09-17 adds 2, splitting 1 `formed` and 1 `overdetermined` — clearAlone 18 -> 20, formed
  // 10 -> 11, overdetermined 4 -> 5, with `pieceBlocked` and the ACCESS CLASS both unchanged. FIFTH
  // consecutive session to add candidates and no member; the pinned set has now stood for five, so
  // the header's mutation score is still a statement about the file that exists. The access share
  // falls 4/18 -> 4/20 purely by the denominator, the fifth time in a row that is the only thing
  // that moved it. Note what five sessions does NOT license: the share has fallen 4/13 -> 4/20
  // across them, and reading that as the class becoming rarer would be reading a denominator as a
  // rate. The class has arrived 4 times and the honest statement is still that nothing here
  // predicts when it next will.
  //
  // (09-19 and 09-18 each added a member — 4 -> 6 — and the header records both; this trail
  // skipped them, which is recorded rather than back-filled from memory.)
  //
  // 2026-10-03 adds 4, splitting 1 `formed` and 3 `overdetermined` — clearAlone 30 -> 34, formed
  // 15 -> 16, overdetermined 9 -> 12, with `pieceBlocked` and the ACCESS CLASS unchanged at 0 / 6.
  // A 146-round night adding candidates and no member; the access share falls 6/30 -> 6/34 by the
  // denominator alone, and that is all it says. (This line first read 「adds 1 … 30 -> 31」 on the
  // five of the night's twenty replays it was first published on — void with the subset.)
  //
  // 2026-10-09 adds 3, splitting 2 `formed` and 1 ACCESS — clearAlone 34 -> 37, formed 16 -> 18,
  // access 6 -> 7, with `overdetermined` and `pieceBlocked` unchanged at 12 / 0. The access share
  // goes 6/34 -> 7/37, i.e. it barely moves; the member is documented in ACCESS_CLASS.
  //
  // 2026-10-12 adds 2, splitting 1 `formed` and 1 `overdetermined` — clearAlone 37 -> 39, formed
  // 18 -> 19, overdetermined 12 -> 13, with `pieceBlocked` and the ACCESS CLASS unchanged at 0 / 7.
  // The access share falls 7/37 -> 7/39 by the denominator alone.
  //
  // 2026-10-20 adds 1, and it lands in `formed` — clearAlone 39 -> 40, formed 19 -> 20, with
  // `overdetermined`, `pieceBlocked` and the ACCESS CLASS unchanged at 13 / 0 / 7. It is the one
  // mechanism event forecast-corpus.test.ts pins for the session (pinglamb's, verified), so the
  // `formed` numerator and the published `forecast_lineclear` agree there too. The access share
  // falls 7/39 -> 7/40 by the denominator alone, on the corpus's smallest session (30 rounds).
  //
  // 2026-10-22 adds 2, both `formed` — clearAlone 40 -> 42, formed 20 -> 22, with `overdetermined`,
  // `pieceBlocked` and the ACCESS CLASS unchanged at 13 / 0 / 7. They are the two mechanism events
  // forecast-corpus.test.ts pins for the session (both yachi's, in replay-2026-10-22-02). The
  // access share falls 7/40 -> 7/42 by the denominator alone.
  //
  // 2026-10-29 adds 3, all `formed` — clearAlone 42 -> 45, formed 22 -> 25, with `overdetermined`,
  // `pieceBlocked` and the ACCESS CLASS unchanged at 13 / 0 / 7. The session holds seven mechanism
  // events (forecast-corpus.test.ts), and three of them are candidates the clear alone explains.
  // The access share falls 7/42 -> 7/45 by the denominator alone.
  //
  // 2026-11-01 adds 8, splitting 5 `formed` and 3 `overdetermined` — clearAlone 45 -> 53, formed
  // 25 -> 30, overdetermined 13 -> 16, with `pieceBlocked` and the ACCESS CLASS unchanged at 0 / 7 —
  // the largest single-session addition, and the first `overdetermined` since 10-12. The session
  // holds nine mechanism events (forecast-corpus.test.ts); the replica agrees with the engine on all
  // eight candidates. The access share falls 7/45 -> 7/53 by the denominator alone.
  //
  // 2026-11-05 adds 5, splitting 3 `formed`, 1 `overdetermined` and 1 `access` — clearAlone 53 -> 58,
  // formed 30 -> 33, overdetermined 16 -> 17, access 7 -> 8, `pieceBlocked` still 0. The `access`
  // one is ACCESS_CLASS's eighth member (yachi, replay-2026-11-05-08.ttrm r6 lock 28), the first
  // new member since 2026-10-09. The access share moves 7/53 -> 8/58.
  // 2026-11-17 adds 2 `formed` (clearAlone 58 -> 60, formed 33 -> 35); no access member.
  // 2026-11-19 adds 1 `formed` (clearAlone 60 -> 61, formed 35 -> 36); no access member.
  // 2026-11-23 adds 1 `overdetermined` (clearAlone 61 -> 62, overdetermined 17 -> 18); no access member.
  // 2026-11-24 adds 2 `overdetermined` (clearAlone 62 -> 64, overdetermined 18 -> 20); no access member.
  // 2026-11-25 adds 1 `access` (clearAlone 64 -> 65, access 8 -> 9): ACCESS_CLASS's ninth member.
  // 2026-11-26 adds 3, splitting 1 `formed`, 1 `overdetermined` and 1 `access` — clearAlone 65 -> 68,
  // formed 36 -> 37, overdetermined 20 -> 21, access 9 -> 10. The `access` one is ACCESS_CLASS's
  // tenth member (pinglamb, replay-2026-11-26-03.ttrm r9 lock 24).
  // 2026-11-27 adds 1 `access` and 1 `overdetermined` (clearAlone 65 -> 67, overdetermined 20 -> 21, access 9 -> 10): ACCESS_CLASS's tenth member.
  expect(result.clearAlone).toBe(DECOMP.clearAlone);
  expect(result.formed).toBe(DECOMP.formed);
  expect(result.overdetermined).toBe(DECOMP.overdetermined);
  expect(result.formed + result.overdetermined + result.pieceBlocked + result.access.length)
    .toBe(result.clearAlone);
  // Not seen in this corpus, and it must not start silently: the clear suffices, then the piece
  // takes the slot back away. It is a real possibility, not an impossible one.
  expect(result.pieceBlocked).toBe(0);
});

test('the replica can disagree with the engine, and does not', () => {
  // What stops this file being a second implementation that agrees by construction. Each branch
  // above predicts the verdict `localiseMechanism` must already have reached; a drift between the
  // two shows up here rather than silently changing which events land in ACCESS_CLASS. This is the
  // check `bfs-cap.ts` did not have when it printed the same 688 before and after a real change.
  expect(result.disagreements).toEqual([]);
  // and the check must have actually run — over the 20 candidates, not over an empty set
  expect(result.clearAlone).toBeGreaterThan(0);
});

test('the sweep reached the corpus it claims to have swept', () => {
  // Exposure. Every assertion above is over a set that an early `continue` could empty, and an
  // empty set compares equal to an empty expectation — the shape this repo calls a gate that
  // proves nothing while reporting ok. These are REGRESSION PINS in the sense
  // forecast-corpus.test.ts means it: produced by this code, not by an outside oracle.
  // SESSIONS is read off disk (readdirSync above), never listed, so this compares a discovered
  // count against a pin rather than one literal against another — a session arriving fails here,
  // which is the whole job. `localised` is the second half: discovery finding 7 directories says
  // nothing about the sweep having replayed them.
  expect(SESSIONS.length).toBe(32);
  expect(result.localised).toBe(11147);   // 9236 + 360 with 2026-11-26, + 297 with 2026-11-27, + 252 with 2026-12-11, + 461 with 2026-12-12 and 2026-12-13
});
