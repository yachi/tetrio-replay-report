#!/usr/bin/env python3
"""The most-covering bag-2 end shapes per opener on the six-line PC page (docs/pc6-openers.html).

yachi, 2026-12-05: 「有冇可能每個opening 都show 幾款高機率二巡3巡」. CONSTRUCTED and quarantined like
analysis/pc6-openers.json: nobody played these deals, report_eligible false, in no count.

  input  <out.tsv> [j/n]        one line per board with a PC: name#tiling|tiling...; with j/n only job j's boards of n jobs
                               (j = all: every job's), LPT on the measured seconds in pipeline/sim/pc6-setups-cost.tsv
  run    <tsv> <dir> <pc6>     run those lines with pc6-rs SETUPS, four at a time under RSS_CAP_MB, one <dir>/<name>.jsonl each
  merge  <pc6.jsonl> <out>     analysis/pc6-openers-setups.json from pc6-rs SETUPS=1 NOATK=1 output
  sample <pc6> <board>...      re-run those boards through the built crate with FASTGEN_CHECK, GEN2_CHECK and KIDS_CHECK
                               (the bit-parallel movegen against pc-solver-rs's and its own cell-by-cell copy, NOATK
                               children against the attack-keeping ones), then with SETUPS_REF (the plain recursive walk),
                               and require both records to equal the committed artefact's; light boards only, for CI
  --check                      md5s, every board's total equals its f0 count in pc6-openers.json, the greedy gains are
                               consistent, and every worked deal replays (bag 2 ends on the shape, bag 3 clears all rows)

A shape is the board after bag 2 (rows still to clear and the hold). It covers a (bag-2 order, bag-3 pair) deal when some play
reaches it on that deal and a 6-line PC follows; the f = 0 count of pc6-openers.json is the union over shapes. The crate picks
shapes greedily by new deals covered (ties to the smaller key), up to 5; it would also stop once a pick adds under 1% of the PC
deals, but on the committed boards that never fires (every board has five), so the page says only 「最多五個」.
Like every figure on the page it is clairvoyant: the player is assumed to know the whole deal when choosing the shape.
"""
import importlib.util, json, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ART = os.path.join(REPO, 'analysis', 'pc6-openers.json')
OUT = os.path.join(REPO, 'analysis', 'pc6-openers-setups.json')
SCHEMA = 'pc6-openers-setups/1'
DEN = 5040 * 42


def _mod(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, rel))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


EX = _mod('emit_pc6_examples', 'pipeline/sim/emit-pc6-examples.py')


