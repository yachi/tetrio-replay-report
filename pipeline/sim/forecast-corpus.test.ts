/**
 * The metric against real sessions, not a hand-built board.
 *
 * Synthetic fixtures state what the rule SHOULD do on shapes chosen to exercise it. They cannot
 * state what it does on real play, and two rules that agree on every fixture can disagree wildly
 * on a corpus — which is exactly what happened here: the co-occurrence rule and the causal rule
 * agree on most fixtures and differ by 86 events on 2026-07-28 alone.
 *
 * So this pins the counts, per session. They are REGRESSION PINS, not an oracle: they were
 * produced by this code, and the only external authority behind most of them is the wiki
 * definition and the hand-checked boards of 2026-07-28's one surviving event. A change here is
 * not automatically a bug — but it must be a change someone decided to make, not one that
 * arrived with a refactor.
 *
 * ── WIDENED TO EVERY SESSION (2026-08-16) ───────────────────────────────────────────────────────
 * This file hardcoded 2026-07-28 and pinned `unattributed: 0` inside its bucket `toEqual` —
 * deliberately, because 07-28 carries the corpus's only mechanism-established forecast. The
 * consequence nobody intended: the file never saw any OTHER session, including 2026-08-14, whose
 * `unattributed` was then 1. Same failure mode as `forecast-facts.test.ts` defaulting to
 * `DISCOVERED[0]`: a single hardcoded session reads as coverage but is one session six times.
 *
 * 07-28 keeps its dedicated, hand-verified test below — WIDENING MUST NOT TRADE IT AWAY. Every
 * OTHER session's totals/floors/forecasts/mechanism events are pinned the same way `openers.test.ts`
 * pins its per-session tables: literals produced by this code, not re-derived from it at test time,
 * so a regression has to change a committed number rather than the number silently following the
 * code.
 *
 * ── AND THE `unattributed` EXCEPTION IS GONE, BECAUSE THE MODEL WAS REPAIRED (2026-08-16) ────────
 * That 08-14 event was one half of a class `localiseMechanism` had no bucket for: a clear that
 * removed the LID over a slot which already existed rather than forming it. `access` is the fifth
 * `Mechanism` and `path_opened` the fifth `ForecastKind`, so the event is now classified instead of
 * excepted, and `unattributed` is 0 in every session. The named-exception machinery that carried it
 * (`CORPUS_UNATTRIBUTED_GAP` here, `UNATTRIBUTED_STEP_MODEL_GAP` in forecast-facts.test.ts, both
 * derived from `step-model-gap.ts`) is deleted rather than emptied — an exception list satisfied by
 * nothing is the stale-entry failure its own header forbade. `unattributed` stays a PINNED 0 inside
 * the bucket `toEqual` below: the counter is kept because the next gap is what it is for, and 0 is
 * the strongest statement about it available.
 */
import { test, expect, describe } from 'bun:test';
import { existsSync, readdirSync } from 'node:fs';
import { loadCases, runCaseOracle, verifiedIndex } from './verified-prefix.ts';
import { cachedForecastMetric } from './oracle-cache.ts';
import { isVerifiedForecast, type ForecastKind, type FloorOrigin } from './forecast.ts';

const SESSIONS_ROOT = `${import.meta.dir}/../../sessions`;
const SESSION_DIRS = readdirSync(SESSIONS_ROOT, { withFileTypes: true })
  .filter(d => d.isDirectory()).map(d => d.name).sort();
// Narrows to one session for fast iteration, mirroring FORECAST_FACTS in forecast-facts.test.ts.
// An override name that doesn't exist is a real error (typo), not a silent empty run.
const OVERRIDE = process.env.FORECAST_CORPUS_SESSION;
if (OVERRIDE && !SESSION_DIRS.includes(OVERRIDE))
  throw new Error(`FORECAST_CORPUS_SESSION=${OVERRIDE} is not a session under ${SESSIONS_ROOT}`);
const SESSIONS = OVERRIDE ? [OVERRIDE] : SESSION_DIRS;

type Totals = Record<ForecastKind | 'unattributed', number>;
type Floors = Record<FloorOrigin, number>;

const isCSpinTriple = (lk: { piece: string; cleared: number; cells: { col: number; row: number }[] }) => {
  if (lk.piece !== 'T' || lk.cleared !== 3) return false;
  const cols = lk.cells.map(c => c.col), rows = lk.cells.map(c => c.row);
  // vertical T: two columns wide, three rows tall — the shape the wiki diagrams show
  return Math.max(...cols) - Math.min(...cols) === 1 && Math.max(...rows) - Math.min(...rows) === 2;
};

// ONE pass per session over loadCases/runCaseOracle — the C-Spin population and the load-bearing
// counterfactual used to be separate loops re-running the (expensive) oracle a second time; folded
// in here so widening to six sessions doesn't also double the wall clock.
function run(dir: string) {
  const totals: Totals = {
    forecast_garbage: 0, forecast_lineclear: 0, path_opened: 0, self_built: 0, reactive: 0,
    unattributed: 0 };
  const floors: Floors = { 'pre-existed': 0, 'arrived-later': 0, undetermined: 0 };
  const forecasts: string[] = [];
  const mechanismOnly: string[] = [];
  let loadBearingButNotImproved = 0;
  let behindACSpin = 0, counted = 0;
  let casesSeen = 0;
  for (const c of loadCases(dir)) {
    casesSeen++;
    const r = runCaseOracle(c);
    const v = verifiedIndex(r, c.truth);
    if (v < 0) continue;
    for (const rec of cachedForecastMetric(r).records) {
      // Same gate both source loops shared (`run()`'s and the C-Spin test's own): everything below
      // is scoped to the verified prefix. Folding the C-Spin scan in under it, rather than before
      // it, is what keeps `behindACSpin`/`counted` identical to the two-loop original.
      if (rec.lockIndex > v) continue;
      totals[rec.kind as ForecastKind]!++;
      floors[rec.floorOrigin!]++;
      if (rec.mechanism === 'unattributed') totals.unattributed!++;
      if (rec.kind === 'forecast_garbage' || rec.kind === 'forecast_lineclear')
        mechanismOnly.push(`${c.user} ${c.file} r${c.round} lock ${rec.lockIndex} ${rec.kind} `
          + `floor ${rec.floorOrigin} from ${rec.floorFrom} roof ${rec.roofFrom}`);
      if (isVerifiedForecast(rec))
        forecasts.push(`${c.user} ${c.file} r${c.round} lock ${rec.lockIndex} ${rec.kind} `
          + `roof ${rec.roofFrom} ${rec.availAtRoof}->${rec.availAtSpin}`);
      // the execution-time counterfactual firing on an event the scalar gate called reactive
      if (rec.kind === 'reactive' && rec.garbageLoadBearing) loadBearingButNotImproved++;
      if (rec.roofFrom !== null) {
        let hit = false;
        for (let t = rec.roofFrom + 1; t < rec.lockIndex; t++) if (isCSpinTriple(r.locks[t]!)) hit = true;
        if (hit) {
          behindACSpin++;
          if (isVerifiedForecast(rec)) counted++;
        }
      }
    }
  }
  return { totals, floors, forecasts, mechanismOnly, loadBearingButNotImproved,
           behindACSpin, counted, casesSeen };
}

