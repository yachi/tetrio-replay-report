#!/usr/bin/env python3
"""The most-covering bag-2 end shapes per opener on the six-line PC page (docs/pc6-openers.html).

yachi, 2026-12-05: 「有冇可能每個opening 都show 幾款高機率二巡3巡」. CONSTRUCTED and quarantined like
analysis/pc6-openers.json: nobody played these deals, report_eligible false, in no count.

  input  <out.tsv> [j/n [done]] one line per board with a PC: name#tiling|tiling...; <out.tsv>.tasks has one task a line,
                               "name -" (the whole board) or "name P" (only bag-2 orders starting with P, pc6-rs SETUPS_PART).
                               With j/n only job j's tasks of n jobs (j = all: every job's), by cost (pc.secs in
                               pc6-openers.json; a board over one worker's share is split into its 7 first-piece parts, then
                               LPT, each task to the least-loaded worker slot), heaviest first within the job. A
                               done file ("name part" a line, as .tasks) leaves out the tasks an earlier run finished
  merge  <pc6.jsonl> <out>     analysis/pc6-openers-setups.json from pc6-rs SETUPS=1 NOATK=1 output
  --check                      md5s, every board's total equals its f0 count in pc6-openers.json, the greedy gains are
                               consistent, and every worked deal replays (bag 2 ends on the shape, bag 3 clears all rows)

A shape is the board after bag 2 (rows still to clear and the hold). It covers a (bag-2 order, bag-3 pair) deal when some play
reaches it on that deal and a 6-line PC follows; the f = 0 count of pc6-openers.json is the union over shapes. The crate picks
shapes greedily by new deals covered (ties to the smaller key), up to 5, stopping once a pick adds under 1% of the PC deals.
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


PART_FACTOR = 1 / 7  # one first-piece part of a board costs about this share of the whole board (pc6-rs SETUPS_PART=<piece>).
                     # Measured on the CI runners (run 47570640653, four tasks at a time on 4 vCPUs): a whole board takes
                     # 18-33 s of wall per pc.secs, one part 7-16 s per (pc.secs / 3), i.e. the 7 parts together cost about
                     # what the whole board does. (A single process on an idle machine had shown 2.2x for b337, 2026-12-05.)
SECS_PER_PC = 25     # CI wall seconds per pc.secs for a whole board in that setting, the median of the same run

def tasks(art, ls, n, workers=4, done=()):
    """Every job's tasks, (line, part) with part '' for the whole board or one first piece of bag 2.

    yachi, 2026-12-05: 「最好就constant 時間per job」. A board costing more than one worker's even share is split into
    its 7 first-piece parts (disjoint orders, unioned exactly by SETUPS_MERGE), repeated until no whole board exceeds the
    share; then LPT: heaviest task first, to the least-loaded worker over all n * workers slots (ties: the job with the
    smaller total, then k). Keying on a job's makespan instead (Neon, 2026-12-05) charges a task the job's existing max
    even when one of its workers is idle, so it packed the low-k jobs with zero slack.

    `done` is a set of (board, part) already computed by an earlier run (part '-' for a whole board): those tasks are left
    out, and a board with any part done stays split by first piece, so its remaining parts union with the earlier ones."""
    import heapq
    cost = {l: art['boards'][int(l.split('#')[0][1:])]['pc'].get('secs', 0) for l in ls}
    name = {l: l.split('#')[0] for l in ls}
    left = {l: [p for p in 'IOTSZJL' if (name[l], p) not in done] for l in ls}
    ls = [l for l in ls if (name[l], '-') not in done and left[l]]
    split = {l for l in ls if len(left[l]) < 7}
    while True:
        tot = sum(cost[l] * (len(left[l]) * PART_FACTOR if l in split else 1) for l in ls)
        share = tot / (n * workers)
        more = {l for l in ls if l not in split and cost[l] > share}
        if not more:
            break
        split |= more
    items = []
    for l in ls:
        if l in split:
            items += [(cost[l] * PART_FACTOR, l, p) for p in left[l]]
        else:
            items.append((cost[l], l, ''))
    jobs = [([0.0] * workers, []) for _ in range(n)]

    def after(h, c):
        h = sorted(h); h[0] += c; return h
    for c, l, p in sorted(items, key=lambda t: (-t[0], t[1], t[2])):
        k = min(range(n), key=lambda k: (min(jobs[k][0]), sum(jobs[k][0]), k))
        jobs[k] = (after(jobs[k][0], c), jobs[k][1] + [(l, p)])
    return [t for _, t in jobs]


def check_board(name, r, b):
    assert r['total'] == b['pc']['f0']['n'], f'{name}: total {r["total"]} != f0 {b["pc"]["f0"]["n"]}'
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
        ts = [(l, '') for l in ls]
        if len(a) > 2:
            j, n = a[2].split('/')
            done = {tuple(t.split()) for t in open(a[3]) if t.strip()} if len(a) > 3 else set()
            jobs = tasks(art, ls, int(n), done=done)
            ts = [t for job in jobs for t in job] if j == 'all' else jobs[int(j)]
            ls = sorted({l for l, _ in ts}, key=ls.index)
        open(a[1], 'w').write('\n'.join(ls) + ('\n' if ls else ''))
        with open(a[1] + '.tasks', 'w') as f:
            for l, p in ts:
                f.write(f"{l.split('#')[0]} {p or '-'}\n")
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
