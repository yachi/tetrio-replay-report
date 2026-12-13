/**
 * The `qualify` hook of the seven technique pages that share `technique-qualify.ts` (STSD, STMB Cave,
 * インペリアルクロス, ダブルダガー, BT砲, 千鳥格子, 階段のドネイト), added at yachi's request on 2026-10-23
 * (「睇埋其他中盤」): 社畜トレイン's and 欄干's rules carried over — the key cells whole pieces and never garbage,
 * 階段のドネイト's Z one piece, no Perfect Clear within DPC_LOCKS locks either side of the T.
 *
 *   1. each artefact's per-player tally is pinned, and so is every hit that does NOT qualify on the four pages where
 *      few fail (on 階段のドネイト only the tally: most fail);
 *   2. every committed verdict is re-derived by calling the hook on the hit and its digest;
 *   3. each rule turned off qualifies exactly the hits whose only failures are rules turned off; each rule
 *      fails some hit on at least one page (no single-rule mutant is required to qualify a hit: 階段のドネイト's garbage hits fail other rules too);
 *   4. every key cell is drawn filled inside its variant's window (keyOffsets throws otherwise).
 *   5. the whole-shape rule (`technique-wholeshape.ts`, yachi 2026-10-25) is part of every verdict and is turned off
 *      like the others.
 *
 * The artefacts are rebuilt byte for byte by each technique's own test; this one reads them.
 */
import { test, expect } from 'bun:test';
import { readFileSync } from 'node:fs';
import { digestCorpus, loadTranscription, type TechDigest } from '../sim/technique-facts.ts';
import { TECHNIQUES } from '../sim/techniques.ts';
import { QUALIFY_OPTIONS, keyOffsets, techniqueQualifier, type TechniqueQualifyMutants } from '../sim/technique-qualify.ts';
import { withWholeShape } from '../sim/technique-wholeshape.ts';
import { assertCorpusIsEverySessionOnDisk } from '../corpus-membership.ts';

const ROOT = `${import.meta.dir}/../../sessions`;
const SESSIONS = assertCorpusIsEverySessionOnDisk(ROOT,
  ['2026-07-22', '2026-07-24', '2026-07-28', '2026-08-01', '2026-08-09', '2026-08-14',
   '2026-08-19', '2026-08-25', '2026-09-03', '2026-09-10', '2026-09-11', '2026-09-17',
   '2026-09-18', '2026-09-19', '2026-10-03', '2026-10-09', '2026-10-12', '2026-10-20', '2026-10-22', '2026-10-29', '2026-11-01', '2026-11-05', '2026-11-17', '2026-11-19', '2026-11-23', '2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27', '2026-12-11', '2026-12-12', '2026-12-13']);

const KEYS = ['stsd', 'stmbcave', 'imperialcross', 'doubledagger', 'btcannon', 'cutcopy', 'kaidan', 'dtcannon', 'kingcrimson', 'cavetsstst', 'hamburger'] as const;

