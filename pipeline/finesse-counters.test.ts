/**
 * The finesse counters' units, pinned as a regression.
 *
 * `perfectpieces` counts PIECES; `faults` counts FAULT EVENTS, and one piece can register
 * several. That is why `perfect + faults` exceeds `pieces` in 770 of 900 player-rounds and
 * why no reading of the three counters as one denominator is available. The confusion was
 * live in this repo's own roadmap for a week ("perfect + faults exceeds pieces in 168/168
 * rounds", which was 2026-08-14's player-round count quoted as if it were the corpus), so
 * the invariants that discriminate the two units are asserted here rather than reasoned:
 *
 *   perfect <= pieces           — a per-piece counter cannot outrun the pieces
 *   faults  >= pieces - perfect — every non-perfect piece carries at least one fault event
 *   combo   <= perfect          — the longest run of perfect placements is a run OF them
 *
 * All three hold 900/900, and `perfect + faults == pieces` in exactly 130 of those — the
 * rounds where every faulty piece happened to carry exactly one fault. `< pieces` never
 * happens, which is what makes the second invariant an equality-with-slack rather than a
 * coincidence. (760/760 and 110 before 2026-08-19 joined the corpus.)
 *
 * Session totals are pinned as LITERALS. Re-deriving them from facts.json the way the
 * production code does can only catch a typo — see the `?? 0` that published "zero perfect
 * clears" for five sessions holding 65, whose test agreed because it walked the same wrong
 * path. A future extractor that re-sources these counters from a different object must fail
 * here loudly instead of re-deriving a new set of self-consistent numbers.
 *
 * Run: bun test pipeline/finesse-counters.test.ts
 */
import { test, expect } from 'bun:test';
import { readFileSync } from 'node:fs';
import { assertCorpusIsEverySessionOnDisk } from './corpus-membership.ts';

