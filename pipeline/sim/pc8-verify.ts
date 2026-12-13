// Replays a pc8-rs `S2PATH=1` line (stderr `PATH {...}`) through the vendored engine, no 180 rotation,
// and checks every lock lands on the claimed cells with the claimed lines and spin, and that the engine's
// own attack (`rawGarbage`, before cancellation) equals the Rust claim lock by lock.
// Usage: bun pipeline/sim/pc8-verify.ts <file with PATH lines> [--date YYYY-MM-DD]
import { readFileSync } from 'node:fs';
import { newEngine, reach, applyCells, emptyGrid, cloneGrid, inputsOf, DEMO_OPTIONS, type Grid } from './route-demos.ts';
import { createEngine } from './vendor/teto/create-engine.mjs';
import { TL_DEFAULTS } from './oracle-source.ts';
import { instrumentEngine } from './emit-replay.ts';

const args = process.argv.slice(2);
const di = args.indexOf('--date');
const date = di >= 0 ? args[di + 1]! : '2024-06-01';
const file = args.find((a, i) => !a.startsWith('--') && args[i - 1] !== '--date')!;
const routes = { source: { fetched: date } };
// Season 1 attack (pc8-rs `lock_attack`): B2B CHAINING on. TL_DEFAULTS leaves `b2bchaining` unset (falsy),
// which is the later surge-era rule and under-counts a b2b level >= 2 (found 2026-12-11: TSD, TSS, quad PC
// with combo 1 is 17 chained, 16 unchained). `--no-chain` restores the old behaviour.
const chain = !args.includes('--no-chain');
const playEngine = () => createEngine({ ...TL_DEFAULTS, ...DEMO_OPTIONS, b2bchaining: chain }, 'demo',
  [{ gameid: 'demo', userid: 'demo', username: 'demo' }], new Date(`${date}T00:00:00Z`)) as any;
const SPIN_WANT: Record<number, string | null> = { 0: null, 1: 'mini', 2: 'normal' };

function gridOf(rows: number[]): Grid {
  const g = emptyGrid();
  rows.forEach((r, y) => { for (let x = 0; x < 10; x++) if (r >> x & 1) g[y]![x] = 'g'; });
  return g;
}

let bad = 0;
for (const line of readFileSync(file, 'utf8').split('\n')) {
  const m = line.match(/PATH (\{.*\})\s*$/);
  if (!m) continue;
  const P = JSON.parse(m[1]!);
  const steps = P.steps as any[];
  const scratch = newEngine(routes);
  let grid = gridOf(steps[0].rows);
  const start = cloneGrid(grid);
  const placements: { hold?: boolean; edges: any[] }[] = [];
  let pendingHold = false, claimed = 0;
  const want: { piece: string; cells: number[]; lines: number; spin: number; atk: number }[] = [];
  for (const s of steps) {
    if (s.kind === 'hold') { pendingHold = true; continue; }
    const target = [...s.cells].map((a: number) => a);
    const paths = reach(scratch, grid, s.piece, target, { no180: true });
    const ws = s.lines > 0 && s.piece === 'T' ? SPIN_WANT[s.spin] : undefined;
    const p = ws === undefined ? paths[0] : paths.find(q => (q.spin === 'none' ? null : q.spin) === ws);
    if (!p) { console.log(`seq ${P.seq} d${s.d} ${s.piece} cells ${target} spin ${s.spin}: NO ENGINE PATH (${paths.map(q => q.spin)})`); bad++; break; }
    placements.push({ hold: s.kind === 'swap' || pendingHold, edges: p.edges });
    pendingHold = false;
    const cleared = applyCells(grid, s.piece, target);
    if (cleared.length !== s.lines) { console.log(`d${s.d}: lines ${cleared.length} vs claim ${s.lines}`); bad++; }
    claimed += s.atk;
    want.push({ piece: s.piece, cells: target, lines: s.lines, spin: s.spin, atk: s.atk });
  }
  if (want.length !== placements.length) continue;
  // play it for real on a fresh engine from the start board
  const eng = playEngine();
  eng.board.state = start.map(r => r.map(c => (c ? { mino: 'gb', connections: 0 } : null)));
  const seq = P.seq as string;
  eng.queue.splice(0, eng.queue.length, ...[...seq.slice(1)].map(c => c.toLowerCase()));
  // a board carried with a held piece (`hex:P`) starts with P in hold: step 0's `hold` is pc8-rs's piece code (K = IOTSZJL, 0 = none)
  const h0 = steps[0].hold as number;
  eng.held = h0 ? 'IOTSZJL'[h0 - 1]!.toLowerCase() : null;
  eng.initiatePiece(seq[0]!.toLowerCase());
  const rec = instrumentEngine(eng);
  const { inputs, frames } = inputsOf(placements as any);
  const by = new Map<number, any[]>();
  for (const [fr, type, k] of inputs) { if (!by.has(fr)) by.set(fr, []); by.get(fr)!.push({ frame: fr, type, data: { key: k, subframe: 0 } }); }
  for (let fr = 0; fr <= frames && rec.locks.length < want.length; fr++) eng.tick(by.get(fr) || []);
  let total = 0, okLocks = 0;
  const per: string[] = [];
  rec.locks.forEach((lk: any, i: number) => {
    const w = want[i]!;
    const [, place, lines, spin, , , attack] = lk;
    total += attack;
    const sOk = lines === 0 || spin === w.spin;
    const ok = lines === w.lines && sOk && attack === w.atk;
    if (ok) okLocks++;
    per.push(`${w.piece}${lines ? lines : ''}${spin === 2 ? 'T' : spin === 1 ? 'm' : ''}:${attack}${attack === w.atk ? '' : `≠${w.atk}`}${lines === w.lines && sOk ? '' : `[claim l${w.lines}s${w.spin} got l${lines}s${spin} ${place}]`}`);
  });
  const pc = eng.board.perfectClear;
  const good = okLocks === want.length && rec.locks.length === want.length && total === P.pc;
  if (!good) bad++;
  console.log(`${good ? 'OK ' : 'BAD'} seq ${seq} claim ${P.pc} engine ${total} locks ${rec.locks.length}/${want.length} pcs ${rec.pcs} ${per.join(' ')}`);
}
process.exit(bad ? 1 : 0);
