#!/usr/bin/env python3
"""Worked bag-2 + Perfect Clear examples for the six-line PC opener page (docs/pc6-openers.html).

CONSTRUCTED and quarantined like analysis/pc6-openers.json: nobody played these deals, report_eligible false, in no count.

  input  <out.tsv>             one line per board with a PC: name#tiling|tiling...\tf0_mode\tf0_hi\tf1_mode
  merge  <pc6.jsonl> <out>     analysis/pc6-openers-examples.json from pc6-rs EXAMPLE=1 output
  --check                      re-derive the input lines from the artefact and check the examples artefact names them,
                               its md5s, and replay every example (stdlib only)

Targets per board, read from the artefact's exact attack histograms: mode = the most common best-PC attack (ties to the
lower), hi = the highest attack whose tail (that attack or more) is at least 5% of the PC deals, f1mode = the f1 mode on a
24-cell board where it differs from the f0 mode. The crate probes fixed deals for a plan of exactly that attack.
"""
import hashlib, importlib.util, json, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ART = os.path.join(REPO, 'analysis', 'pc6-openers.json')
OUT = os.path.join(REPO, 'analysis', 'pc6-openers-examples.json')
CRATE = os.path.join(REPO, 'pipeline', 'sim', 'pc6-rs')
SCHEMA = 'pc6-openers-examples/1'