// Pinned literals, not a glob: a session that stops being read must fail this file rather
// than shrink the corpus it covers. That guarded removal and not ARRIVAL — a seventh session
// was simply absent from the rows below, every assertion still passed over the six that were
// there, and nothing said the corpus had stopped being the corpus. The membership check under
// the table is the other direction.
const SESSIONS = [
  { dir: '2026-07-22', rounds: 158, strict: 140, equal: 18, faults: 2599, perfect: 12874, pieces: 14517 },
  { dir: '2026-07-24', rounds: 100, strict: 86, equal: 14, faults: 1543, perfect: 8189, pieces: 9187 },
  { dir: '2026-07-28', rounds: 128, strict: 106, equal: 22, faults: 1835, perfect: 9349, pieces: 10472 },
  { dir: '2026-08-01', rounds: 106, strict: 94, equal: 12, faults: 1798, perfect: 9592, pieces: 10728 },
  { dir: '2026-08-09', rounds: 100, strict: 82, equal: 18, faults: 1560, perfect: 8883, pieces: 9882 },
  { dir: '2026-08-14', rounds: 168, strict: 142, equal: 26, faults: 2530, perfect: 14096, pieces: 15707 },
  { dir: '2026-08-19', rounds: 140, strict: 120, equal: 20, faults: 2099, perfect: 10376, pieces: 11638 },
  { dir: '2026-08-25', rounds: 146, strict: 132, equal: 14, faults: 2747, perfect: 14893, pieces: 16599 },
  { dir: '2026-09-03', rounds: 92, strict: 80, equal: 12, faults: 1707, perfect: 7897, pieces: 8929 },
  { dir: '2026-09-10', rounds: 130, strict: 107, equal: 23, faults: 1804, perfect: 9856, pieces: 11010 },
  { dir: '2026-09-11', rounds: 102, strict: 87, equal: 15, faults: 1874, perfect: 9295, pieces: 10450 },
  { dir: '2026-09-17', rounds:  98, strict: 91, equal:  7, faults: 1805, perfect: 8422, pieces:  9509 },
  { dir: '2026-09-18', rounds: 254, strict: 215, equal: 39, faults: 4072, perfect: 20854, pieces: 23422 },
  { dir: '2026-09-19', rounds: 300, strict: 267, equal: 33, faults: 5280, perfect: 25015, pieces: 28176 },
  { dir: '2026-10-03', rounds: 292, strict: 239, equal: 53, faults: 4296, perfect: 25273, pieces: 27868 },
  { dir: '2026-10-09', rounds: 204, strict: 172, equal: 32, faults: 2904, perfect: 16213, pieces: 17894 },
  { dir: '2026-10-12', rounds: 110, strict:  96, equal: 14, faults: 1781, perfect:  8895, pieces:  9898 },
  { dir: '2026-10-20', rounds:  60, strict:  57, equal:  3, faults: 1008, perfect:  5490, pieces:  6101 },
  { dir: '2026-10-22', rounds: 126, strict: 106, equal: 20, faults: 2007, perfect: 10846, pieces: 12041 },
  { dir: '2026-10-29', rounds: 136, strict: 114, equal: 22, faults: 1696, perfect: 10861, pieces: 11851 },
  { dir: '2026-11-01', rounds: 260, strict: 230, equal: 30, faults: 3847, perfect: 22515, pieces: 24718 },
  { dir: '2026-11-05', rounds: 134, strict: 122, equal: 12, faults: 2151, perfect: 12912, pieces: 14152 },
  { dir: '2026-11-17', rounds:  48, strict:  39, equal:  9, faults:  638, perfect:  4292, pieces:  4675 },
  { dir: '2026-11-19', rounds:  88, strict: 67, equal: 21, faults: 1107, perfect: 7289, pieces: 7938 },
  { dir: '2026-11-23', rounds: 164, strict: 138, equal: 26, faults: 2202, perfect: 14621, pieces: 15879 },
  { dir: '2026-11-24', rounds: 144, strict: 124, equal: 20, faults: 2072, perfect: 13352, pieces: 14581 },
  { dir: '2026-11-25', rounds: 124, strict: 111, equal: 13, faults: 1905, perfect: 11786, pieces: 12945 },
  { dir: '2026-11-26', rounds: 150, strict: 130, equal: 20, faults: 2691, perfect: 14261, pieces: 15774 },
  { dir: '2026-11-27', rounds: 122, strict: 107, equal: 15, faults: 2110, perfect: 11236, pieces: 12438 },
  { dir: '2026-12-11', rounds: 110, strict: 85, equal: 25, faults: 1515, perfect: 10197, pieces: 11082 },
  { dir: '2026-12-12', rounds: 234, strict: 190, equal: 44, faults: 3198, perfect: 21455, pieces: 23378 },
  { dir: '2026-12-13', rounds: 194, strict: 165, equal: 29, faults: 2996, perfect: 19195, pieces: 21029 },
];

// At module scope, not inside a test: a membership check that lives in a test can be skipped
// by whatever skips the test, and the whole point is that it runs before any literal is read.
assertCorpusIsEverySessionOnDisk(`${import.meta.dir}/../sessions`, SESSIONS.map(s => s.dir));

const CORPUS = { rounds: 4722, strict: 4041, equal: 681, faults: 73377, perfect: 410280, pieces: 454468 };

interface Row {
  session: string; file: string; round: number; who: string;
  pieces: number; perfect: number; faults: number; combo: number;
}

function load(): Row[] {
  const out: Row[] = [];
  for (const s of SESSIONS) {
    const path = `${import.meta.dir}/../sessions/${s.dir}/report/facts.json`;
    const facts = JSON.parse(readFileSync(path, 'utf8'));
    for (const m of facts.matches) {
      for (const r of m.rounds) {
        for (const [who, p] of Object.entries<any>(r.players)) {
          // A missing counter is UNKNOWN, never 0 — `?? 0` on a required field is how a
          // corpus of defaults agrees with itself. Reading it as a number and asserting the
          // type is the guard.
          for (const k of ['pieces', 'finesse_perfect', 'finesse_faults', 'finesse_combo'])
            if (typeof p[k] !== 'number')
              throw new Error(`${s.dir} ${m.file} r${r.index} ${who}: ${k} is not a number`);
          out.push({
            session: s.dir, file: m.file, round: r.index, who,
            pieces: p.pieces, perfect: p.finesse_perfect,
            faults: p.finesse_faults, combo: p.finesse_combo,
          });
        }
      }
    }
  }
  return out;
}