const BY_PLAYER: Record<string, any> = {
  stsd: { pinglamb: { qualified: 34, not_qualified: {} }, yachi: { qualified: 80, not_qualified: { dpc: 1, fragment: 2, ownership_unverified: 1 } } },
  stmbcave: { pinglamb: { qualified: 64, not_qualified: { not_whole_shape: 1 } }, yachi: { qualified: 121, not_qualified: { dpc: 1, not_whole_shape: 4 } } },
  imperialcross: { pinglamb: { qualified: 9, not_qualified: {} }, yachi: { qualified: 5, not_qualified: { fragment: 1 } } },
  doubledagger: { pinglamb: { qualified: 36, not_qualified: {} }, yachi: { qualified: 24, not_qualified: {} } },
  btcannon: { pinglamb: { qualified: 0, not_qualified: {} }, yachi: { qualified: 0, not_qualified: {} } },
  cutcopy: { pinglamb: { qualified: 0, not_qualified: {} }, yachi: { qualified: 2, not_qualified: { fragment: 1 } } },
  kaidan: { pinglamb: { qualified: 35, not_qualified: { fragment: 63, garbage_in_shape: 74, z_not_one_piece: 74 } }, yachi: { qualified: 60, not_qualified: { dpc: 1, fragment: 90, garbage_in_shape: 95, ownership_unverified: 2, z_not_one_piece: 132 } } },
  dtcannon: { pinglamb: { qualified: 0, not_qualified: {} }, yachi: { qualified: 37, not_qualified: { ownership_unverified: 1 } } },
  kingcrimson: { pinglamb: { qualified: 1, not_qualified: {} }, yachi: { qualified: 0, not_qualified: {} } },
  cavetsstst: { pinglamb: { qualified: 1, not_qualified: {} }, yachi: { qualified: 0, not_qualified: {} } },
  hamburger: { pinglamb: { qualified: 0, not_qualified: { dpc: 1, fragment: 33, garbage_in_shape: 8, in_opener: 5, not_stacked: 49 } }, yachi: { qualified: 0, not_qualified: { dpc: 2, fragment: 91, garbage_in_shape: 16, in_opener: 114, not_stacked: 228, ownership_unverified: 3 } } },
};

/** every hit that does not qualify, with its reasons (階段のドネイト and ハンバーガー: the tally above only) */
const NOT_QUALIFIED: Record<string, string[]> = {
  stsd: [
    "2026-07-24 m2r1 yachi lock 32 (stsd): dpc",
    "2026-08-09 m5r8 yachi lock 82 (stsd): fragment",
    "2026-08-25 m8r6 yachi lock 190 (stsd): ownership_unverified",
    "2026-11-01 m6r3 yachi lock 119 (stsd): fragment",
  ],
  stmbcave: [
    "2026-08-09 m3r3 pinglamb lock 25 (stmbcave): not_whole_shape",
    "2026-09-18 m16r2 yachi lock 30 (stmbcave): not_whole_shape",
    "2026-10-03 m2r3 yachi lock 21 (stmbcave): not_whole_shape",
    "2026-10-03 m6r7 yachi lock 286 (stmbcave): not_whole_shape",
    "2026-11-23 m5r5 yachi lock 32 (stmbcave): dpc",
    "2026-12-12 m5r5 yachi lock 38 (stmbcave): not_whole_shape",
  ],
  imperialcross: [
    "2026-08-14 m8r1 yachi lock 38 (imperialcross): fragment",
  ],
  doubledagger: [],
  btcannon: [],
  cutcopy: [
    "2026-09-18 m16r2 yachi lock 215 (cutcopy): fragment",
  ],
  dtcannon: [
    "2026-09-11 m4r5 yachi lock 107 (dtcannon): ownership_unverified",
  ],
  kingcrimson: [],
  cavetsstst: [],
};

const qName = (h: any) => `${h.session} m${h.match}r${h.round} ${h.player} lock ${h.lock} (${h.variant})`;
const art = (k: string) => JSON.parse(readFileSync(`${import.meta.dir}/../../analysis/${k}-facts.json`, 'utf8'));
let DIGESTS: Map<string, TechDigest> | null = null;
const digestOf = (h: any) => {
  DIGESTS ??= new Map(digestCorpus(SESSIONS).map(d => [`${d.file}|${d.round}|${d.user}`, d]));
  const d = DIGESTS.get(`${h.file}|${h.round_index0}|${h.player}`);
  if (!d) throw new Error(`no digest for ${qName(h)}`);
  return d;
};

