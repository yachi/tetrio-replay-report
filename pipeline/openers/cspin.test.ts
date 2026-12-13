/**
 * The C-Spin technique artefact (`analysis/cspin-facts.json`, from
 * `pipeline/sim/emit-technique-facts.ts --technique cspin`; the rules are the shared `technique-facts.ts`, the profile
 * `technique-profile-cspin.ts`, the shape the gated `pipeline/openers/cspin-technique.json`, harddrop's C-Spin page).
 *
 *   1. byte identity: the committed artefact is what `build()` produces now.
 *   2. the third copy of the T-spin loop, held to `emit-opener-facts.ts`'s own count (`checkScoredAgainstOpenerFacts`).
 *   3. the window is the gated one: a stood T into a full TST, the follow-up a flat T into a full TSD.
 *   4. NAMED lists, not bounds: the qualifying hits, the garbage-in-window hits; and every hit inside the opener
 *      window fails `in_opener` (a mid-game page never counts an opener C-Spin: yachi, 「叫得中盤」).
 *   5. pinned per-player figures and controls; mutants with their symptoms, the equivalent ones named and asserted
 *      to STAY byte-identical.
 *
 * Most hits are the opener (the C-Spin is an opener first), so `cspin_hits`, `cspin_in_opener` and
 * `followup_not_fired` are pinned by count per player, not listed; the mid-game hits are listed by name.
 */
import { test, expect } from 'bun:test';
import { readFileSync } from 'node:fs';
import { build, serialise, digestCorpus, prepare, type Mutants, type TechDigest } from '../sim/technique-facts.ts';
import { CSPIN } from '../sim/technique-profile-cspin.ts';
import { assertCorpusIsEverySessionOnDisk } from '../corpus-membership.ts';
import { checkNamedList, checkScoredAgainstOpenerFacts, checkHitPositions } from './technique-facts-checks.ts';

const ROOT = `${import.meta.dir}/../../sessions`;
const SESSIONS = assertCorpusIsEverySessionOnDisk(ROOT,
  ['2026-07-22', '2026-07-24', '2026-07-28', '2026-08-01', '2026-08-09', '2026-08-14',
   '2026-08-19', '2026-08-25', '2026-09-03', '2026-09-10', '2026-09-11', '2026-09-17',
   '2026-09-18', '2026-09-19', '2026-10-03', '2026-10-09', '2026-10-12', '2026-10-20', '2026-10-22', '2026-10-29', '2026-11-01', '2026-11-05', '2026-11-17', '2026-11-19', '2026-11-23', '2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27', '2026-12-11', '2026-12-12', '2026-12-13']);
const ART_PATH = `${import.meta.dir}/../../analysis/cspin-facts.json`;
const TR = JSON.parse(readFileSync(CSPIN.transcriptionPath, 'utf8'));

/** The mid-game hits that pass every build rule (the page's corpus cases). */
const QUALIFIED_HITS: string[] = [
  '2026-07-22 m6r6 yachi lock 26', '2026-08-14 m1r5 pinglamb lock 98', '2026-08-19 m6r5 yachi lock 57',
  '2026-08-25 m7r3 yachi lock 97', '2026-08-25 m7r4 yachi lock 76', '2026-09-10 m1r4 pinglamb lock 26',
  '2026-09-18 m17r6 yachi lock 70', '2026-09-19 m2r1 pinglamb lock 92', '2026-10-09 m4r4 pinglamb lock 24',
  '2026-10-12 m2r3 pinglamb lock 104', '2026-10-20 m4r2 yachi lock 25', '2026-11-01 m5r1 yachi lock 68',
  '2026-11-05 m3r1 yachi lock 197', '2026-11-05 m8r8 pinglamb lock 25', '2026-11-24 m5r1 yachi lock 42',
  '2026-11-26 m2r7 yachi lock 74', '2026-11-27 m1r13 yachi lock 120', '2026-11-27 m4r5 pinglamb lock 25',
  '2026-12-11 m4r1 yachi lock 171',
  '2026-12-13 m1r10 yachi lock 44', '2026-12-13 m4r7 yachi lock 71',
];
/** Mid-game, and fails a build rule (measured: the board empties within 14 locks, a DPC). */
const MID_GAME_NOT_QUALIFIED: Record<string, string[]> = { '2026-09-11 m1r4 pinglamb lock 48': ['dpc'] };
/** Garbage inside the window (garbage reads filled; the roof J is the key cell, never garbage here). */
const GARBAGE_IN_WINDOW: string[] = [
  '2026-08-25 m7r3 yachi lock 97', '2026-08-25 m7r4 yachi lock 76', '2026-09-10 m1r4 pinglamb lock 26',
  '2026-09-18 m17r6 yachi lock 70', '2026-09-19 m2r1 pinglamb lock 92', '2026-10-09 m4r4 pinglamb lock 24',
  '2026-10-12 m2r3 pinglamb lock 104', '2026-10-20 m4r2 yachi lock 25', '2026-11-01 m5r1 yachi lock 68',
  '2026-11-05 m3r1 yachi lock 197', '2026-11-05 m8r8 pinglamb lock 25', '2026-11-24 m5r1 yachi lock 42',
  '2026-11-26 m2r7 yachi lock 74', '2026-11-27 m1r13 yachi lock 120', '2026-11-27 m4r5 pinglamb lock 25',
  '2026-12-11 m4r1 yachi lock 171',
  '2026-12-13 m1r10 yachi lock 44', '2026-12-13 m4r7 yachi lock 71',
];
const WINDOW_OFF_BOARD = { pinglamb: 9, yachi: 7 };