const rows = load();

// The titles below are DERIVED from the pins, not typed beside them. Both carried stale figures
// — 「the nine sessions」 at eleven, and 「982 of 1138 ... 156」 at 1176 of 1370 — for the reason
// CLAUDE.md's 冇第二份 section gives: a test name is prose, and prose cannot go red. A title built
// from CORPUS moves when CORPUS does, so there is nothing left here to go stale.
test(`the corpus is the ${SESSIONS.length} sessions, at the pinned player-round counts`, () => {
  expect(rows.length).toBe(CORPUS.rounds);
  for (const s of SESSIONS)
    expect(rows.filter(r => r.session === s.dir).length).toBe(s.rounds);
});

test('perfect <= pieces — perfectpieces is a per-PIECE counter', () => {
  const bad = rows.filter(r => r.perfect > r.pieces);
  expect(bad).toEqual([]);
});

test('faults >= pieces - perfect — every non-perfect piece carries at least one fault', () => {
  const bad = rows.filter(r => r.faults < r.pieces - r.perfect);
  expect(bad).toEqual([]);
});

test('combo <= perfect — the longest run of perfect placements is a run OF them', () => {
  const bad = rows.filter(r => r.combo > r.perfect);
  expect(bad).toEqual([]);
});

test(`perfect + faults exceeds pieces in ${CORPUS.strict} of ${CORPUS.rounds}, `
   + `equals it in ${CORPUS.equal}, and never falls short`, () => {
  const strict = rows.filter(r => r.perfect + r.faults > r.pieces).length;
  const equal = rows.filter(r => r.perfect + r.faults === r.pieces).length;
  const below = rows.filter(r => r.perfect + r.faults < r.pieces).length;
  expect([strict, equal, below]).toEqual([CORPUS.strict, CORPUS.equal, 0]);
  for (const s of SESSIONS) {
    const mine = rows.filter(r => r.session === s.dir);
    expect([
      mine.filter(r => r.perfect + r.faults > r.pieces).length,
      mine.filter(r => r.perfect + r.faults === r.pieces).length,
      mine.filter(r => r.perfect + r.faults < r.pieces).length,
    ]).toEqual([s.strict, s.equal, 0]);
  }
});

test('session totals are the pinned literals, and none of them is zero', () => {
  for (const s of SESSIONS) {
    const mine = rows.filter(r => r.session === s.dir);
    const sum = (f: (r: Row) => number) => mine.reduce((a, r) => a + f(r), 0);
    expect(sum(r => r.faults)).toBe(s.faults);
    expect(sum(r => r.perfect)).toBe(s.perfect);
    expect(sum(r => r.pieces)).toBe(s.pieces);
    expect(s.faults).toBeGreaterThan(0);
    expect(s.perfect).toBeGreaterThan(0);
  }
  const tot = (f: (r: Row) => number) => rows.reduce((a, r) => a + f(r), 0);
  expect(tot(r => r.faults)).toBe(CORPUS.faults);
  expect(tot(r => r.perfect)).toBe(CORPUS.perfect);
  expect(tot(r => r.pieces)).toBe(CORPUS.pieces);
});

test('the decisive round: one non-perfect piece carrying seven faults', () => {
  // 2026-07-24 replay-2 r0 pinglamb — pieces 30, perfect 29, so exactly ONE piece is not
  // perfect, and it registers 7 faults. `combo` of 29 says the 29 perfect ones are a single
  // run, so the faulty piece is at an end and cannot be split across two pieces. No reading
  // of `faults` as a per-piece counter survives this round.
  const r = rows.find(x => x.session === '2026-07-24'
    && x.file === 'replay-2026-07-24-2.ttrm' && x.round === 0 && x.who === 'pinglamb');
  expect(r).toBeDefined();
  expect([r!.pieces, r!.perfect, r!.combo, r!.faults]).toEqual([30, 29, 29, 7]);
  expect(r!.pieces - r!.perfect).toBe(1);
});

