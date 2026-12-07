/**
 * The case-only half of `technique-facts.ts`'s digest: one oracle replay of one Case, reduced to
 * what the technique matcher reads, and cached per Case by `oracle-cache.ts` (`case:techDigest`).
 *
 * It lives here, not in `technique-facts.ts`, because the cache key hashes `pipeline/sim` and nothing
 * else: `oracle-cache.test.ts` walks this file's import closure and requires it to stay inside
 * `pipeline/sim`, which `technique-facts.ts` (through `route-facts.ts`) does not. Every technique,
 * DPC and Second PC artefact is built from this; their byte-rebuild tests are what catch a change.
 *
 * The entry is filled on first use, not by `oracle-cache.ts --warm`: warming it cost each CI typescript
 * shard 12-26 s (measured once, PR #226's run) while the shards' wall time is set by their longest files.
 */
import { loadCases, runCaseOracle, verifiedIndex } from './verified-prefix.ts';
import { cachedCaseValue } from './oracle-cache.ts';

const H = 40, W = 10;
export interface TechLockLite {
  piece: string; spin: string; cleared: number;
  cells: { row: number; col: number }[]; clearedRows: number[]; garbage: number; mapOk: boolean;
}
export interface TechTSpinLock { i: number; board: string[] }
const rowsOf = (b: any[][] | undefined): string[] =>
  b ? b.map(r => r.map((x: any) => x == null ? '.' : String(x)).join('')) : Array(H).fill('.'.repeat(W));

/** The case-only part of a digest: one oracle replay, reduced. Cached by `oracle-cache.ts` per Case. */
export interface CaseDigest { v: number; locks: TechLockLite[]; tspins: TechTSpinLock[] }
function digestCase(c: ReturnType<typeof loadCases>[number]): CaseDigest {
  const r = runCaseOracle(c);
  const v = verifiedIndex(r, c.truth);
  const G = new Array(r.locks.length).fill(0);
  for (const g of r.garbageEvents) if (g.lockIndex < G.length) G[g.lockIndex] += g.amt;
  const locks: TechLockLite[] = [];
  const tspins: TechTSpinLock[] = [];
  for (let k = 0; k < r.locks.length; k++) {
    const lk = r.locks[k]!;
    const clearedRows = [...(r.records[k]?.clearedRows ?? [])];
    const before = k > 0 ? rowsOf(r.boards[k - 1] as any) : rowsOf(undefined);
    const after = r.boards[k] ? rowsOf(r.boards[k] as any) : null;
    // the row map, verified against the engine's own next board (occupancy, above the garbage)
    let mapOk = false;
    if (after) {
      const g = before.map(s => s.split('').map(x => x !== '.'));
      for (const q of lk.cells) if (q.row >= 0 && q.row < H && q.col >= 0 && q.col < W) g[q.row]![q.col] = true;
      const cl = new Set(clearedRows);
      const kept = g.filter((_, i) => !cl.has(i));
      while (kept.length < H) kept.unshift(new Array(W).fill(false));
      const pred = kept.slice(G[k]);
      mapOk = pred.every((row, i) => row.every((x, cc) => x === (after[i]![cc] !== '.')));
    }
    locks.push({ piece: lk.piece, spin: lk.spin, cleared: lk.cleared,
                 cells: lk.cells.map(q => ({ row: q.row, col: q.col })), clearedRows, garbage: G[k], mapOk });
    if (lk.piece === 'T' && lk.spin !== 'none' && lk.cleared > 0) tspins.push({ i: k, board: before });
  }
  return { v, locks, tspins };
}
export const cachedTechDigest = (c: ReturnType<typeof loadCases>[number]): CaseDigest =>
  cachedCaseValue('techDigest', c, () => digestCase(c));