const TST_DENOM = { pinglamb: { all: 2424, in_opener: 2367, mid_game: 57 },
                    yachi: { all: 1550, in_opener: 1464, mid_game: 86 } };
const HITS = { pinglamb: { all: 2090, in_opener: 2082, mid_game: 8, mirrored: 1709, garbage_in_window: 6 },
               yachi: { all: 1466, in_opener: 1452, mid_game: 14, mirrored: 768, garbage_in_window: 12 } };
const FOLLOWUP = {
  pinglamb: { fired: 1369, not_fired: { next_t_elsewhere: 516, past_verified: 48, round_ended: 8, slot_filled_before_t: 19, t_in_slot_not_tsd: 130 } },
  yachi: { fired: 1169, not_fired: { next_t_elsewhere: 200, past_verified: 19, round_ended: 2, rowmap_unverified: 2, slot_filled_before_t: 28, t_in_slot_not_tsd: 46 } },
};
const QUALIFY = {
  pinglamb: { qualified: 7, not_qualified: { dpc: 338, fragment: 1, in_opener: 2082 } },
  yachi: { qualified: 14, not_qualified: { dpc: 204, in_opener: 1452 } },
};
const CONTROLS = {under: {TSS: {pinglamb: 1, yachi: 9}, TSD: {pinglamb: 13, yachi: 23}, mini_TSS: {pinglamb: 0, yachi: 0}, mini_TSD: {pinglamb: 0, yachi: 0}}, ablation: {no_must_empty: {pinglamb: 2116, yachi: 1498}, no_roof: {pinglamb: 2090, yachi: 1466}, t_overlap: {pinglamb: 2090, yachi: 1466}}, orientation_baseline: {pinglamb: 2424, yachi: 1550}};

/** Measured byte-identical on this corpus, each for its reason; asserted to STAY identical. */
const EQUIVALENT: Record<string, string> = {
  noRecon: 'the corpus has no reconstruction disagreement (check.reconstruction_disagreed is 0)',
  noRoof: 'the no_roof ablation equals the headline on this corpus (CONTROLS.ablation.no_roof)',
};

let DIGESTS: TechDigest[] | null = null;
const digests = () => (DIGESTS ??= digestCorpus(SESSIONS));
let ART: any = null;
const art = () => (ART ??= JSON.parse(readFileSync(ART_PATH, 'utf8')));
const total = (o: Record<string, number>) => Object.values(o).reduce((a, b) => a + b, 0);
const run = (m: Mutants) => build(CSPIN, m, digests());
const qName = (h: any) => `${h.session} m${h.match}r${h.round} ${h.player} lock ${h.lock}`;
const hk = (h: any) => `${h.session}|${h.file}|${h.round_index0}|${h.player}|${h.lock}`;

test('the committed artefact is what build() produces now (byte identity)', () => {
  expect(serialise(run({}))).toBe(readFileSync(ART_PATH, 'utf8'));
}, 600_000);

test('quarantined: report_eligible false, no claim ids', () => {
  const a = art();
  expect(a.report_eligible).toBe(false);
  expect(JSON.stringify(a)).not.toMatch(/data-claim|\b[CRG]\d{3}\b|✓/);
  expect(a.sessions).toEqual(SESSIONS);
});

test('the scored T-spins are the ones emit-opener-facts.ts scores (the third copy of the loop)', () => {
  expect(checkScoredAgainstOpenerFacts(art(), SESSIONS, ROOT)).toBe(25352);
  expect(art().check.reconstruction_disagreed).toBe(0);
});

test('the window is the gated one: a stood T into a full TST, then a flat T into a full TSD', () => {
  const v = TR.variants[0];
  expect(v.spin).toBe('TST');
  expect(v.lines).toBe(3);
  expect(v.window_basis).toBe('agreement');
  expect(v.followup).toMatchObject({ spin: 'TSD', lines: 2 });
  expect(prepare(TR, v).map(P => P.followupKind)).toEqual(['full:2', 'full:2']);
});