test('a fault-free round is a round of nothing but perfect pieces', () => {
  // The other end of the same argument: with no fault events every piece is perfect, so the
  // longest perfect run is the whole round. 91 rounds, all twenty-two sessions pooled (18 -> 20 when
  // 2026-09-03 joined, 20 -> 23 when 2026-09-10 did, 23 -> 26 when 2026-09-11 did — the last two
  // contributing 3 apiece — 26 -> 28 when 2026-09-17 did, 28 -> 33 when 2026-09-19 did,
  // 33 -> 40 when 2026-09-18 did, 40 -> 49 when 2026-10-03 did, 49 -> 57 when 2026-10-09
  // did, 57 -> 61 when 2026-10-12 did, 61 -> 62 when 2026-10-20 did, 62 -> 70 when 2026-10-22 did, 70 -> 79 when 2026-10-29 did, 79 -> 90 when 2026-11-01 did, 90 -> 91 when 2026-11-05 did, and 91 -> 94 when 2026-11-17 did). The count read 「33 rounds,
  // all thirteen sessions」 for a session after the pin beside it had moved to 40 — the pin was
  // updated and the prose was not, which is CLAUDE.md's 冇第二份 class inside a single comment.
  // 2026-10-03's nine are the largest COUNT any session has added (09-18's 7 is next), and at
  // 9 of 292 player-rounds (3.1%) its RATE is second only to 08-19's 6 of 140 (4.3%). (This
  // comment first said 「four, from the corpus's smallest session, the highest rate any session
  // has」 — true of the five-replay subset 10-03 was first published on, void once the full
  // twenty replaced it.)
  // 2026-10-09 adds eight (seven pinglamb's, one yachi's) on 204 player-rounds, 3.9% — between
  // 08-19's 4.3% and 10-03's 3.1%, so its rate is second of sixteen and its count second only to
  // 10-03's nine. Recorded, not read: the per-session rate has no ordering a reader should use.
  // 2026-10-12 adds four (two each) on 110 player-rounds, 3.6%.
  // 2026-10-20 adds one (pinglamb's) on 60 player-rounds, 1.7% — the smallest session's one round.
  // 2026-10-22 adds eight on 126 player-rounds, 6.3% — the highest rate any session has added,
  // past 08-19's 4.3%. Recorded, not read, for the reason given above.
  // 2026-10-29 adds nine on 136 player-rounds, 6.6% — past 10-22's 6.3% as the highest rate any
  // session has added, and the second session running to set it. Recorded, not read.
  // 2026-11-01 adds eleven on 260 player-rounds, 4.2% — the largest COUNT any session has added,
  // past 10-03's and 10-29's nine, at a rate under the last two sessions'. Recorded, not read.
  // 2026-11-05 adds one on 134 player-rounds, 0.7%. Recorded, not read.
  // 2026-11-17 adds three on 48 player-rounds, 6.3%. Recorded, not read.
  // 2026-11-19 adds five on 88 player-rounds, 5.7%. Recorded, not read (94 -> 99).
  // 2026-11-23 adds six on 164 player-rounds, 3.7%. Recorded, not read (99 -> 105).
  // 2026-11-24 adds five on 144 player-rounds, 3.5%. Recorded, not read (105 -> 110).
  // 2026-11-25 adds three on 124 player-rounds, 2.4%. Recorded, not read (110 -> 113).
  // 2026-11-26 adds seven on 150 player-rounds, 4.7%. Recorded, not read (113 -> 120).
  // 2026-11-27 adds five on 122 player-rounds, 4.1%. Recorded, not read (120 -> 125).
  // 2026-12-11 adds eight on 110 player-rounds, 7.3%. Recorded, not read (125 -> 133).
  // 2026-12-12 adds eight on 234 player-rounds, 3.4%. Recorded, not read (133 -> 141).
  // 2026-12-13 adds four on 194 player-rounds, 2.1%. Recorded, not read (141 -> 145).
  const clean = rows.filter(r => r.faults === 0);
  expect(clean.length).toBe(145);
  for (const r of clean) {
    expect(r.perfect).toBe(r.pieces);
    expect(r.combo).toBe(r.perfect);
  }
});