// Regression pins. Every session's own audit trail lives beside its entry; 2026-07-28's is the
// richest because it is the one hand-verified event in the corpus (see the dedicated test below).
//
// `path_opened` and the two `self_built` values it moved arrived on 2026-08-16 with the `access`
// mechanism. The whole corpus-wide effect is TWO records — 08-09 (was `self_built`, the confidently
// wrong half) and 08-14 (was `self_built` with mechanism `unattributed`, the honest half) — so every
// other cell here is byte-identical to what it was before, which is the control on the change.
const PINNED_TOTALS: Record<string, Totals> = {
  '2026-07-22': { forecast_garbage: 0, forecast_lineclear: 1, path_opened: 0, self_built: 354, reactive: 424, unattributed: 0 },
  '2026-07-24': { forecast_garbage: 0, forecast_lineclear: 1, path_opened: 0, self_built: 228, reactive: 306, unattributed: 0 },
  // Re-blessed 2026-08-12 for the ORACLE board source (runCaseOracle, verified prefix 24.8% -> 92.3%).
  // Every bucket grew (reactive 121 -> 306, self_built 169 -> 295); forecast_lineclear 1 -> 2 because the
  // longer prefix reaches a SECOND mechanism event, `yachi 07-28-4 r2 lock 29`, which SURVIVES all four
  // clauses (next test) — the hand-sim never reached it.
  '2026-07-28': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 0, self_built: 295, reactive: 306, unattributed: 0 },
  '2026-08-01': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 0, self_built: 267, reactive: 327, unattributed: 0 },
  // path_opened: 1 / self_built 232 -> 231. `replay-2026-08-09-6.ttrm` r7 pinglamb lock 24: a Z that
  // cleared row 23 opened a slot at rows 24-26 it did not build, and was credited `placement` purely
  // because a lock cell at B-row 23 satisfies `touches`. This is the half a `unattributed` counter
  // could never see, and it was published as 「玩家自己落嗰隻棋整出嚟」.
  '2026-08-09': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 1, self_built: 231, reactive: 312, unattributed: 0 },
  // path_opened: 1 / self_built 404 -> 403 / unattributed 1 -> 0. `replay-2026-08-14-0.ttrm` r4 yachi
  // lock 74: the same class with the piece NOT touching, so it used to fall through to `unattributed`
  // and was the corpus's only entry in that bucket.
  '2026-08-14': { forecast_garbage: 0, forecast_lineclear: 1, path_opened: 1, self_built: 403, reactive: 462, unattributed: 0 },
  '2026-08-19': { forecast_garbage: 0, forecast_lineclear: 3, path_opened: 2, self_built: 344, reactive: 370, unattributed: 0 },
  '2026-08-25': { forecast_garbage: 0, forecast_lineclear: 3, path_opened: 0, self_built: 387, reactive: 474, unattributed: 0 },
  '2026-09-03': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 0, self_built: 218, reactive: 284, unattributed: 0 },
  '2026-09-10': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 0, self_built: 252, reactive: 346, unattributed: 0 },
  // The corpus's first session with forecast_lineclear 0: not one candidate reaches even the
  // mechanism stage (PINNED_MECHANISM_ONLY below is empty, which no earlier session's is). A zero
  // here is a measurement, not a refactor that stopped looking — `behindACSpin` 61 and the 590
  // attributed events below are the population that says the sweep ran.
  '2026-09-11': { forecast_garbage: 0, forecast_lineclear: 0, path_opened: 0, self_built: 276, reactive: 314, unattributed: 0 },
  // Back to one candidate after 09-11's none — so the zero there was a session and not a change of
  // instrument, which is what a single zero could never settle on its own.
  '2026-09-17': { forecast_garbage: 0, forecast_lineclear: 1, path_opened: 0, self_built: 219, reactive: 288, unattributed: 0 },
  // `unattributed: 1` is the same-frame double lock — see UNATTRIBUTED in forecast-facts.test.ts
  // for why the step model cannot attribute it and why the verdict is the honest bucket.
  '2026-09-18': { forecast_garbage: 0, forecast_lineclear: 3, path_opened: 1, self_built: 566, reactive: 709, unattributed: 0 },
  '2026-09-19': { forecast_garbage: 0, forecast_lineclear: 4, path_opened: 1, self_built: 737, reactive: 827, unattributed: 1 },
  '2026-10-03': { forecast_garbage: 0, forecast_lineclear: 3, path_opened: 0, self_built: 713, reactive: 866, unattributed: 0 },
  // `path_opened: 1` is the seventh ACCESS_CLASS member (yachi replay-2026-10-09-09.ttrm r2 lock
  // 46) — traced in forecast-access-class.test.ts and pinned per player in forecast-facts.test.ts.
  '2026-10-09': { forecast_garbage: 0, forecast_lineclear: 4, path_opened: 1, self_built: 540, reactive: 573, unattributed: 0 },
  // No path_opened and nothing unattributed: ACCESS_CLASS stays at seven members.
  '2026-10-12': { forecast_garbage: 0, forecast_lineclear: 3, path_opened: 0, self_built: 246, reactive: 323, unattributed: 0 },
  // The corpus's smallest session (60 player-rounds): one mechanism event, pinglamb's, and it is
  // verified. No path_opened and nothing unattributed: ACCESS_CLASS stays at seven members.
  '2026-10-20': { forecast_garbage: 0, forecast_lineclear: 1, path_opened: 0, self_built: 155, reactive: 196, unattributed: 0 },
  // Two mechanism events, both yachi's, both in one file. No path_opened and nothing unattributed:
  // ACCESS_CLASS stays at seven members.
  '2026-10-22': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 0, self_built: 247, reactive: 342, unattributed: 0 },
  // Seven mechanism events (yachi 5, pinglamb 2) — the most since 10-03. No path_opened and nothing
  // unattributed: ACCESS_CLASS stays at seven members.
  '2026-10-29': { forecast_garbage: 0, forecast_lineclear: 7, path_opened: 0, self_built: 294, reactive: 375, unattributed: 0 },
  // Nine mechanism events (yachi 8, pinglamb 1) — the most of any session (10-29's seven was the
  // previous high), on the corpus's third-largest night. No path_opened and nothing
  // unattributed: ACCESS_CLASS stays at seven members.
  '2026-11-01': { forecast_garbage: 0, forecast_lineclear: 9, path_opened: 0, self_built: 593, reactive: 736, unattributed: 0 },
  // Three mechanism events, all yachi's, and ONE path_opened — the first since 2026-10-09, yachi's
  // replay-2026-11-05-08.ttrm r6 lock 28, which is ACCESS_CLASS's eighth member
  // (forecast-access-class.test.ts). Nothing unattributed.
  '2026-11-05': { forecast_garbage: 0, forecast_lineclear: 3, path_opened: 1, self_built: 328, reactive: 397, unattributed: 0 },
  // Two mechanism events, one each (pinglamb's 02 r4, yachi's 02 r6); no path_opened, nothing
  // unattributed. Re-derived from sessions/2026-11-17/sim/ via the test's own sweep.
  '2026-11-17': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 0, self_built: 95, reactive: 125, unattributed: 0 },
  // Two mechanism events, one each (pinglamb's 02 r1, yachi's 04 r17); no path_opened, nothing
  // unattributed. Re-derived from sessions/2026-11-19/sim/ via the test's own sweep.
  '2026-11-19': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 0, self_built: 202, reactive: 231, unattributed: 0 },
  // Two mechanism events, one each (pinglamb's 04 r6, yachi's 04 r8), both with an undetermined
  // floor; no path_opened, nothing unattributed. Re-derived via the test's own sweep.
  '2026-11-23': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 0, self_built: 350, reactive: 462, unattributed: 0 },
  // One mechanism event (yachi's 06 r6), floor pre-existed, and it is a verified forecast; no path_opened,
  // nothing unattributed. Re-derived via the test's own sweep.
  '2026-11-24': { forecast_garbage: 0, forecast_lineclear: 1, path_opened: 0, self_built: 310, reactive: 405, unattributed: 0 },
  // Two mechanism events, both yachi's (01 r12 floor undetermined, 04 r2 floor pre-existed and verified);
  // ONE path_opened (yachi 05 r4 lock 17, ACCESS_CLASS's ninth member), nothing unattributed.
  '2026-11-25': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 1, self_built: 309, reactive: 398, unattributed: 0 },
  // Two mechanism events, both yachi's (01 r3 and 05 r10), both floors pre-existed; ONE path_opened.
  // Nothing unattributed. Re-derived via the test's own sweep.
  '2026-11-26': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 1, self_built: 357, reactive: 429, unattributed: 0 },
  // Two mechanism events (pinglamb 01 r12, yachi 02 r5); ONE path_opened (pinglamb 01 r11 lock 18, ACCESS_CLASS's tenth member); nothing unattributed.
  '2026-11-27': { forecast_garbage: 0, forecast_lineclear: 2, path_opened: 1, self_built: 294, reactive: 359, unattributed: 0 },
  '2026-12-11': { forecast_garbage: 0, forecast_lineclear: 0, path_opened: 0, self_built: 252, reactive: 296, unattributed: 0 },
  '2026-12-12': { forecast_garbage: 0, forecast_lineclear: 7, path_opened: 0, self_built: 534, reactive: 646, unattributed: 0 },
  '2026-12-13': { forecast_garbage: 0, forecast_lineclear: 3, path_opened: 0, self_built: 458, reactive: 650, unattributed: 0 },
};

