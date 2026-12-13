/**
 * The availability probe, cross-checked by a second METHOD rather than a second run of itself.
 *
 * `bestTspin` is what every published forecast figure is computed from, and it had no outside
 * check: the SRS layer it sits on is vendored from the author's own repo. `cc-tslot.ts` ports
 * cold-clear's shape detectors, which answer the same question by matching named patterns against
 * column heights instead of searching reachable placements. Agreement between two methods that
 * share no code is worth more than any number of assertions about one of them.
 */
import { test, expect } from 'bun:test';
import { readFileSync } from 'node:fs';
import { ccTslots, colHeight, occ } from './cc-tslot.ts';
import { bestTspinLines } from './forecast.ts';
import { H } from './sim.ts';
import { classify } from './tslot-sanction.ts';
import { loadCases, runCaseOracle, verifiedIndex } from './verified-prefix.ts';
import { assertCorpusIsEverySessionOnDisk, sessionsOnDisk } from '../corpus-membership.ts';

const W = 10;
const mk = (rows: string[]) => {
  const b = Array.from({ length: H }, () => new Array<any>(W).fill(null));
  const off = H - rows.length;
  rows.forEach((l, i) => [...l].forEach((ch, c) => { if (ch !== '.' && ch !== 'P') b[off + i]![c] = 'I'; }));
  return b;
};

test('the coordinate conversion, which is the easiest thing in the port to get wrong', () => {
  const b = mk(["..........", "#.........", "#....#####"]);
  expect(colHeight(b, 0)).toBe(2);      // filled in the bottom two rows
  expect(colHeight(b, 1)).toBe(0);      // empty column
  expect(colHeight(b, 5)).toBe(1);      // filled in the bottom row only
  expect(occ(b, -1, 5)).toBe(true);     // wall
  expect(occ(b, 3, -1)).toBe(true);     // floor
  expect(occ(b, 3, 39)).toBe(false);    // sky
  expect(occ(b, 0, 0)).toBe(true);      // bottom-left, filled
});

// The near-topout sanction used to be written out here — `anySpinLines`, `stackTop` and the rule
// combining them. It now lives in `tslot-sanction.ts`, because the same rule has to hold in the two
// CI gates (`cross-tslot-count.ts`, `cross-tslot-multi.ts`) that were pointed at this file's board
// source on 2026-08-17. Three copies of one sanction is three sanctions.

// Every session, not a list that stopped being every session. This stood at four from 2026-08-12
// to 2026-08-15 while 08-09 and 08-14 joined the corpus, so 134 rounds sat outside the only check
// that compares this count against an implementation we did not write — and nothing went red,
// because a shorter list is indistinguishable from a clean run.
//
// KEPT AS A LIST AND CHECKED AGAINST DISK, where the three sibling cross-* files were globbed
// outright. The difference is the last assertion in this file: `toBe(61656)` pins the corpus's
// total board count, so a literal here DOES depend on which sessions are read. Globbing would
// cover a seventh session silently and leave that pin to fail with a bare number; the membership
// check fails first and names the session, which is the difference between "re-bless 61656" and
// "work out why 61656 moved".
//
// The empty case stays a SKIP rather than a throw — this file has always supported a checkout with
// no sessions, which is what `realData` below expresses — so `sessionsOnDisk` is called directly
// instead of `discoverCorpus`.
const SESSIONS_DIR = `${import.meta.dir}/../../sessions`;
const SESSIONS = (sessionsOnDisk(SESSIONS_DIR).length
  ? assertCorpusIsEverySessionOnDisk(SESSIONS_DIR,
      ['2026-07-22', '2026-07-24', '2026-07-28', '2026-08-01', '2026-08-09', '2026-08-14', '2026-08-19', '2026-08-25',
       '2026-09-03', '2026-09-10', '2026-09-11', '2026-09-17', '2026-09-18', '2026-09-19',
       '2026-10-03', '2026-10-09', '2026-10-12', '2026-10-20', '2026-10-22', '2026-10-29', '2026-11-01', '2026-11-05', '2026-11-17', '2026-11-19', '2026-11-23', '2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27', '2026-12-11', '2026-12-12', '2026-12-13'])
  : []).map(s => `${SESSIONS_DIR}/${s}`);
const t = test as unknown as { skipIf: (c: boolean) => typeof test };
const realData = t.skipIf(SESSIONS.length === 0);