test('the four finesse rates are four different numbers, so a rate must name its denominator', () => {
  // Each of these is a defensible quantity and only one of them is what TETR.IO displays.
  // Pinned so that a section printing "finesse 失誤率 16.8%" beside "10.7% of pieces were
  // faulty" cannot be read as a contradiction, and so that renaming one silently into the
  // other fails here.
  const tot = (f: (r: Row) => number) => rows.reduce((a, r) => a + f(r), 0);
  const faults = tot(r => r.faults), perfect = tot(r => r.perfect), pieces = tot(r => r.pieces);
  const pct = (x: number) => Math.round(x * 10000) / 100;
  // Twenty-two-session figures (2026-11-05 added): 16.90 -> 16.82, 10.28 -> 10.22, 89.72 -> 89.78,
  // 15.85 -> 15.78, 1.643 -> 1.647. 11-05 is 134 player-rounds (4.0% of the pool) at a lower
  // fault-event rate (15.20%) and a lower faulty share (8.76%) than the pool, with more faults per
  // faulty piece (1.735) — the same direction as every step before it.
  // Twenty-one-session figures (2026-11-01 added): 17.02 -> 16.90, 10.41 -> 10.28, 89.59 -> 89.72,
  // 15.96 -> 15.85, 1.635 -> 1.643. 11-01 is 260 player-rounds (8.1% of the pool) at a lower
  // fault-event rate (15.56%) and a lower faulty share (8.91%) than the pool, with more faults per
  // faulty piece (1.746) — so the first four move toward it and the fifth up, as every step has.
  // Twenty-session figures (2026-10-29 added): 17.14 -> 17.02, 10.50 -> 10.41, 89.50 -> 89.59,
  // 16.07 -> 15.96, 1.632 -> 1.635. 10-29 is 136 player-rounds (4.6% of the pool) at a lower
  // fault-event rate (14.31%) and a lower faulty share (8.35%) than the pool, with more faults per
  // faulty piece (1.713) — so the first four move toward it and the fifth up, as every step has.
  // Nineteen-session figures (2026-10-22 added): 17.16 -> 17.14, 10.53 -> 10.50, 89.47 -> 89.50,
  // 16.09 -> 16.07, 1.630 -> 1.632. 10-22 is 126 player-rounds (4.5% of the pool) at a lower
  // fault-event rate (16.67%) and a lower faulty share (9.92%) than the pool, with more faults per
  // faulty piece (1.679) — so the first four move toward it and the fifth up, as every step has.
  // Eighteen-session figures (2026-10-20 added): 17.18 -> 17.16, 10.54 -> 10.53, 89.46 -> 89.47,
  // 16.11 -> 16.09, 1.630 -> 1.630. 10-20 is 60 player-rounds (2.4% of the pool) at a LOWER
  // fault-event rate than the pool (16.52%) and a lower faulty share (10.01%), with faults per
  // faulty piece (1.65) a shade above it — so the first four move a hundredth toward it and the
  // fifth does not move at three places. The same pull-toward-its-own-value, at the corpus's
  // smallest size.
  // Seventeen-session figures (2026-10-12 added): 17.14 -> 17.18, 10.56 -> 10.54, 89.44 -> 89.46,
  // 16.08 -> 16.11, 1.624 -> 1.630. 10-12 is 110 player-rounds (4.2% of the pool) at a HIGHER
  // fault-event rate than the pool (17.99%) and more faults per faulty piece (1.776), but a
  // slightly LOWER faulty share, so the event rates rise and the share falls — the same
  // pull-toward-its-own-value as every earlier step, and nothing more.
  // Sixteen-session figures (2026-10-09 added): 17.22 -> 17.14, 10.65 -> 10.56, 89.35 -> 89.44,
  // 16.16 -> 16.08, 1.616 -> 1.624. Same direction as 10-03's step on all five, smaller: 10-09 is
  // 204 player-rounds (8.1% of the pool) at a lower fault-event rate than the pool (16.23%) and a
  // HIGHER faults-per-faulty-piece (1.728), so it pulls the first four down and the fifth up —
  // a session pulling a pooled rate toward its own value and nothing more.
  // Fifteen-session figures (2026-10-03 added, all twenty replays): 17.48 -> 17.22,
  // 10.85 -> 10.65, 89.15 -> 89.35, 16.39 -> 16.16, 1.611 -> 1.616. The previous revision recorded
  // every one moving BACK when 09-18 landed; 10-03 — 292 player-rounds, 12.6% of the pool, with a
  // lower fault rate than the pool — moves four of them a larger step the other way, and the fifth
  // (faults per faulty piece) up. That is a session pulling a pooled rate toward its own value and
  // nothing more — a big session moves a pooled rate by its own value, not in a direction the
  // series is heading. The ORDER is the finding and it is unchanged across all twenty-two (perfect
  // share > event rate > the meaningless one > faulty share). A reader who took 17.16 away as
  // "the" fault rate would be wrong twice over: it is one corpus-state's reading of a quantity
  // that moves, and it is one of four defensible ones.
  // Twenty-nine-session figures (2026-11-27 added): 16.44 -> 16.46, 9.92 -> 9.91, 90.08 -> 90.09,
  // 15.44 -> 15.45, 1.658 -> 1.661. 11-27 is 122 player-rounds (2.9% of the pool).
  // Thirty-session figures (2026-12-11 added): 16.46 -> 16.38, 9.91 -> 9.86, 90.09 -> 90.14,
  // 15.45 -> 15.38, 1.661 -> 1.662. 12-11 is 110 player-rounds (2.7% of the pool).
  // Thirty-one-session figures (2026-12-12 added): 16.38 -> 16.24, 9.86 -> 9.77, 90.14 -> 90.23,
  // 15.38 -> 15.25, 1.662 -> 1.662. 12-12 is 234 player-rounds (5.4% of the pool).
  // Thirty-two-session figures (2026-12-13 added): 16.24 -> 16.15, 9.77 -> 9.72, 90.23 -> 90.28,
  // 15.25 -> 15.17, 1.662 -> 1.661. 12-13 is 194 player-rounds (4.1% of the pool).
  // Twenty-eight-session figures (2026-11-26 added): 16.42 -> 16.44, 9.93 -> 9.92, 90.07 -> 90.08,
  // 15.42 -> 15.44, 1.653 -> 1.658. 11-26 is 150 player-rounds (3.7% of the pool) at a higher
  // fault-event rate (17.06%) and a lower faulty share (9.59%) than the pool, with more faults
  // per faulty piece (1.779).
  // Twenty-seven-session figures (2026-11-25 added): 16.48 -> 16.42, 9.97 -> 9.93, 90.03 -> 90.07,
  // 15.47 -> 15.42, 1.653 -> 1.653. 11-25 is 124 player-rounds (3.2% of the pool).
  // Twenty-six-session figures (2026-11-24 added): 16.57 -> 16.48, 10.03 -> 9.97, 89.97 -> 90.03,
  // 15.56 -> 15.47, 1.652 -> 1.653. 11-24 is 144 player-rounds (3.8% of the pool).
  // Twenty-five-session figures (2026-11-23 added): 16.71 -> 16.57, 10.14 -> 10.03, 89.86 -> 89.97,
  // 15.68 -> 15.56, 1.648 -> 1.652. 11-23 is 164 player-rounds (4.5% of the pool).
  // Twenty-four-session figures (2026-11-19 added): 16.77 -> 16.71, 10.19 -> 10.14, 89.81 -> 89.86,
  // 15.74 -> 15.68, 1.647 -> 1.648. 11-19 is 88 player-rounds (2.5% of the pool).
  // Twenty-three-session figures (2026-11-17 added): 16.82 -> 16.77, 10.22 -> 10.19, 89.78 -> 89.81,
  // 15.78 -> 15.74, 1.647 -> 1.647. 11-17 is 48 player-rounds (1.4% of the pool).
  expect(pct(faults / pieces)).toBe(16.15);               // fault EVENTS per piece
  expect(pct(1 - perfect / pieces)).toBe(9.72);          // share of pieces that were faulty
  expect(pct(perfect / pieces)).toBe(90.28);              // TETR.IO's own displayed figure
  expect(pct(faults / (faults + perfect))).toBe(15.17);    // on no meaningful denominator
  // and the mechanism behind the gap: fault events per FAULTY piece, > 1 by construction
  expect(Math.round(faults / (pieces - perfect) * 1000) / 1000).toBe(1.661);
  expect(faults / (pieces - perfect)).toBeGreaterThan(1);
});