const PINNED_FLOORS: Record<string, Floors> = {
  '2026-07-22': { 'pre-existed': 646, 'arrived-later': 81, undetermined: 52 },
  '2026-07-24': { 'pre-existed': 452, 'arrived-later': 46, undetermined: 37 },
  // "clause 2 is decidable for all but three of the 2026-07-28 events" is the historical framing:
  // undetermined rose 9 -> 46 (share 3.0% -> 7.6%) under the same 2026-08-12 re-blessing above, partly
  // the longer prefix reaching more garbage-heavy late boards, partly the oracle's RNG garbage-hole
  // columns making some garbage-straddled events genuinely undecidable.
  '2026-07-28': { 'pre-existed': 504, 'arrived-later': 53, undetermined: 46 },
  '2026-08-01': { 'pre-existed': 508, 'arrived-later': 47, undetermined: 41 },
  '2026-08-09': { 'pre-existed': 449, 'arrived-later': 55, undetermined: 42 },
  '2026-08-14': { 'pre-existed': 714, 'arrived-later': 84, undetermined: 69 },
  '2026-08-19': { 'pre-existed': 583, 'arrived-later': 77, undetermined: 59 },
  '2026-08-25': { 'pre-existed': 718, 'arrived-later': 64, undetermined: 82 },
  '2026-09-03': { 'pre-existed': 412, 'arrived-later': 41, undetermined: 51 },
  '2026-09-10': { 'pre-existed': 515, 'arrived-later': 44, undetermined: 41 },
  '2026-09-11': { 'pre-existed': 492, 'arrived-later': 47, undetermined: 51 },
  '2026-09-17': { 'pre-existed': 417, 'arrived-later': 39, undetermined: 52 },
  '2026-09-18': { 'pre-existed': 1054, 'arrived-later': 121, undetermined: 104 },
  '2026-09-19': { 'pre-existed': 1307, 'arrived-later': 141, undetermined: 121 },
  '2026-10-03': { 'pre-existed': 1321, 'arrived-later': 142, undetermined: 119 },
  '2026-10-09': { 'pre-existed': 911, 'arrived-later': 136, undetermined: 71 },
  '2026-10-12': { 'pre-existed': 475, 'arrived-later': 48, undetermined: 49 },
  '2026-10-20': { 'pre-existed': 293, 'arrived-later': 36, undetermined: 23 },
  '2026-10-22': { 'pre-existed': 492, 'arrived-later': 52, undetermined: 47 },
  '2026-10-29': { 'pre-existed': 566, 'arrived-later': 53, undetermined: 57 },
  '2026-11-01': { 'pre-existed': 1120, 'arrived-later': 112, undetermined: 106 },
  '2026-11-05': { 'pre-existed': 604, 'arrived-later': 58, undetermined: 67 },
  '2026-11-17': { 'pre-existed': 187, 'arrived-later': 19, undetermined: 16 },
  '2026-11-19': { 'pre-existed': 359, 'arrived-later': 45, undetermined: 31 },
  '2026-11-23': { 'pre-existed': 684, 'arrived-later': 67, undetermined: 63 },
  '2026-11-24': { 'pre-existed': 615, 'arrived-later': 51, undetermined: 50 },
  '2026-11-25': { 'pre-existed': 589, 'arrived-later': 70, undetermined: 51 },
  '2026-11-26': { 'pre-existed': 666, 'arrived-later': 60, undetermined: 63 },
  '2026-11-27': { 'pre-existed': 548, 'arrived-later': 52, undetermined: 56 },
  '2026-12-11': { 'pre-existed': 467, 'arrived-later': 46, undetermined: 35 },
  '2026-12-12': { 'pre-existed': 1006, 'arrived-later': 95, undetermined: 86 },
  '2026-12-13': { 'pre-existed': 936, 'arrived-later': 87, undetermined: 88 },
};

// Population of "a T-spin trailing a C-Spin triple" per session — pinned alongside the verdict so a
// refactor that stopped FINDING C-Spins can't pass vacuously on an empty set. `counted` (the verdict
// that matters) is 0 in every session: no such T-spin is ever counted as a forecast.
const PINNED_CSPIN: Record<string, number> = {
  '2026-07-22': 109, '2026-07-24': 64, '2026-07-28': 89, '2026-08-01': 68, '2026-08-09': 64, '2026-08-14': 109,
  '2026-08-19': 80, '2026-08-25': 102, '2026-09-03': 57, '2026-09-10': 88,
  '2026-09-11': 61, '2026-09-17': 52, '2026-09-18': 146, '2026-09-19': 177,
  '2026-10-03': 176, '2026-10-09': 154, '2026-10-12': 73, '2026-10-20': 35,
  '2026-10-22': 84, '2026-10-29': 82, '2026-11-01': 166, '2026-11-05': 92, '2026-11-17': 28, '2026-11-19': 53, '2026-11-23': 108, '2026-11-24': 97,
  '2026-11-25': 88,
  '2026-11-26': 94,
  '2026-11-27': 91,
  '2026-12-11': 74,
  '2026-12-12': 159,
  '2026-12-13': 139,
};