def _em():
    spec = importlib.util.spec_from_file_location('emit_pc6', os.path.join(REPO, 'pipeline', 'sim', 'emit-pc6.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def crate_md5():
    h = hashlib.md5()
    # every source file of the crate (src/fastgen.rs since 2026-12-06), so an edit to any of them stales the artefacts
    rels = ['Cargo.toml', 'Cargo.lock'] + sorted('src/' + f for f in os.listdir(os.path.join(CRATE, 'src')) if f.endswith('.rs'))
    for rel in rels:
        p = os.path.join(CRATE, rel)
        if os.path.exists(p):
            h.update(rel.encode()); h.update(open(p, 'rb').read())
    return h.hexdigest()


def mode(h):
    return max(range(len(h)), key=lambda a: (h[a], -a)) if h and sum(h) else -1


def hi(h):
    n = sum(h)
    if not n:
        return -1
    tail = 0
    for a in range(len(h) - 1, -1, -1):
        tail += h[a]
        if tail * 20 >= n:
            return a
    return 0


def targets(b):
    f0 = (b['pc'].get('f0') or {}).get('hist') or []
    f1 = (b['pc'].get('f1') or {}).get('hist') or []
    m0, h0 = mode(f0), hi(f0)
    m1 = mode(f1) if b['cells'] == 24 else -1
    if m1 == m0:
        m1 = -1
    if h0 == m0:
        h0 = -1
    return m0, h0, m1


def lines(art, em):
    out = []
    for i, b in enumerate(art['boards']):
        t = targets(b)
        if t == (-1, -1, -1):
            continue
        cs, hold = b['key'].split('|')
        cells = [(int(c) % 10, int(c) // 10) for c in cs.split(',')]
        want = set('IJLOSZT') - ({hold} if hold != '.' else set())
        tl = sorted(t2 for t2 in em.tilings(cells) if {k for k, _ in t2} == want)
        assert tl, b['key']
        out.append(f"b{i}#{'|'.join(em.fmt(x) for x in tl)}\t{t[0]}\t{t[1]}\t{t[2]}")
    return out


def main(a):
    em = _em()
    art = json.load(open(ART))
    if a[0] == 'input':
        open(a[1], 'w').write('\n'.join(lines(art, em)) + '\n')
    elif a[0] == 'merge':
        recs = [json.loads(l) for l in open(a[1]) if l.strip()]
        names = [l.split('#')[0] for l in lines(art, em)]
        by = {r['name']: r for r in recs}
        assert len(by) == len(recs) and sorted(by) == sorted(names), 'one record per input line'
        recs = [by[n] for n in names]  # shards are round-robin, so restore the input order
        for r in recs:
            for e in r.get('ex', []):
                if not e.get('missed'):
                    replay(r, e)
        doc = {'schema': SCHEMA, 'constructed': True, 'report_eligible': False,
               'md5': {'pc6-openers.json': md5(ART), 'pc6-rs': crate_md5()},
               'rule': 'per board, deals k*131071 mod 211680 (k < 500) planned exactly; first plan with the target attack '
                       'and fewest hold/swap moves among the first 8 hits; a missed target is reported, never filled in',
               'boards': {r['name']: {k: v for k, v in r.items() if k != 'name'} for r in recs}}
        with open(a[2], 'w') as f:
            json.dump(doc, f, ensure_ascii=False, separators=(',', ':')); f.write('\n')
    elif a[0] == '--check':
        doc = json.load(open(OUT))
        assert doc['schema'] == SCHEMA and doc['report_eligible'] is False
        assert doc['md5']['pc6-openers.json'] == md5(ART), 'stale: pc6-openers.json moved'
        assert doc['md5']['pc6-rs'] == crate_md5(), 'stale: pc6-rs moved'
        want = lines(art, em)
        assert sorted(doc['boards']) == sorted(l.split('#')[0] for l in want)
        n = 0
        for l in want:
            name = l.split('#')[0]
            r = dict(doc['boards'][name], name=name)
            t = [int(x) for x in l.split('\t')[1:]]
            for e in r.get('ex', []):
                assert e['target'] == t[['mode', 'hi', 'f1mode'].index(e['pick'])]
                if not e.get('missed'):
                    replay(r, e); n += 1
        print(f'pc6 examples: {len(want)} boards, {n} examples replayed')
    else:
        sys.exit(__doc__)


# ───────── independent replay ─────────
SH = {'I': [(0, 0), (1, 0), (2, 0), (3, 0)], 'O': [(0, 0), (1, 0), (0, 1), (1, 1)], 'T': [(0, 0), (1, 0), (2, 0), (1, 1)],
      'S': [(0, 0), (1, 0), (1, 1), (2, 1)], 'Z': [(1, 0), (2, 0), (0, 1), (1, 1)], 'J': [(0, 0), (1, 0), (2, 0), (0, 1)],
      'L': [(0, 0), (1, 0), (2, 0), (2, 1)]}


def _norm(c):
    mx = min(x for x, _ in c); my = min(y for _, y in c)
    return tuple(sorted((x - mx, y - my) for x, y in c))


def _shapes(k):
    out, c = set(), SH[k]
    for _ in range(4):
        c = [(y, -x) for x, y in c]; out.add(_norm(c))
    return out


SHAPES = {k: _shapes(k) for k in SH}


def replay(r, e, mid=None):
    """Replay one example from scratch: bag-1 build, then every step of the plan in the frame of rows still to clear."""
    name = r['name']
    occ = set()
    for p in r['b1']:
        cs = [(c % 10, c // 10) for c in p['cells']]
        assert _norm(cs) in SHAPES[p['kind']], f'{name}: bag-1 {p["kind"]} shape'
        assert not occ & set(cs); occ |= set(cs)
    assert all(y < 6 for _x, y in occ)
    rows = [{x for x, y in occ if y == r0} for r0 in range(6)]   # rows still to clear, bottom first
    hold = r['hold']
    seq = e['seq']; steps = e['steps']
    assert len(seq) == 9 and sorted(seq[:7]) == sorted('IJLOSZT') and seq[7] != seq[8]
    held_once = e['f'] == 1
    assert len(steps) <= 9
    total = 0
    for d, s in enumerate(steps):
        assert s['deal'] == seq[d], f'{name}: step {d} deal'
        if s['act'] == 'h':
            assert hold is None and not held_once, f'{name}: hold with a full box'
            hold = s['deal']; held_once = True; assert s['kind'] is None
            if mid:
                mid(d, rows, hold)
            continue
        held_once = False
        if s['act'] == 's':
            assert hold is not None and s['kind'] == hold; hold = s['deal']
        else:
            assert s['act'] == 'p' and s['kind'] == s['deal']
        cs = [(c % 10, c // 10) for c in s['cells']]
        assert _norm(cs) in SHAPES[s['kind']], f'{name}: step {d} shape'
        for x, y in cs:
            assert y < len(rows) and x not in rows[y], f'{name}: step {d} overlaps'
        # supported: some cell rests on the floor or on a filled cell below it
        assert any(y == 0 or x in rows[y - 1] or (x, y - 1) in cs for x, y in cs), f'{name}: step {d} floats'
        for x, y in cs:
            rows[y] = rows[y] | {x}
        full = [i for i, rw in enumerate(rows) if len(rw) == 10]
        assert len(full) == s['lines'], f'{name}: step {d} lines'
        rows = [rw for rw in rows if len(rw) < 10]
        if not rows:
            assert d == len(steps) - 1, f'{name}: early PC'
        if s['spin']:
            assert s['kind'] == 'T' and s['lines'] > 0
        total += s['atk']
        if mid:
            mid(d, rows, hold)
    assert not rows, f'{name}: not a PC'
    assert total == e['atk'] == e['target'], f'{name}: attack {total} vs {e["atk"]}/{e["target"]}'


if __name__ == '__main__':
    main(sys.argv[1:])
