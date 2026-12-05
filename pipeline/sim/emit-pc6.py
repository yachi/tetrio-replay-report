#!/usr/bin/env python3
"""Six-line Perfect Clear openers (yachi, 2026-12-05: 「做埋6行PC opening? 計埋expected attack」).

CONSTRUCTED and quarantined like the TST-opener counts: nobody played these boards, no claim id, in no count.

  cands  <opener-fields.json> <out.tsv>   every exact tiling, by distinct piece kinds, of every catalogue bag-1 board that is
                                          at most 6 rows, 24 or 28 cells and holds no full row, plus its mirror (x -> 9 - x,
                                          J<->L, S<->Z); one line `t<i>#K:cells/...<TAB>names`, cell = y*10 + x, y up.
  boards <cands.tsv> <b1.jsonl> <out.tsv> the distinct (occupancy, hold) boards with the f values some tiling of them needs
                                          (the PC solve depends on occupancy and hold alone); one line `k<i>#pieces<TAB>fs`.
  merge  <cands.tsv> <b1.jsonl> <boards.tsv> <pc.jsonl> <out.json>
                                          per board pair (board + mirror): per bag-1 order the better tiling, f and hand,
                                          P(PC) and E[attack] = P(PC) * E[attack | PC].

pc6-rs (pipeline/sim/pc6-rs) does the counting: B1ONLY=1 for the bag-1 vectors, PCONLY=1 for the PC solve.
"""
import json, sys

SUFFIXES = 5040 * 42
BAG = 5040
MIR = {'J': 'L', 'L': 'J', 'S': 'Z', 'Z': 'S'}
SH = {'I': [(0, 0), (1, 0), (2, 0), (3, 0)], 'O': [(0, 0), (1, 0), (0, 1), (1, 1)], 'T': [(0, 0), (1, 0), (2, 0), (1, 1)],
      'S': [(0, 0), (1, 0), (1, 1), (2, 1)], 'Z': [(1, 0), (2, 0), (0, 1), (1, 1)], 'J': [(0, 0), (1, 0), (2, 0), (0, 1)],
      'L': [(0, 0), (1, 0), (2, 0), (2, 1)]}


def rots(c):
    out = set()
    for _ in range(4):
        c = [(y, -x) for x, y in c]
        mx = min(x for x, _ in c); my = min(y for _, y in c)
        out.add(tuple(sorted((x - mx, y - my) for x, y in c)))
    return out


ORI = {k: rots(v) for k, v in SH.items()}


def tilings(cells):
    cells = set(cells); res = []

    def rec(rem, used, acc):
        if not rem:
            res.append(tuple(sorted(acc))); return
        tx, ty = min(rem, key=lambda c: (c[1], c[0]))
        for k in 'IJLOSZT':
            if k in used: continue
            for o in ORI[k]:
                for ax, ay in o:
                    pc = [(tx - ax + x, ty - ay + y) for x, y in o]
                    if all(p in rem for p in pc):
                        # a piece's cells must also be one of its own shapes: ORI holds them, so they are
                        rec(rem - set(pc), used | {k}, acc + [(k, tuple(sorted(p[1] * 10 + p[0] for p in pc)))])
    rec(cells, frozenset(), [])
    return res