/** Reactive events on which the EXECUTION-TIME garbage counterfactual fires, per session.
 *
 *  Thirteen sessions read 0 here and the assertion was a bare `toBe(0)`: in every session, no
 *  executed spin's clause 4 verdict flipped when only garbage that arrived after the roof was
 *  removed. **2026-09-18 is the first session where one does**, so the bare zero became a pinned
 *  table rather than a bound — following DT_ORDER_IN_OPENER, a second instance has to be traced
 *  rather than absorbed under a `<= 1`.
 *
 *  The event: `yachi replay-2026-09-18-10.ttrm r5 lock 21`, roof 10, `availAtRoof` 1 ->
 *  `availAtSpin` 1, floor `arrived-later`. The prefix verifies to lock 43, twice the spin's
 *  index, so it is not a prefix-edge artefact.
 *
 *  WHY THE TWO DISAGREE, which is the part worth keeping. The scalar gate compares COUNTS of
 *  available lines at roof and at spin, and here the count does not move: 1 -> 1. The
 *  counterfactual asks whether deleting post-roof garbage flips the verdict, and it does. Both
 *  are right: garbage SUBSTITUTED for the available line rather than adding one, so the count is
 *  unchanged while the line that makes the spin work is a different, garbage-derived line. A
 *  scalar over a count cannot see a substitution — which is the same structural blindness
 *  CLAUDE.md records for `check_equiv_coverage`'s percentage, arriving here on a different
 *  quantity. The event stays classified `reactive`; nothing about the metric is changed by
 *  recording it, and the disagreement is the finding rather than a defect in either check. */
const PINNED_LOAD_BEARING: Record<string, number> = {
  '2026-09-18': 1,
};

