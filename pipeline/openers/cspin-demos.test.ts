/**
 * The C-Spin constructed demos (`analysis/cspin-demos.json`, from `pipeline/sim/emit-technique-demos.ts
 * --technique cspin`; the planner is the shared `technique-demos.ts`, this page's half `technique-demos-cspin.ts`).
 *
 * NO DEMO IS BUILT AND NO CHAIN IS PLANNED, and this file pins why:
 *
 *  - every board's cell count is re-counted from the transcription, and each reason's figure follows from it;
 *  - the TST board's 52 non-T cells need 13 pieces, one more than the planner's dealing ever gives (each non-T kind
 *    at most once a bag, two bags), which the reason states;
 *  - the boards that are not a multiple of four say so; the opener boards say they hold no T-spin;
 *  - the window (`technique-facts.ts` windowMatch, both hands) fires exactly once on the TST board, in the hand the
 *    transcription records, and on no other board.
 *
 * The planner's mutants are EQUIVALENT here (with no chain nothing reaches them) and asserted byte-identical.
 *
 * NOT CORPUS DATA. Nobody played these games.
 *
 * Run: bun test pipeline/openers/cspin-demos.test.ts
 */
import { test, expect } from 'bun:test';
import { readFileSync } from 'node:fs';
import { build, serialise, drawnCells, type DemoMutants } from '../sim/technique-demos.ts';
import { prepare, windowMatch } from '../sim/technique-facts.ts';
import { CSPIN } from '../sim/technique-profile-cspin.ts';
import { CSPIN_DEMOS } from '../sim/technique-demos-cspin.ts';

const ART_PATH = `${import.meta.dir}/../../analysis/cspin-demos.json`;
const committedText = readFileSync(ART_PATH, 'utf8');
const committed = JSON.parse(committedText);
const TR = JSON.parse(readFileSync(CSPIN_DEMOS.transcriptionPath, 'utf8'));
const byId = new Map<string, any>(TR.nodes.map((n: any) => [n.id, n]));
const reason: Record<string, string> = Object.fromEntries(committed.unbuilt.map((u: any) => [u.node, u.reason]));

/** Every board's filled cells, a drawn U (the T) included. */
const CELLS: Record<string, number> = {
  'opener': 28, 'opener.muted': 28, 'tst.spin': 56, 'tst.after': 26, 'tst.after.muted': 26, 'tsd': 54,
};
const OPENERS = ['opener', 'opener.muted'];
const LIMIT = '唔係 4 嘅倍數';

const fresh = build(CSPIN, CSPIN_DEMOS);
const count = (id: string) => drawnCells(byId.get(id).rows, TR.empty_letters).size;
const uCount = (id: string) => byId.get(id).rows.join('').split('U').length - 1;

function windowFits(id: string): string[] {
  const rows = byId.get(id).rows.map((r: string) => [...r].map(ch => ch === '-' || ch === 'U' ? '.' : 'x').join(''));
  const board = [...Array(40 - rows.length).fill('.'.repeat(10)), ...rows];
  const TS = [[[0, 0], [0, 1], [0, 2], [1, 1]], [[1, 0], [1, 1], [1, 2], [0, 1]],
              [[0, 0], [1, 0], [2, 0], [1, 1]], [[0, 1], [1, 1], [2, 1], [1, 0]]];
  const out: string[] = [];
  for (const P of prepare(TR, TR.variants[0])) for (let r = 0; r < 40; r++) for (let c = 0; c < 10; c++) for (const s of TS) {
    const cells = s.map(([dr, dc]) => ({ row: r + dr!, col: c + dc! }));
    if (cells.some(q => q.row >= 40 || q.col >= 10 || board[q.row]![q.col] !== '.')) continue;
    if (windowMatch(board, cells, P)) out.push(P.mirrored ? 'mirrored' : 'as drawn');
  }
  return out;
}

test('byte rebuild: the committed demos are what the planner produces now', () => {
  expect(serialise(fresh)).toBe(committedText);
});

test('quarantined and constructed; no chain, no demo; every board unbuilt exactly once', () => {
  expect(committed.report_eligible).toBe(false);
  expect(committed.constructed).toBe(true);
  expect(committed.demos).toEqual([]);
  expect(CSPIN_DEMOS.chains).toEqual([]);
  expect(committed.unbuilt.map((u: any) => u.node).sort()).toEqual(TR.nodes.map((n: any) => n.id).sort());
  expect(Object.keys(CELLS).sort()).toEqual(TR.nodes.map((n: any) => n.id).sort());
});

test('every board\'s cell count, re-derived, and each reason follows from it', () => {
  for (const [id, n] of Object.entries(CELLS)) {
    expect(count(id), id).toBe(n);
    if (OPENERS.includes(id)) { expect(reason[id], id).toContain('28 格'); continue; }
    const nonT = n - uCount(id);
    if (nonT % 4) expect(reason[id], id).toContain(LIMIT);
    else {
      // the TST board: whole pieces, but one more than two bags of six non-T kinds can deal
      expect(nonT / 4, id).toBe(13);
      expect(reason[id], id).toContain('13 粒');
    }
  }
});

test('the window fires once on each agreement drawing, and on the variant board, in their hands, and on no other board', () => {
  const agree = new Map<string, boolean>(TR.variants[0].agreement.map((a: any) => [a.board, a.mirrored]));
  for (const n of TR.nodes) {
    const want = n.id === TR.variants[0].board ? ['as drawn'] : agree.has(n.id) ? [agree.get(n.id) ? 'mirrored' : 'as drawn'] : [];
    expect(windowFits(n.id), n.id).toEqual(want);
  }
});

const T = 300_000;

/** MEASURED EQUIVALENT: with no chain, nothing reaches the move search, the spin check or the arbiter. */
test('equivalent: the planner mutants change nothing (no chain reaches what they turn off)', () => {
  for (const m of ['noReach', 'baseSeeded', 'noSpinCheck', 'no180'] as (keyof DemoMutants)[])
    expect(serialise(build(CSPIN, CSPIN_DEMOS, { [m]: true })), m).toBe(committedText);
}, T);