def mirror(t):
    return tuple(sorted((MIR.get(k, k), tuple(sorted((c // 10) * 10 + 9 - c % 10 for c in cs))) for k, cs in t))


def fmt(t):
    return "/".join(f"{k}:{','.join(map(str, c))}" for k, c in t)


def parse(s):
    out = []
    for p in s.split('/'):
        k, cs = p.split(':')
        out.append((k, tuple(sorted(int(c) for c in cs.split(',')))))
    return tuple(sorted(out))


def key_of(t):
    occ = sorted(c for _, cs in t for c in cs)
    kinds = {k for k, _ in t}
    hold = next((k for k in 'IOTSZJL' if k not in kinds), '.') if len(t) == 6 else '.'
    return (tuple(occ), hold)


def cmd_cands(src, out):
    d = json.load(open(src)); seen = {}
    for pg in d['pages']:
        rows = pg['rows'][::-1]
        while rows and set(rows[-1]) == {'.'}: rows = rows[:-1]
        if not rows or len(rows) > 6: continue
        if any(r == 'X' * 10 for r in rows): continue
        cells = [(x, y) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch == 'X']
        if len(cells) not in (24, 28): continue
        for t in tilings(cells):
            seen.setdefault(t, []).append(f"{pg['name']}|{pg.get('page')}")
    for t in list(seen):
        m = mirror(t)
        if m not in seen: seen[m] = []
    with open(out, 'w') as f:
        for i, t in enumerate(sorted(seen, key=lambda t: (seen[t][0] if seen[t] else '~', fmt(t)))):
            f.write(f"t{i}#{fmt(t)}\t{';'.join(seen[t])}\n")


def read_cands(p):
    out = []
    for l in open(p):
        head, names = l.rstrip('\n').split('\t')
        name, ps = head.split('#')
        out.append((name, parse(ps), [n for n in names.split(';') if n]))
    return out


def read_jsonl(p):
    return {o['name']: o for o in map(json.loads, open(p))}


def cmd_boards(cands, b1, out):
    cs = read_cands(cands); b = read_jsonl(b1); need = {}
    for name, t, _ in cs:
        k = key_of(t); fs = need.setdefault(k, [t, set()])[1]
        if any(ch != '.' for ch in b[name]['b1']): fs.add('0')
        if any(ch != '.' for ch in b[name]['b1f']): fs.add('1')
    with open(out, 'w') as f:
        for i, (k, (t, fs)) in enumerate(sorted(need.items())):
            if fs: f.write(f"k{i}#{fmt(t)}\t{''.join(sorted(fs))}\n")


def keystr(k):
    return ','.join(map(str, k[0])) + '|' + k[1]


def cmd_merge(cands, b1, boards_tsv, pc, out):
    cs = read_cands(cands); b = read_jsonl(b1)
    bname = {}
    for l in open(boards_tsv):
        head = l.split('\t')[0]; n, ps = head.split('#'); bname[n] = keystr(key_of(parse(ps)))
    pcs = {bname[o['name']]: o for o in map(json.loads, open(pc))}
    assert len(pcs) == len(bname), f"{len(pcs)} PC results for {len(bname)} boards"
    boards = {}
    for name, t, names in cs:
        k = key_of(t)
        bd = boards.setdefault(k, {'tilings': [], 'names': set()})
        bd['tilings'].append(name); bd['names'].update(names)
    res = []
    def per_order(k):
        """per bag-1 order (budget None = any soft drops, 0 = none): (P numerator, attack sum) of the best tiling and f."""
        o = pcs.get(keystr(k)); bd = boards[k]; best = {None: [(0, 0)] * BAG, 0: [(0, 0)] * BAG}
        built = {None: [False] * BAG, 0: [False] * BAG}
        if o is None: return best, built
        # a tiling's bag-1 vector names the f it can end in; every f some tiling needs was solved (cmd_boards)
        tab = {f: (o[f'f{f}']['n'], o[f'f{f}']['sum']) if o.get(f'f{f}') else None for f in (0, 1)}
        for tn in bd['tilings']:
            v = (b[tn]['b1'], b[tn]['b1f'])
            for f in (0, 1):
                if tab[f] is None: continue
                for i in range(BAG):
                    ch = v[f][i]
                    if ch == '.': continue
                    for bud in (None, 0):
                        if bud == 0 and ch != '0': continue
                        built[bud][i] = True
                        if tab[f] > best[bud][i]: best[bud][i] = tab[f]
        return best, built
    cache = {k: per_order(k) for k in boards}
    for k in sorted(boards):
        occ, hold = k
        mk = (tuple(sorted((c // 10) * 10 + 9 - c % 10 for c in occ)), MIR.get(hold, hold))
        o = pcs.get(keystr(k)); bd = boards[k]
        row = {'key': keystr(k), 'mirror': keystr(mk), 'cells': len(occ), 'hold': hold,
               'tilings': bd['tilings'], 'names': sorted(bd['names']), 'pc': o}
        for bud in (None, 0):
            tag = 'inf' if bud is None else '0'
            me, mb = cache[k][0][bud], cache[k][1][bud]
            mm, mmb = (cache[mk][0][bud], cache[mk][1][bud]) if mk in cache else ([(0, 0)] * BAG, [False] * BAG)
            row[f'built_{tag}'] = sum(mb)
            row[f'pair_built_{tag}'] = sum(a or c for a, c in zip(mb, mmb))
            row[f'single_{tag}'] = [sum(x[0] for x in me), sum(x[1] for x in me)]
            row[f'pair_{tag}'] = [sum(max(x, y)[0] for x, y in zip(me, mm)), sum(max(x, y)[1] for x, y in zip(me, mm))]
        res.append(row)
    json.dump({'schema': 'pc6-openers/1', 'constructed': True, 'report_eligible': False,
               'denominator': {'bag1_orders': BAG, 'suffixes': SUFFIXES,
                               'note': 'joint = numerator / (5040 * 211680); E[attack] = attack sum / (5040 * 211680)'},
               'boards': res}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    c = sys.argv[1]
    {'cands': cmd_cands, 'boards': cmd_boards, 'merge': cmd_merge}[c](*sys.argv[2:])