const PINNED_FORECASTS: Record<string, string[]> = {
  '2026-07-22': ['yachi replay-2026-07-22-10.ttrm r0 lock 99 forecast_lineclear roof 96 0->2'],
  '2026-07-24': ['pinglamb replay-2026-07-24-4.ttrm r4 lock 105 forecast_lineclear roof 100 0->2'],
  '2026-07-28': ['yachi replay-2026-07-28-4.ttrm r2 lock 29 forecast_lineclear roof 23 0->2'],
  '2026-08-01': [
    'yachi replay-2026-08-01-4.ttrm r4 lock 39 forecast_lineclear roof 35 0->1',
    'yachi replay-2026-08-01-7.ttrm r4 lock 136 forecast_lineclear roof 130 0->2',
  ],
  '2026-08-09': ['pinglamb replay-2026-08-09-3.ttrm r8 lock 109 forecast_lineclear roof 100 0->2'],
  // 0 verified forecasts: 08-14's one mechanism event below is rejected at clause 2/4. Not to be
  // confused with that session's `path_opened` event, which is a different lock and never was a
  // forecast candidate — forecast-facts.test.ts traces both.
  '2026-08-14': [],
  // 0 verified forecasts: both `pre-existed` mechanism events below (lock 35, lock 38) are
  // rejected at clause 4; the third mechanism event (lock 43) is rejected earlier at clause 2
  // (floor undetermined).
  '2026-08-19': [],
  // 1 verified forecast, the first since 08-09 — 08-14 and 08-19 both had none. The other two
  // mechanism events below are rejected: lock 211 at clause 2 (floor undetermined), lock 14 at
  // clause 4.
  '2026-08-25': ['yachi replay-2026-08-25-06.ttrm r3 lock 41 forecast_lineclear roof 37 0->2'],
  // 1 verified forecast — pinglamb's third of the corpus's eight, after 07-24 and 08-09. The
  // other mechanism event (lock 59) is rejected at clause 2 with the floor undetermined.
  '2026-09-03': ['pinglamb replay-2026-09-03-03.ttrm r3 lock 35 forecast_lineclear roof 29 1->2'],
  '2026-09-10': ['yachi replay-2026-09-10-02.ttrm r2 lock 36 forecast_lineclear roof 33 0->2'],
  // 0 verified forecasts, and unlike 08-14 and 08-19 not because the candidates were REJECTED:
  // there are none to reject. See PINNED_MECHANISM_ONLY.
  '2026-09-11': [],
  // 0 again, but for 08-14's reason rather than 09-11's: there IS a mechanism event and it is
  // rejected downstream. The two adjacent zeroes therefore have different causes, which is why
  // this table and PINNED_MECHANISM_ONLY are kept separate — a session's entry being empty here
  // says nothing on its own about whether anything was looked at.
  '2026-09-17': [],
  // THREE verified forecasts — the most any session has produced, past 08-01's two — and the
  // first time a single session has supplied one for each player and then a second for one of
  // them. Four mechanism events, three surviving every clause; the fourth (lock 63 in
  // replay-2026-09-19-01.ttrm r1) is the only rejection. Two things to keep the reading honest.
  // The session is 300 player-rounds against 09-17's 98, so 3 here and 0 there is 1.0% against
  // 0% of rounds and NOT a change in kind; and the corpus rate the report prints is still the
  // per-T-spin one (2/815 and 1/754), which is where this lands as 0.2% and 0.1%. A count of
  // three in the largest session is what the previous twelve already predicted, not a new
  // phenomenon.
  // 1 verified forecast of 3 mechanism events. The other two are rejected at clause 4.
  '2026-09-18': [
    'pinglamb replay-2026-09-18-14.ttrm r2 lock 22 forecast_lineclear roof 20 0->2',
  ],
  '2026-09-19': [
    'pinglamb replay-2026-09-19-08.ttrm r1 lock 65 forecast_lineclear roof 60 0->1',
    'yachi replay-2026-09-19-08.ttrm r1 lock 58 forecast_lineclear roof 56 0->2',
    'pinglamb replay-2026-09-19-14.ttrm r7 lock 76 forecast_lineclear roof 74 0->2',
  ],
  // TWO verified forecasts of THREE mechanism events, one per player, both `floor pre-existed from
  // -1`, both 0->2 — and both in m16/m17, the two matches the five-replay subset this session was
  // first published on held. The third mechanism event (yachi replay-2026-10-03-08.ttrm r3 lock
  // 101, floor pre-existed from 86, roof 98) is rejected by CLAUSE 4 alone — the clear that closed
  // its gap was itself a T-spin (forecast-facts.json's `rejected_by.closing_clear_was_spin` 1),
  // not clause 2. On 292 player-rounds two is 0.7% of rounds, below 09-19's 1.0%. (This entry
  // first read 「every candidate survives every clause … 2.8% of rounds, the highest per-round rate
  // in the corpus」 on the subset's 72 player-rounds; both halves are void with the full night.)
  '2026-10-03': [
    'yachi replay-2026-10-03-16.ttrm r5 lock 89 forecast_lineclear roof 85 0->2',
    'pinglamb replay-2026-10-03-17.ttrm r0 lock 57 forecast_lineclear roof 55 0->2',
  ],
  // TWO verified forecasts of FOUR mechanism events, one per player, both `floor pre-existed from
  // -1`. The two rejections are both CLAUSE 2 and both pinglamb's (forecast-facts.json
  // `rejected_by` floor_arrived_later 1, floor_undecidable 1): replay-2026-10-09-01.ttrm r5 lock
  // 14, whose floor ARRIVED LATER than the roof at lock 6 (availAtRoof 1 -> 2), and
  // replay-2026-10-09-02.ttrm r0 lock 55, floor undetermined — that round's prefix verifies only to
  // lock 59, four locks past the spin, so the undecidable floor sits near the prefix edge and is
  // read as an instrument limit, not as play. yachi's lock 59 is 0->1 (a one-line spin), the third
  // 0->1 verified forecast, after 08-01's yachi and 09-19's pinglamb entries above. Audited as the other
  // sessions' are — each event's clause verdict read off the record and reconciled against the
  // artefact's own `rejected_by`; the boards were NOT hand-checked cell by cell, which only
  // 2026-07-28's event has been. On 204 player-rounds two is 1.0% of rounds, level with 09-19.
  '2026-10-09': [
    'pinglamb replay-2026-10-09-01.ttrm r5 lock 38 forecast_lineclear roof 35 0->2',
    'yachi replay-2026-10-09-05.ttrm r2 lock 59 forecast_lineclear roof 57 0->1',
  ],
  // TWO verified forecasts of THREE mechanism events, all three yachi's and the two verified ones
  // in the same match file (replay-2026-10-12-01.ttrm, rounds 0 and 2), both `floor pre-existed
  // from -1`. Round 0's is 1->2 — availability already 1 at the roof — the corpus's second
  // verified forecast of that shape after 09-03's pinglamb entry above; round 2's is 0->2. The
  // third mechanism event (replay-2026-10-12-04.ttrm r5 lock 71, roof 64) is rejected with its
  // floor UNDETERMINED and the clear that closed its gap itself a T-spin (forecast-facts.json
  // `rejected_by.floor_undecidable_and_closing_clear_was_spin` 1, `clause2_undecided` 1) — the
  // second rejection on both clauses at once, after 08-25's yachi. None sits near a prefix edge:
  // the three rounds verify to locks 133, 158 and 138, against spins at 75, 132 and 71. pinglamb
  // has no mechanism event at all (as at 09-17, and as both players at 09-11). Audited
  // as the other sessions' are — each event's clause verdict read off the record and reconciled
  // against the artefact's own `rejected_by`; the boards were NOT hand-checked cell by cell. On
  // 110 player-rounds two is 1.8% of rounds.
  '2026-10-12': [
    'yachi replay-2026-10-12-01.ttrm r0 lock 75 forecast_lineclear roof 73 1->2',
    'yachi replay-2026-10-12-01.ttrm r2 lock 132 forecast_lineclear roof 128 0->2',
  ],
  // ONE verified forecast of ONE mechanism event — pinglamb's, `floor pre-existed from -1`, 0->2,
  // the first session since 09-10 where every mechanism event is verified (forecast-facts.json
  // `rejected_by.counted` 1, every rejection bucket 0, `clause2_undecided` 0). The spin is at lock
  // 24 of a round whose prefix verifies to lock 26 with `after: "end"`, i.e. the WHOLE round is
  // verified and the round is simply 27 locks long — so it is near the end of the round, not near
  // a prefix edge. yachi has no mechanism event at all (as at 10-12 pinglamb had none). Audited
  // as the other sessions' are — the clause verdict read off the record and reconciled against the
  // artefact's own `rejected_by`; the board was NOT hand-checked cell by cell. On 60 player-rounds
  // one is 1.6% of rounds, the corpus's smallest denominator.
  '2026-10-20': [
    'pinglamb replay-2026-10-20-03.ttrm r3 lock 24 forecast_lineclear roof 22 0->2',
  ],
  // Two mechanism events, both yachi's in replay-2026-10-22-02 (PINNED_MECHANISM_ONLY below), and
  // only r2's is a verified forecast; r6's is rejected by the artefact's own `rejected_by`. Audited
  // as 10-20's was — the verdict read off the record, the board NOT hand-checked cell by cell.
  '2026-10-22': [
    'yachi replay-2026-10-22-02.ttrm r2 lock 19 forecast_lineclear roof 15 0->2',
  ],
  // Four of the seven mechanism events are verified forecasts (yachi 3, pinglamb 1) — the four whose
  // floor pre-existed; the two `undetermined` floors and the one `arrived-later` are rejected at
  // clause 2. Audited as 10-22's were — the
  // verdict read off the record, the board NOT hand-checked cell by cell.
  '2026-10-29': [
    'pinglamb replay-2026-10-29-01.ttrm r1 lock 53 forecast_lineclear roof 47 1->2',
    'yachi replay-2026-10-29-01.ttrm r4 lock 32 forecast_lineclear roof 29 0->2',
    'yachi replay-2026-10-29-07.ttrm r2 lock 162 forecast_lineclear roof 155 0->1',
    'yachi replay-2026-10-29-07.ttrm r5 lock 145 forecast_lineclear roof 143 0->2',
  ],
  // TWO verified forecasts of NINE mechanism events, one per player, both `floor pre-existed`.
  // yachi's other seven are all rejected, reconciled against forecast-facts.json's own `rejected_by`
  // (counted 1, closing_clear_was_spin 3, floor_arrived_later_and_closing_clear_was_spin 1,
  // floor_undecidable 3): his three other pre-existed floors (05 r2, 14 r2, 18 r5) by CLAUSE 4
  // alone — the clear that closed the gap was itself a T-spin; 06 r5 on both clauses (floor arrived
  // later AND closing clear a spin); and the three `undetermined` floors (07 r0, 08 r5, 17 r5) at
  // clause 2. pinglamb's is 0->1, a one-line spin. Audited as 10-29's were — the verdict read off the
  // record, the board NOT hand-checked cell by cell. On 260 player-rounds two is 0.7% of rounds.
  '2026-11-01': [
    'yachi replay-2026-11-01-08.ttrm r1 lock 45 forecast_lineclear roof 43 0->2',
    'pinglamb replay-2026-11-01-18.ttrm r1 lock 97 forecast_lineclear roof 94 0->1',
  ],
  // NONE of THREE mechanism events, all yachi's, reconciled against forecast-facts.json's own
  // `rejected_by` (closing_clear_was_spin 1, floor_undecidable_and_closing_clear_was_spin 2): the
  // pre-existed floor (05 r2) by CLAUSE 4 alone — the clear that closed the gap was itself a T-spin —
  // and the two `undetermined` floors (03 r0, 03 r2) at clause 2 AND clause 4. Read off the record,
  // the boards NOT hand-checked cell by cell.
  '2026-11-05': [],
  // ONE of two mechanism events: pinglamb's, verified (forecast-facts.json `forecast_total` 1).
  // yachi's other one is rejected by clause 4 AND an undecidable floor (`rejected_by`
  // floor_undecidable_and_closing_clear_was_spin 1).
  '2026-11-17': ['pinglamb replay-2026-11-17-02.ttrm r4 lock 85 forecast_lineclear roof 81 0->1'],
  // ONE of two mechanism events: pinglamb's, verified (forecast-facts.json `forecast_total` 1, yachi's 0).
  '2026-11-19': ['pinglamb replay-2026-11-19-02.ttrm r1 lock 31 forecast_lineclear roof 23 0->2'],
  // NONE of two mechanism events (both floors undetermined, pinglamb's 04 r6 and yachi's 04 r8).
  '2026-11-23': [],
  // ONE of one mechanism event: yachi's, verified (forecast-facts.json `forecast_total` 1, pinglamb's 0).
  '2026-11-24': ['yachi replay-2026-11-24-06.ttrm r6 lock 29 forecast_lineclear roof 18 0->2'],
  // ONE of two mechanism events: yachi's 04 r2, verified (forecast-facts.json yachi `forecast_total` 1, pinglamb's 0).
  '2026-11-25': ['yachi replay-2026-11-25-04.ttrm r2 lock 72 forecast_lineclear roof 65 0->2'],
  // ONE of two mechanism events: yachi's 01 r3, verified. 05 r10 is mechanism-only.
  '2026-11-26': ['yachi replay-2026-11-26-01.ttrm r3 lock 131 forecast_lineclear roof 128 0->2'],
  // TWO of two mechanism events, both verified: pinglamb's 01 r12 and yachi's 02 r5 (forecast-facts.json `forecast_total` 1 each).
  '2026-11-27': [
    'pinglamb replay-2026-11-27-01.ttrm r12 lock 109 forecast_lineclear roof 105 0->2',
    'yachi replay-2026-11-27-02.ttrm r5 lock 85 forecast_lineclear roof 83 0->2',
  ],
  '2026-12-11': [],
  '2026-12-12': [
    'yachi replay-2026-12-12-06.ttrm r12 lock 80 forecast_lineclear roof 77 0->2',
    'yachi replay-2026-12-12-07.ttrm r8 lock 39 forecast_lineclear roof 34 0->2',
    'pinglamb replay-2026-12-12-07.ttrm r12 lock 44 forecast_lineclear roof 41 0->2',
  ],
  '2026-12-13': [
    'yachi replay-2026-12-13-02.ttrm r9 lock 20 forecast_lineclear roof 15 0->2',
    'pinglamb replay-2026-12-13-03.ttrm r9 lock 242 forecast_lineclear roof 233 0->2',
  ],
};