def lines(art, em):
    out = []
    for i, b in enumerate(art['boards']):
        if not (b['pc'].get('f0') or {}).get('n'):
            continue
        cs, hold = b['key'].split('|')
        cells = [(int(c) % 10, int(c) // 10) for c in cs.split(',')]
        want = set('IJLOSZT') - ({hold} if hold != '.' else set())
        tl = sorted(t2 for t2 in em.tilings(cells) if {k for k, _ in t2} == want)
        assert tl, b['key']
        out.append(f"b{i}#{'|'.join(em.fmt(x) for x in tl)}")
    return out


COST = os.path.join(REPO, 'pipeline', 'sim', 'pc6-setups-cost.tsv')
RSS_CAP_MB = 13000   # a GitHub ubuntu-24.04 runner has 16 GB; the running tasks' measured peaks must sum to at most this


def costs():
    """{board: (secs, rss_mb)} measured once per board (pipeline/sim/pc6-setups-cost.tsv)."""
    out = {}
    for t in open(COST):
        if t.strip() and not t.startswith('#'):
            n, s, r = t.split()
            out[n] = (float(s), int(r))
    return out


def tasks(ls, n, workers=4):
    """Every job's lines, whole boards only, LPT on the measured seconds over all n * workers slots.

    yachi, 2026-12-06: 「calculate physical limit … optimize until limit is hit」. Measured 2026-12-06: the 324 boards sum
    to about 6400 CPU-s, the largest is about 110 s and 4.9 GB, so with n jobs of 4 workers no job can finish in under
    max(110 s, 6400 / 4n); splitting a board by first piece (SETUPS_PART) costs about 3.2x its CPU (b288's 7 parts) and
    so never pays. Heaviest board first, to the least-loaded worker slot (ties: the job with the smaller total, then k)."""
    cost = costs()
    name = {l: l.split('#')[0] for l in ls}
    miss = [name[l] for l in ls if name[l] not in cost]
    assert not miss, f'no measured cost for {miss[:5]}: re-measure and add them to {COST}'
    jobs = [([0.0] * workers, []) for _ in range(n)]
    for l in sorted(ls, key=lambda l: (-cost[name[l]][0], name[l])):
        k = min(range(n), key=lambda k: (min(jobs[k][0]), sum(jobs[k][0]), k))
        h = sorted(jobs[k][0]); h[0] += cost[name[l]][0]
        jobs[k] = (h, jobs[k][1] + [l])
    return [t for _, t in jobs]


def run(tsv, outdir, binp, workers=4):
    """Run a job's lines, heaviest first, at most `workers` at a time and the running ones' measured peak RSS summing to at
    most RSS_CAP_MB (one task always runs, whatever its size). Each board writes <outdir>/<name>.jsonl when done."""
    import subprocess, time
    cost = costs()
    todo = [l for l in open(tsv).read().split('\n') if l]
    todo.sort(key=lambda l: -cost[l.split('#')[0]][0])
    env = dict(os.environ, SETUPS='1', NOATK='1', JOBS='1')
    running, t0, bad = {}, time.time(), []
    while todo or running:
        used = sum(cost[n][1] for n in running)
        pick = next((l for l in todo if not running or (len(running) < workers
                     and used + cost[l.split('#')[0]][1] <= RSS_CAP_MB)), None)
        if pick is not None:
            todo.remove(pick)
            n = pick.split('#')[0]
            f = open(os.path.join(outdir, n + '.tmp'), 'w')
            p = subprocess.Popen([binp], stdin=subprocess.PIPE, stdout=f, env=env, text=True)
            p.stdin.write(pick + '\n'); p.stdin.close()
            running[n] = (p, f, time.time())
            continue
        time.sleep(0.2)
        for n, (p, f, ts) in list(running.items()):
            if p.poll() is None:
                continue
            f.close(); del running[n]
            if p.returncode:
                bad.append(n); print(f'{n} FAILED rc={p.returncode}', flush=True); continue
            os.replace(os.path.join(outdir, n + '.tmp'), os.path.join(outdir, n + '.jsonl'))
            print(f'{n} {time.time() - ts:.1f}s (measured {cost[n][0]}s) at {time.time() - t0:.0f}s', flush=True)
    assert not bad, f'failed: {bad}'


def check_board(name, r, b):
    assert r['total'] == b['pc']['f0']['n'], f'{name}: total {r["total"]} != f0 {b["pc"]["f0"]["n"]}'
    assert 1 <= len(r['setups']) <= 5, f'{name}: {len(r["setups"])} shapes, the cap is 5'
    gains = [s['gain'] for s in r['setups']]
    assert gains == sorted(gains, reverse=True) and all(g > 0 for g in gains), f'{name}: gains'
    assert sum(gains) <= r['total'] and all(s['cov'] >= s['gain'] for s in r['setups'])
    assert r['setups'] and r['setups'][0]['cov'] == r['setups'][0]['gain']
    for k, s in enumerate(r['setups']):
        assert 0 <= s['order'] < 5040 and 0 <= s['j'] < 42
        e = dict(s, f=0, target=s['atk'])
        got = {}

        def mid(d, rows, hold, got=got):
            if d == 6:
                got['rows'] = [sum(1 << x for x in rw) for rw in rows]
                got['hold'] = hold
        EX.replay(dict(r, name=name), e, mid)
        rows = got['rows']
        h = len(rows)
        while rows and rows[-1] == 0:
            rows = rows[:-1]
        assert (rows, h, got['hold']) == (s['rows'], s['h'], s['hold']), f'{name}: setup {k} does not end on its shape'
        assert len({json.dumps([x['rows'], x['h'], x['hold']]) for x in r['setups']}) == len(r['setups'])


def main(a):
    em = EX._em()
    art = json.load(open(ART))
    if a[0] == 'input':
        ls = lines(art, em)
        if len(a) > 2:
            j, n = a[2].split('/')
            jobs = tasks(ls, int(n))
            ls = [l for job in jobs for l in job] if j == 'all' else jobs[int(j)]
        open(a[1], 'w').write('\n'.join(ls) + ('\n' if ls else ''))
    elif a[0] == 'run':
        run(a[1], a[2], a[3])
    elif a[0] == 'merge':
        recs = [json.loads(l) for l in open(a[1]) if l.strip()]
        names = [l.split('#')[0] for l in lines(art, em)]
        by = {r['name']: r for r in recs}
        assert len(by) == len(recs) and sorted(by) == sorted(names), 'one record per input line'
        recs = [by[n] for n in names]
        for r in recs:
            r.pop('secs', None)
            check_board(r['name'], r, art['boards'][int(r['name'][1:])])
        doc = {'schema': SCHEMA, 'constructed': True, 'report_eligible': False,
               'md5': {'pc6-openers.json': EX.md5(ART), 'pc6-rs': EX.crate_md5()},
               'den': DEN,
               'rule': 'f = 0; a shape is the board after bag 2 (rows still to clear, hold); greedy by new (bag-2 order, '
                       'bag-3 pair) deals covered, ties to the smaller key, up to 5, stop when a pick adds under 1% of '
                       'the PC deals; worked deal = lowest new deal of the order with most new deals',
               'boards': {r['name']: {k: v for k, v in r.items() if k != 'name'} for r in recs}}
        with open(a[2], 'w') as f:
            json.dump(doc, f, ensure_ascii=False, separators=(',', ':')); f.write('\n')
    elif a[0] == 'sample':
        import subprocess
        doc = json.load(open(OUT))
        assert doc['md5']['pc6-rs'] == EX.crate_md5(), 'stale: pc6-rs moved'
        by = {l.split('#')[0]: l for l in lines(art, em)}
        for name in a[2:]:
            for extra in ({'FASTGEN_CHECK': '1', 'GEN2_CHECK': '1', 'KIDS_CHECK': '1'},
                          {'SETUPS_REF': '1', 'FASTGEN_CHECK': '1'}):
                env = dict(os.environ, SETUPS='1', NOATK='1', JOBS='1', **extra)
                out = subprocess.run([a[1]], input=by[name] + '\n', capture_output=True, text=True, env=env, check=True).stdout
                r = json.loads(out)
                r.pop('secs', None)
                assert r.pop('name') == name
                assert r == doc['boards'][name], f'{name} under {sorted(extra)}: differs from the committed artefact'
            print(f'pc6 setups sample: {name} equal under the movegen checks and SETUPS_REF')
    elif a[0] == '--check':
        doc = json.load(open(OUT))
        assert doc['schema'] == SCHEMA and doc['report_eligible'] is False and doc['den'] == DEN
        assert doc['md5']['pc6-openers.json'] == EX.md5(ART), 'stale: pc6-openers.json moved'
        assert doc['md5']['pc6-rs'] == EX.crate_md5(), 'stale: pc6-rs moved'
        want = [l.split('#')[0] for l in lines(art, em)]
        assert sorted(doc['boards']) == sorted(want)
        n = 0
        for name in want:
            check_board(name, doc['boards'][name], art['boards'][int(name[1:])]); n += len(doc['boards'][name]['setups'])
        print(f'pc6 setups: {len(want)} boards, {n} shapes replayed')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