test('qualify: each artefact carries the hook, its tally pinned per player, and the hits that fail it named', () => {
  for (const k of KEYS) {
    const a = art(k);
    expect(a.qualify?.by_player, k).toEqual(BY_PLAYER[k]);
    expect(a.hits.every((h: any) => typeof h.qualifies === 'boolean' && h.qualifies === (h.not_qualified.length === 0)), k).toBe(true);
    expect(a.hits.some((h: any) => h.not_qualified.includes('shape_cell_empty')), k).toBe(false);
    if (k in NOT_QUALIFIED)
      expect(a.hits.filter((h: any) => !h.qualifies).map((h: any) => `${qName(h)}: ${h.not_qualified.join(', ')}`), k)
        .toEqual(NOT_QUALIFIED[k]);
  }
});

test('qualify: every key cell is drawn filled inside its window', () => {
  for (const k of KEYS) {
    const tr = loadTranscription(TECHNIQUES[k]!.transcriptionPath);
    const offs = keyOffsets(tr, QUALIFY_OPTIONS[k]);
    for (const v of tr.variants) expect(offs.get(v.id)!.key.length, `${k} ${v.id}`).toBeGreaterThan(0);
  }
  // a cell the window leaves empty is refused
  const tr = loadTranscription(TECHNIQUES.stsd!.transcriptionPath);
  expect(() => keyOffsets(tr, { keyCells: { stsd: [[2, 2]] } })).toThrow(/not drawn filled/);
  expect(() => keyOffsets(tr, { keyCells: { stsd: [[0, 9]] } })).toThrow(/outside its window/);
});

test('qualify: every committed verdict is the hook\'s, and each rule turned off qualifies exactly the hits failing only it', () => {
  const RULES: [TechniqueQualifyMutants & { wholeShapeOff?: boolean }, string[]][] = [
    [{ allowFragments: true }, ['fragment']], [{ allowGarbage: true }, ['garbage_in_shape']],
    [{ allowSplit: true }, ['z_not_one_piece']], [{ noDpc: true }, ['dpc']], [{ wholeShapeOff: true }, ['not_whole_shape']],
    [{ allowFragments: true, allowGarbage: true, allowSplit: true, noDpc: true, wholeShapeOff: true },
     ['fragment', 'garbage_in_shape', 'z_not_one_piece', 'dpc', 'not_whole_shape']],
  ];
  const live = new Set<string>();
  // ハンバーガー's `in_opener` and `not_stacked` are its own wrappers (hamburger-cover.ts's withMidGameOnly and
  // withStackedOnly), outside this module's rules: read every verdict without them, and hamburger.test.ts checks them
  const generic = (h: any) => {
    const nq = h.not_qualified.filter((x: string) => x !== 'in_opener' && x !== 'not_stacked');
    return { ...h, qualifies: nq.length === 0, not_qualified: nq };
  };
  for (const k of KEYS) {
    const P = TECHNIQUES[k]!;
    const a = { ...art(k), hits: art(k).hits.map(generic) };
    const opts = QUALIFY_OPTIONS[k];
    const base = withWholeShape(P.transcriptionPath, techniqueQualifier(P.transcriptionPath, opts));
    for (const h of a.hits) expect(base(h, digestOf(h)), qName(h)).toEqual({ qualifies: h.qualifies, not_qualified: h.not_qualified });
    for (const [m, rules] of RULES) {
      const q = withWholeShape(P.transcriptionPath, techniqueQualifier(P.transcriptionPath, opts, m), { off: m.wholeShapeOff });
      const want = a.hits.filter((h: any) => h.not_qualified.every((x: string) => rules.includes(x))).map(qName);
      const got = a.hits.filter((h: any) => q(h, digestOf(h)).qualifies).map(qName);
      expect(got, `${k} ${JSON.stringify(m)}`).toEqual(want);
      if (a.hits.some((h: any) => h.not_qualified.some((x: string) => rules.includes(x)))) live.add(JSON.stringify(m));
    }
  }
  // every rule fails some hit in the corpus (a hit failing only it is not required: 階段's garbage hits also fail others)
  for (const [m] of RULES) expect(live.has(JSON.stringify(m)), JSON.stringify(m)).toBe(true);
}, 1_800_000);