const PINNED_MECHANISM_ONLY: Record<string, string[]> = {
  '2026-07-22': ['yachi replay-2026-07-22-10.ttrm r0 lock 99 forecast_lineclear floor pre-existed from -1 roof 96'],
  '2026-07-24': ['pinglamb replay-2026-07-24-4.ttrm r4 lock 105 forecast_lineclear floor pre-existed from -1 roof 100'],
  '2026-07-28': [
    'yachi replay-2026-07-28-4.ttrm r2 lock 29 forecast_lineclear floor pre-existed from 22 roof 23',
    'pinglamb replay-2026-07-28-6.ttrm r5 lock 32 forecast_lineclear floor arrived-later from -1 roof 19',
  ],
  '2026-08-01': [
    'yachi replay-2026-08-01-4.ttrm r4 lock 39 forecast_lineclear floor pre-existed from -1 roof 35',
    'yachi replay-2026-08-01-7.ttrm r4 lock 136 forecast_lineclear floor pre-existed from 129 roof 130',
  ],
  '2026-08-09': [
    'pinglamb replay-2026-08-09-3.ttrm r8 lock 109 forecast_lineclear floor pre-existed from -1 roof 100',
    'yachi replay-2026-08-09-6.ttrm r6 lock 213 forecast_lineclear floor pre-existed from 191 roof 207',
  ],
  '2026-08-14': ['yachi replay-2026-08-14-2.ttrm r3 lock 18 forecast_lineclear floor pre-existed from 3 roof 12'],
  '2026-08-19': [
    'yachi replay-2026-08-19-1.ttrm r5 lock 35 forecast_lineclear floor pre-existed from 20 roof 26',
    'yachi replay-2026-08-19-10.ttrm r3 lock 43 forecast_lineclear floor undetermined from -1 roof 35',
    'yachi replay-2026-08-19-7.ttrm r5 lock 38 forecast_lineclear floor pre-existed from 14 roof 25',
  ],
  '2026-08-25': [
    'yachi replay-2026-08-25-05.ttrm r2 lock 211 forecast_lineclear floor undetermined from -1 roof 204',
    'yachi replay-2026-08-25-06.ttrm r3 lock 41 forecast_lineclear floor pre-existed from -1 roof 37',
    'yachi replay-2026-08-25-09.ttrm r2 lock 14 forecast_lineclear floor pre-existed from 2 roof 12',
  ],
  '2026-09-03': [
    'pinglamb replay-2026-09-03-01.ttrm r6 lock 59 forecast_lineclear floor undetermined from -1 roof 53',
    'pinglamb replay-2026-09-03-03.ttrm r3 lock 35 forecast_lineclear floor pre-existed from -1 roof 29',
  ],
  '2026-09-10': [
    'yachi replay-2026-09-10-02.ttrm r2 lock 36 forecast_lineclear floor pre-existed from -1 roof 33',
    'pinglamb replay-2026-09-10-06.ttrm r8 lock 87 forecast_lineclear floor undetermined from -1 roof 81',
  ],
  // The corpus's only empty entry. Every other session has at least one event that establishes the
  // mechanism and is then accepted or rejected downstream; this one has none, so there is no clause
  // for a rejection to be attributed to.
  '2026-09-11': [],
  // One event, rejected downstream, so 2026-09-11 stays the only empty entry. It sits in
  // replay-2026-09-17-07.ttrm r3 — which is also the round the ordering metric and the first-bag
  // metric independently name as a DT Cannon opener. Noted because it is the same round, not
  // because anything here depends on that: this sweep and those two metrics share no code.
  '2026-09-17': ['yachi replay-2026-09-17-07.ttrm r3 lock 14 forecast_lineclear floor pre-existed from 4 roof 9'],
  // FOUR at once, in the corpus's largest session, which is the most this table has ever taken
  // from one night. Every one is `floor pre-existed from -1`, i.e. the floor is the well bottom
  // rather than a row that arrived — the same shape as most of the earlier entries and not a new
  // mechanism. THREE of the four survive every clause and are verified forecasts (see
  // PINNED_FORECASTS above); only lock 63 is rejected. That is the highest survival rate the
  // table has seen, and on 300 player-rounds it is the first session where the two tables come
  // apart by more than one event.
  '2026-09-18': [
    'yachi replay-2026-09-18-04.ttrm r1 lock 42 forecast_lineclear floor pre-existed from -1 roof 30',
    'pinglamb replay-2026-09-18-14.ttrm r2 lock 22 forecast_lineclear floor pre-existed from -1 roof 20',
    'yachi replay-2026-09-18-17.ttrm r8 lock 60 forecast_lineclear floor pre-existed from -1 roof 54',
  ],
  '2026-09-19': [
    'yachi replay-2026-09-19-01.ttrm r1 lock 63 forecast_lineclear floor pre-existed from -1 roof 56',
    'pinglamb replay-2026-09-19-08.ttrm r1 lock 65 forecast_lineclear floor pre-existed from -1 roof 60',
    'yachi replay-2026-09-19-08.ttrm r1 lock 58 forecast_lineclear floor pre-existed from -1 roof 56',
    'pinglamb replay-2026-09-19-14.ttrm r7 lock 76 forecast_lineclear floor pre-existed from -1 roof 74',
  ],
  '2026-10-03': [
    'yachi replay-2026-10-03-08.ttrm r3 lock 101 forecast_lineclear floor pre-existed from 86 roof 98',
    'yachi replay-2026-10-03-16.ttrm r5 lock 89 forecast_lineclear floor pre-existed from -1 roof 85',
    'pinglamb replay-2026-10-03-17.ttrm r0 lock 57 forecast_lineclear floor pre-existed from -1 roof 55',
  ],
  // Four, three of them pinglamb's and two in one round (replay-2026-10-09-01.ttrm r5, locks 14 and
  // 38 — the first rejected at clause 2, the second verified). See PINNED_FORECASTS above.
  '2026-10-09': [
    'pinglamb replay-2026-10-09-01.ttrm r5 lock 14 forecast_lineclear floor arrived-later from -1 roof 6',
    'pinglamb replay-2026-10-09-01.ttrm r5 lock 38 forecast_lineclear floor pre-existed from -1 roof 35',
    'pinglamb replay-2026-10-09-02.ttrm r0 lock 55 forecast_lineclear floor undetermined from -1 roof 49',
    'yachi replay-2026-10-09-05.ttrm r2 lock 59 forecast_lineclear floor pre-existed from -1 roof 57',
  ],
  // Three, all yachi's — see PINNED_FORECASTS above for which two are verified.
  '2026-10-12': [
    'yachi replay-2026-10-12-01.ttrm r0 lock 75 forecast_lineclear floor pre-existed from -1 roof 73',
    'yachi replay-2026-10-12-01.ttrm r2 lock 132 forecast_lineclear floor pre-existed from -1 roof 128',
    'yachi replay-2026-10-12-04.ttrm r5 lock 71 forecast_lineclear floor undetermined from -1 roof 64',
  ],
  // One, pinglamb's, and verified — see PINNED_FORECASTS above.
  '2026-10-20': [
    'pinglamb replay-2026-10-20-03.ttrm r3 lock 24 forecast_lineclear floor pre-existed from -1 roof 22',
  ],
  // Two, both yachi's and both in replay-2026-10-22-02 — see PINNED_FORECASTS above.
  '2026-10-22': [
    'yachi replay-2026-10-22-02.ttrm r2 lock 19 forecast_lineclear floor pre-existed from -1 roof 15',
    'yachi replay-2026-10-22-02.ttrm r6 lock 19 forecast_lineclear floor pre-existed from 2 roof 10',
  ],
  // Seven, yachi's five and pinglamb's two — see PINNED_FORECASTS above for which are verified.
  '2026-10-29': [
    'pinglamb replay-2026-10-29-01.ttrm r1 lock 53 forecast_lineclear floor pre-existed from -1 roof 47',
    'pinglamb replay-2026-10-29-01.ttrm r3 lock 46 forecast_lineclear floor undetermined from -1 roof 41',
    'yachi replay-2026-10-29-01.ttrm r4 lock 32 forecast_lineclear floor pre-existed from 27 roof 29',
    'yachi replay-2026-10-29-06.ttrm r6 lock 39 forecast_lineclear floor undetermined from -1 roof 34',
    'yachi replay-2026-10-29-07.ttrm r2 lock 162 forecast_lineclear floor pre-existed from -1 roof 155',
    'yachi replay-2026-10-29-07.ttrm r5 lock 145 forecast_lineclear floor pre-existed from -1 roof 143',
    'yachi replay-2026-10-29-09.ttrm r2 lock 51 forecast_lineclear floor arrived-later from -1 roof 38',
  ],
  // Nine, yachi's eight and pinglamb's one — see PINNED_FORECASTS above for which are verified.
  '2026-11-01': [
    'yachi replay-2026-11-01-05.ttrm r2 lock 28 forecast_lineclear floor pre-existed from 13 roof 26',
    'yachi replay-2026-11-01-06.ttrm r5 lock 166 forecast_lineclear floor arrived-later from -1 roof 152',
    'yachi replay-2026-11-01-07.ttrm r0 lock 195 forecast_lineclear floor undetermined from -1 roof 187',
    'yachi replay-2026-11-01-08.ttrm r1 lock 45 forecast_lineclear floor pre-existed from 37 roof 43',
    'yachi replay-2026-11-01-08.ttrm r5 lock 74 forecast_lineclear floor undetermined from -1 roof 68',
    'yachi replay-2026-11-01-14.ttrm r2 lock 38 forecast_lineclear floor pre-existed from -1 roof 30',
    'yachi replay-2026-11-01-17.ttrm r5 lock 96 forecast_lineclear floor undetermined from -1 roof 91',
    'pinglamb replay-2026-11-01-18.ttrm r1 lock 97 forecast_lineclear floor pre-existed from -1 roof 94',
    'yachi replay-2026-11-01-18.ttrm r5 lock 37 forecast_lineclear floor pre-existed from -1 roof 25',
  ],
  // Three, all yachi's — none verified, see PINNED_FORECASTS above.
  '2026-11-05': [
    'yachi replay-2026-11-05-03.ttrm r0 lock 197 forecast_lineclear floor undetermined from -1 roof 191',
    'yachi replay-2026-11-05-03.ttrm r2 lock 70 forecast_lineclear floor undetermined from -1 roof 62',
    'yachi replay-2026-11-05-05.ttrm r2 lock 117 forecast_lineclear floor pre-existed from -1 roof 112',
  ],
  // Two, one each: pinglamb's is the session's VERIFIED forecast (PINNED_FORECASTS), yachi's is not.
  '2026-11-17': [
    'pinglamb replay-2026-11-17-02.ttrm r4 lock 85 forecast_lineclear floor pre-existed from -1 roof 81',
    'yachi replay-2026-11-17-02.ttrm r6 lock 65 forecast_lineclear floor undetermined from -1 roof 55',
  ],
  // Two, one each: pinglamb's is the session's VERIFIED forecast (PINNED_FORECASTS), yachi's is not
  // (forecast-facts.json `rejected_by` closing_clear_was_spin 1).
  '2026-11-19': [
    'pinglamb replay-2026-11-19-02.ttrm r1 lock 31 forecast_lineclear floor pre-existed from -1 roof 23',
    'yachi replay-2026-11-19-04.ttrm r17 lock 34 forecast_lineclear floor pre-existed from -1 roof 24',
  ],
  // Two, one each, both floors undetermined; neither is a verified forecast.
  '2026-11-23': [
    'pinglamb replay-2026-11-23-04.ttrm r6 lock 110 forecast_lineclear floor undetermined from -1 roof 106',
    'yachi replay-2026-11-23-04.ttrm r8 lock 149 forecast_lineclear floor undetermined from -1 roof 145',
  ],
  // One, yachi's, floor pre-existed; it is also the verified forecast above.
  '2026-11-24': [
    'yachi replay-2026-11-24-06.ttrm r6 lock 29 forecast_lineclear floor pre-existed from -1 roof 18',
  ],
  // Two, both yachi's: 01 r12 rejected at clause 2 (floor undetermined), 04 r2 the verified forecast above.
  '2026-11-25': [
    'yachi replay-2026-11-25-01.ttrm r12 lock 89 forecast_lineclear floor undetermined from -1 roof 86',
    'yachi replay-2026-11-25-04.ttrm r2 lock 72 forecast_lineclear floor pre-existed from -1 roof 65',
  ],
  // Two, both yachi's, both floors pre-existed. Which of them (if either) is a verified forecast
  // is PINNED_FORECASTS.
  '2026-11-26': [
    'yachi replay-2026-11-26-01.ttrm r3 lock 131 forecast_lineclear floor pre-existed from -1 roof 128',
    'yachi replay-2026-11-26-05.ttrm r10 lock 209 forecast_lineclear floor pre-existed from -1 roof 195',
  ],
  // Two, one each, both floors pre-existed; which are verified forecasts is PINNED_FORECASTS above.
  '2026-11-27': [
    'pinglamb replay-2026-11-27-01.ttrm r12 lock 109 forecast_lineclear floor pre-existed from -1 roof 105',
    'yachi replay-2026-11-27-02.ttrm r5 lock 85 forecast_lineclear floor pre-existed from -1 roof 83',
  ],
  '2026-12-11': [],
  '2026-12-12': [
    'yachi replay-2026-12-12-01.ttrm r6 lock 133 forecast_lineclear floor pre-existed from -1 roof 127',
    'yachi replay-2026-12-12-02.ttrm r4 lock 80 forecast_lineclear floor pre-existed from -1 roof 75',
    'yachi replay-2026-12-12-06.ttrm r12 lock 80 forecast_lineclear floor pre-existed from -1 roof 77',
    'yachi replay-2026-12-12-07.ttrm r6 lock 59 forecast_lineclear floor undetermined from -1 roof 55',
    'yachi replay-2026-12-12-07.ttrm r8 lock 39 forecast_lineclear floor pre-existed from -1 roof 34',
    'pinglamb replay-2026-12-12-07.ttrm r12 lock 44 forecast_lineclear floor pre-existed from -1 roof 41',
    'yachi replay-2026-12-12-09.ttrm r5 lock 154 forecast_lineclear floor pre-existed from -1 roof 145',
  ],
  '2026-12-13': [
    'yachi replay-2026-12-13-01.ttrm r6 lock 120 forecast_lineclear floor undetermined from -1 roof 117',
    'yachi replay-2026-12-13-02.ttrm r9 lock 20 forecast_lineclear floor pre-existed from 12 roof 15',
    'pinglamb replay-2026-12-13-03.ttrm r9 lock 242 forecast_lineclear floor pre-existed from -1 roof 233',
  ],
};