test('named lists: the qualifying hits, garbage, and every opener hit fails in_opener', () => {
  const a = art(), L = a.lists;
  checkNamedList('qualified_hits', L.qualified_hits, QUALIFIED_HITS);
  checkNamedList('garbage_in_window', L.garbage_in_window, GARBAGE_IN_WINDOW);
  checkNamedList('recon_dropped_tsd', L.recon_dropped_tsd, []);
  checkHitPositions(a, SESSIONS, ROOT, [...QUALIFIED_HITS, ...GARBAGE_IN_WINDOW, ...Object.keys(MID_GAME_NOT_QUALIFIED)]);
  const mid = a.hits.filter((h: any) => !h.in_opener);
  expect(mid.filter((h: any) => h.qualifies).map(qName).sort()).toEqual([...QUALIFIED_HITS].sort());
  expect(Object.fromEntries(mid.filter((h: any) => !h.qualifies).map((h: any) => [qName(h), h.not_qualified])))
    .toEqual(MID_GAME_NOT_QUALIFIED);
  for (const h of a.hits.filter((h: any) => h.in_opener)) {
    expect(h.qualifies, qName(h)).toBe(false);
    expect(h.not_qualified, qName(h)).toContain('in_opener');
    expect(h.lock, qName(h)).toBeLessThanOrEqual(a.window_pieces);
  }
  for (const h of mid) expect(h.lock, qName(h)).toBeGreaterThan(a.window_pieces);
  expect(L.cspin_hits.length).toBe(a.hits.length);
  expect(L.cspin_in_opener.length).toBe(HITS.pinglamb.in_opener + HITS.yachi.in_opener);
  expect(L.qualified_hits.length + L.not_qualified.length).toBe(a.hits.length);
  const off: string[] = L.window_off_board;
  for (const u of ['pinglamb', 'yachi'] as const) expect(off.filter(x => x.split(' ')[2] === u).length, u).toBe(WINDOW_OFF_BOARD[u]);
  expect(new Set(off.filter(x => a.hits.some((h: any) => qName(h) === x))).size).toBe(0);
});

test('pinned: denominators, hits, follow-ups, qualify, controls', () => {
  const a = art(), v = a.variants.cspin;
  for (const u of ['pinglamb', 'yachi'] as const) {
    expect(a.denominators[u].TST, u).toEqual(TST_DENOM[u]);
    expect(v.hits_by_player[u], u).toEqual(HITS[u]);
    expect(v.followup_by_player[u], u).toEqual(FOLLOWUP[u]);
    expect(v.followup_by_player[u].fired + total(v.followup_by_player[u].not_fired)).toBe(HITS[u].all);
    expect(a.qualify.by_player[u], u).toEqual(QUALIFY[u]);
  }
  expect(v.controls).toEqual(CONTROLS);
});

test('mutants: each rule turned off turns this red with its own symptom, or is named equivalent', () => {
  const base = serialise(run({}));
  const b = JSON.parse(base);
  const sum = (a: any, k: string) => total(Object.fromEntries(Object.entries(a.variants.cspin.hits_by_player).map(([u, x]: any) => [u, x[k]])));
  const fired = (a: any) => total(Object.fromEntries(Object.entries(a.variants.cspin.followup_by_player).map(([u, x]: any) => [u, x.fired])));
  const tst = (a: any, k = 'all') => a.denominators.pinglamb.TST[k] + a.denominators.yachi.TST[k];
  const mut = (m: Mutants) => { const s = serialise(run(m)); expect(s, JSON.stringify(m)).not.toBe(base); return JSON.parse(s); };

  let a = mut({ noMirror: true });
  expect(sum(a, 'mirrored')).toBe(0);
  expect(sum(a, 'all')).toBe(sum(b, 'all') - sum(b, 'mirrored'));

  a = mut({ noMustEmpty: true });
  expect(sum(a, 'all')).toBe(total(b.variants.cspin.controls.ablation.no_must_empty));
  expect(sum(a, 'all')).toBeGreaterThan(sum(b, 'all'));

  a = mut({ tOverlap: true });
  expect(sum(a, 'all')).toBe(total(b.variants.cspin.controls.ablation.t_overlap));
  expect(fired(a)).toBeLessThan(fired(b));

  a = mut({ rowAnchorOff1: true });
  expect(sum(a, 'all')).toBeLessThan(sum(b, 'all'));

  a = mut({ followupUnmirrored: true });
  expect(a.hits.map(hk)).toEqual(b.hits.map(hk));
  expect(fired(a)).toBeLessThan(fired(b));

  a = mut({ openerLt: true });
  expect(tst(a, 'in_opener')).toBeLessThan(tst(b, 'in_opener'));
  expect(tst(a)).toBe(tst(b));

  for (const [m] of Object.entries(EQUIVALENT))
    expect(serialise(run({ [m]: true } as Mutants)), m).toBe(base);
}, 900_000);