realData('two methods, no shared code, disagree on nothing across the corpus', () => {
  let both = 0, oursOnly = 0, ccOnly = 0, neither = 0;
  const unexplained: string[] = [];
  for (const session of SESSIONS) {
    process.env.REPLAY_DIR = session;
    for (const c of loadCases(session)) {
      const r = runCaseOracle(c);
      const v = verifiedIndex(r, c.truth);
      if (v < 0) continue;
      for (let step = 0; step <= v; step++) {
        const b = r.boards[step]! as any;
        const ours = bestTspinLines(b) > 0, cc = ccTslots(b).length > 0;
        if (ours && cc) both++;
        else if (ours) oursOnly++;
        else if (cc) {
          ccOnly++;
          // The shared sanction (tslot-sanction.ts) says whether a slot cold-clear names and our
          // search cannot reach is explained — a spin IS reachable and merely clears nothing, or the
          // stack is near-topout where a height pattern and a reachability search legitimately part
          // ways. Anything else is a false negative in the instrument every published figure rests on.
          const s = classify(b);
          if (!s.sanctioned)
            unexplained.push(`${c.file} r${c.round} ${c.user} lock ${step}: ${ccTslots(b).join(',')}`
              + ` [${s.reason}]`);
        } else neither++;
      }
    }
  }
  // A shape cold-clear recognises that our search cannot reach at all would be a real defect in
  // the probe every published figure rests on. Each one is named here with how it was checked, never
  // absorbed under a bound (the DT_ORDER_IN_OPENER rule): a new one is a red build to investigate.
  //
  // 2026-11-27 m1r4 pinglamb lock 36, the first in twenty-eight sessions to reach this list. cold-clear's
  // `tst_twist_right@3` matches the column heights of the col-3 well under the S just locked. Checked on
  // 2026-11-28 by a THIRD search, the vendored Triangle engine's own moves (route-demos.ts `searchAll`,
  // with and without the 180 edge): no resting T placement is credited a spin. A rotation does reach a
  // spin position that would complete one row, but the cell under it is open, so the T falls on and
  // loses the rotation. So our search is right and cold-clear's height pattern over-counts. The shared
  // sanction now names that case (`floatingSpinLines` in tslot-sanction.ts, tested on this board in
  // tslot-sanction.test.ts), so the board is sanctioned and this list is empty again. A new entry is
  // still a red build to investigate.
  const CC_OVERCOUNT: string[] = [];
  expect(unexplained).toEqual(CC_OVERCOUNT);

  // Anti-vacuity: a port that silently detected nothing would agree with everything above. These
  // pin that both methods are actually firing, and roughly how often.
  expect(both).toBeGreaterThan(1500);
  expect(ccOnly).toBeGreaterThan(50);
  // 2026-08-12: switched from the hand-sim to the ORACLE board source (runCaseOracle, the vendored
  // Triangle engine). Verified prefix jumped 24.8% -> 92.3%, so the denominator grew 13319 -> 39033 as
  // the far longer prefix admits many more verified boards per round. The differential above
  // (unexplained == []) is what this test guards; this total is the anti-vacuity denominator.
  // 2026-08-15: 39033 -> 61656, purely from adding 2026-08-09 and 2026-08-14 to SESSIONS above —
  // no code changed, the list had simply stopped being every session. Worth stating what the extra
  // 22623 boards bought, since a denominator growing is not by itself a result: `unexplained` is
  // still EMPTY over them, so the two implementations disagree on nothing across a corpus half
  // again as large. That is the claim this file exists to make, now made over six sessions.
  // 2026-08-19: 61656 -> 72341, purely from adding 2026-08-19 to SESSIONS above — same story,
  // `unexplained` is still EMPTY over the extra 10685 boards.
  // 2026-08-25: 72341 -> 86903, the largest single addition the file has taken (14562 boards),
  // and `unexplained` is still EMPTY over all of them.
  // 2026-09-03: 86903 -> 94837, and `unexplained` is still EMPTY over the extra 7934 boards.
  // 2026-09-10: 94837 -> 104085, and `unexplained` is still EMPTY over the extra 9248 boards.
  // 2026-09-11: 104085 -> 113159, and `unexplained` is still EMPTY over the extra 9074 boards.
  // 2026-09-17: 113159 -> 121520, and `unexplained` is still EMPTY over the extra 8361 boards.
  // 2026-09-19: 121520 -> 145829, by far the largest single addition the file has taken (24309
  // boards, 1.67x the previous largest), and `unexplained` is still EMPTY over all of them.
  // 2026-09-18: 145829 -> 166127, then the second-largest addition (20298 boards; third since
  // 10-03's 24166), and `unexplained` is still EMPTY over all of them. This row lands out of
  // date order — 09-18 is the night before 09-19 and arrived after it — so the running totals above read as arrival order and not as a
  // corpus growing by date. That matters for nothing here except how to read the column.
  // 2026-10-03: 166127 -> 190293, the second-largest addition the file has taken (24166 boards,
  // just under 09-19's 24309), and `unexplained` is still EMPTY over all of them. (This row first
  // read 172369, 「the SMALLEST addition」 — 10-03 was first published on five of its twenty
  // replays, and that figure is void with the subset.) The walk took ~215 s at fifteen sessions on
  // the machine that pinned this, against the 300 s budget below — one more session of this size
  // will need that budget re-measured rather than raised blind.
  // 2026-10-09: 190293 -> 206286 (15993 boards, 102 rounds), and `unexplained` is still EMPTY over
  // all of them. The budget below was RE-MEASURED rather than raised, as the 10-03 line asks: the
  // whole file took ~201 s alone at sixteen sessions on the machine that pinned this (four cores,
  // otherwise idle) and ~213-232 s with other work running, against the 300 s budget — so the
  // budget stands, with roughly 70-100 s of headroom. A session of 09-19's size would roughly
  // consume it; re-measure again then.
  // 2026-10-12: 206286 -> 215062 (8776 boards, 55 rounds), and `unexplained` is still EMPTY over
  // all of them. RE-MEASURED, as the 10-09 line asks: the whole file took 273 s alone at
  // seventeen sessions on the machine that pinned this (four cores, load average ~1) and 282 s
  // with other test files running beside it — 4% more boards than at sixteen, but a slower machine
  // than the one that measured ~201 s, which is the point: the 300 s budget had ~27 s of headroom
  // HERE, i.e. it was a property of one machine and not of the walk. The budget below is therefore
  // raised to 600 s — the figure the other whole-corpus rebuilds already use (replay.test.ts,
  // stray-cannon.test.ts) — on that measurement, not blind. It is an elapsed-time guard, not a
  // claim, and a session of 09-19's size will still need it re-measured.
  // 2026-10-20: 215062 -> 220492 (5430 boards, 30 rounds — the corpus's smallest session, and the
  // smallest row here since 09-03's 7934), and `unexplained` is still EMPTY over all of them.
  // RE-MEASURED: the whole file took 304 s at eighteen sessions with another test file running
  // beside it on the same four cores (the 10-12 line's machine) — over the OLD 300 s budget and
  // half the 600 s one, so the 10-12 raise is what kept this row green and the budget stands.
  // 2026-10-22: 220492 -> 230729 (10237 boards, 63 rounds), and `unexplained` is still EMPTY over
  // all of them. The whole file took 288 s at nineteen sessions with two other test files running
  // beside it on the same four cores, inside the 600 s budget, so the budget stands.
  // 2026-10-29: 230729 -> 241272 (10543 boards, 68 rounds), and `unexplained` is still EMPTY over
  // all of them. The test itself took 496 s at twenty sessions with another test file running
  // beside it on a four-core machine shared with other work — inside the 600 s budget but with only
  // ~100 s of headroom, so the next session must re-measure it before trusting the budget.
  // 2026-10-31: 241272 -> 241276 with no session added. `TL_DEFAULTS.clutch` became TETR.IO's own
  // default (true), the engine stopped blocking out pieces the game walked up after a line clear, and
  // a few verified prefixes grew by those boards. `unexplained` is still EMPTY over all of them.
  // 2026-11-01: 241276 -> 262550 (21274 boards, 130 rounds — the third-largest row the file has
  // taken, after 09-19's 24309 and 10-03's 24166), and `unexplained` is still EMPTY over all of them.
  // RE-MEASURED, as the 10-29 line asks: the test took 203 s and then 336 s on two runs at
  // twenty-one sessions, on a four-core machine shared with other work — inside the 600 s budget,
  // so the budget stands.
  // 2026-11-05: 262550 -> 274813 (12263 boards, 67 rounds), and `unexplained` is still EMPTY over
  // all of them. One run at twenty-two sessions took 239 s, inside the 600 s budget.
  // 2026-11-17: 274813 -> 278480 (3667 boards, 24 rounds), `unexplained` still EMPTY.
  // 2026-11-19: 278480 -> 285266 (6786 boards, 44 rounds), `unexplained` still EMPTY.
  // 2026-11-23: 285266 -> 298951 (13685 boards, 82 rounds), `unexplained` still EMPTY.
  // 2026-11-24: 298951 -> 311770 (12819 boards, 72 rounds), `unexplained` still EMPTY.
  // 2026-11-25: 311770 -> 323095 (11325 boards, 62 rounds), `unexplained` still EMPTY.
  // 2026-11-26: 323095 -> 336413 (13318 boards, 75 rounds), `unexplained` still EMPTY.
  // 2026-11-27: 336413 -> 347099 (10686 boards, 61 rounds); `unexplained` holds one named cold-clear over-count (CC_OVERCOUNT above).
  // 2026-12-11: 347099 -> 356390 (9291 boards, 55 rounds); `unexplained` unchanged.
  // 2026-12-12: 356390 -> 376000 (19610 boards, 117 rounds); `unexplained` unchanged.
  // 2026-12-13: 376000 -> 394220 (18220 boards, 97 rounds); `unexplained` unchanged.
  expect(both + oursOnly + ccOnly + neither).toBe(394220);
// Explicit timeout, following the slow corpus test in openers.test.ts. This walks every verified
// board of every session — ~95 s at nine sessions — and bun's default per-test timeout is 5 s, so
// without this it fails on elapsed time whatever the assertions say. Not a new cost: the same
// failure reproduces on the eight-session corpus at the commit before this one, so the annotation
// is a missing one being supplied rather than a budget being raised for the new session.
// (Raised 300 s -> 600 s on 2026-10-12, measured — see the 2026-10-12 line above.)
}, 600_000);