for (const SESSION of SESSIONS) {
  const dir = `${SESSIONS_ROOT}/${SESSION}`;
  const R = existsSync(dir) ? run(dir) : null;
  const t = test as unknown as { skipIf: (c: boolean) => typeof test };
  const realData = t.skipIf(R === null);

  describe(SESSION, () => {
    realData('has replay cases for the pins below to mean anything', () => {
      // loadCases on an empty directory returns [] rather than throwing — the exact silent-corpus
      // gap this widening exists to close (see sim-test-corpus-silently-under-covers). The pinned
      // totals below are all non-zero, so they'd already catch this, but this fails closer to the
      // cause.
      expect(R!.casesSeen).toBeGreaterThan(0);
    });

    realData('the buckets are exactly what the audit settled on', () => {
      expect(R!.totals).toEqual(PINNED_TOTALS[SESSION]);
    });

    realData('no improvement in this session is unattributed', () => {
      // Redundant with the `toEqual` above, and kept for the reason the counter itself is kept: this
      // is the assertion whose failure NAMES the thing that went wrong, where the bucket comparison
      // reports a diff of six numbers. It was a named-exception list until the `access` repair
      // (2026-08-16); a bound would be the wrong replacement — an improvement the step model cannot
      // explain is a defect in the model, so the number is 0 and a 1 has to be traced, not absorbed.
      expect(R!.totals.unattributed).toBe(PINNED_TOTALS[SESSION]!.unattributed);
    });

    realData('clause 2\'s floor origins are exactly what the audit settled on', () => {
      expect(R!.floors).toEqual(PINNED_FLOORS[SESSION]);
    });

    realData('the mechanism-established and verified-forecast events are exactly what the audit settled on', () => {
      expect(R!.mechanismOnly).toEqual(PINNED_MECHANISM_ONLY[SESSION]);
      expect(R!.forecasts).toEqual(PINNED_FORECASTS[SESSION]);
    });

    realData('no T-spin following a C-Spin triple is ever counted as a forecast', () => {
      // The population is pinned as well as the verdict — a refactor that stopped FINDING C-Spins
      // would otherwise leave `counted === 0` passing vacuously on an empty set.
      expect(R!.behindACSpin).toBe(PINNED_CSPIN[SESSION]);
      expect(R!.counted).toBe(0);
    });

    realData('the scalar gate and the garbage counterfactual agree, except where pinned', () => {
      // Deletion set restricted to post-roof arrivals. Thirteen sessions read 0; 2026-09-18 reads
      // 1, traced at PINNED_LOAD_BEARING above. Pinned per session rather than bounded, so a
      // second instance fails and has to be looked at — and so does this one disappearing.
      expect([SESSION, R!.loadBearingButNotImproved])
        .toEqual([SESSION, PINNED_LOAD_BEARING[SESSION] ?? 0]);
    });

    if (SESSION === '2026-07-28') {
      realData('one event survives all four clauses on the oracle — a real forecast the hand-sim was blind to', () => {
        // The hand-sim (24.8% coverage) never reached the boards where this forecast happens, so it
        // reported ZERO. The oracle reaches lock 29 of 07-28-4 r2: yachi builds a T-spin-Double slot
        // whose second line was NOT clearable when the setup piece landed (availAtRoof 0) and becomes
        // clearable by lock 29 via his own line clear (availAtSpin 2, floor pre-existed) — the forecast
        // signature. Hand-verified 2026-08-12: a real T-spin double (spin=full, cleared=2) whose attack
        // was fully cancelled by incoming garbage (amt6@f1211 + amt8@f1241, so no ige reached the
        // opponent), its slot in the stack ABOVE the garbage (hole-insensitive). The SECOND mechanism
        // event (07-28-6 lock 32) is still rejected at clause 2 — its nose rests on garbage that had
        // not arrived at the roof. Changing either verdict changes a string, and both are re-asserted
        // above via PINNED_FORECASTS / PINNED_MECHANISM_ONLY; this test exists to carry the narrative.
        expect(R!.forecasts).toEqual(PINNED_FORECASTS['2026-07-28']);
        expect(R!.mechanismOnly).toEqual(PINNED_MECHANISM_ONLY['2026-07-28']);
      });
    }
  });
}
