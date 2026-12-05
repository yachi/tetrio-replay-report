// Extract every decision point (one per piece locked) from .ttrm replays, as JSONL for the
// cold-clear coach. The extraction is pipeline/sim/cc-positions.ts; this keeps `clutch: false`, as
// this tool always has (it feeds the bot, not a published figure).
//
// The habit detectors (tools/cc-coach/habits) also read three fields cc-positions.ts does not write,
// added here so that file, which cspin-miss.ts's artefacts hash, stays as it is:
//   session           the night, read off the match file's name (replay-<date>-NN.ttrm)
//   played.keys       every key pressed from the lock before to this lock, in order, `hold` included
//   played.pieceTime  frames from this decision's start state (the spawn) to its lock
// The keys come from a second engine run over the same events, the way emit-finesse-facts.ts records
// them (the engine flushes its key cache every tick); its lock count must equal the first run's.
import { loadCases } from '../../pipeline/sim/verified-prefix.ts';
import { extractPositions, TL_DEFAULTS } from '../../pipeline/sim/cc-positions.ts';
import { createEngine } from '../../pipeline/sim/vendor/teto/create-engine.mjs';
import { writeFileSync } from 'fs';

function keysPerLock(c: any): string[][] {
  const player = c.rawPlayer, o = player.replay.options;
  const players = c.rawRound.map((p: any) => ({ gameid: p.replay.options.gameid, userid: p.id, username: p.username }));
  const eng: any = createEngine({ ...TL_DEFAULTS, clutch: false, ...o, g: o.g ?? TL_DEFAULTS.g }, o.gameid, players);
  let own: string[] = [];
  const arm = () => {
    const a: any = [];
    a.push = (...x: string[]) => { own.push(...x); return Array.prototype.push.apply(a, x); };
    eng.resCache.keys = a;
  };
  arm();
  const out: string[][] = [];
  eng.events.on('falling.lock', () => { out.push(own); own = []; });
  const byFrame = new Map<number, any[]>();
  for (const e of player.replay.events) { if (!byFrame.has(e.frame)) byFrame.set(e.frame, []); byFrame.get(e.frame)!.push(e); }
  const maxF = player.replay.frames ?? 20000;
  try {
    for (let f = 0; f <= maxF; f++) { const r = eng.tick(byFrame.get(f) || []); arm(); if (r && r.topout) break; }
  } catch { /* the same topout the extraction hits */ }
  return out;
}

const dir = process.env.REPLAY_DIR!;
const out: string[] = [];
const roundsMeta: any[] = [];
for (const c of loadCases(dir)) {
  const { positions, meta } = extractPositions(c, { clutch: false });
  const keys = keysPerLock(c);
  if (keys.length !== meta.locks) throw new Error(`${c.file} r${c.round} ${c.user}: ${keys.length} key lists for ${meta.locks} locks`);
  const m = /(\d{4}-\d{2}-\d{2})/.exec(c.file);
  if (!m) throw new Error(`no date in ${c.file}`);
  roundsMeta.push(meta);
  for (const p of positions) {
    p.session = m[1];
    p.played.keys = keys[p.lock];
    p.played.pieceTime = p.played.frame - p.frame;
    out.push(JSON.stringify(p));
  }
}
writeFileSync(process.env.OUT!, out.join('\n') + '\n');
writeFileSync(process.env.OUT! + '.rounds.json', JSON.stringify(roundsMeta, null, 1));
console.error('positions', out.length, 'rounds', roundsMeta.length,
  'roundOk', roundsMeta.filter(r => r.roundOk).length, 'bagOk', roundsMeta.filter(r => r.bagOk).length);
