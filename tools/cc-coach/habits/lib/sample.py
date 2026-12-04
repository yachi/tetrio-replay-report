#!/usr/bin/env python3
# The habits page's grading inputs, from the per-night position files extract-positions.ts writes.
# Deterministic: the same night files give the same bytes (no clock, no random draw).
#
#   python3 sample.py mid <night.jsonl> <mid-out> <sub-out>
#       mid = every recorded decision inside the verified prefix, past the opener (lock >= 21), every
#             third lock (lock % 3 == 0), in file order. sub = the mid rows whose
#             sha256(id) % SUB_MOD == 0: the slice graded a second time with COACH_SEED=1 (the
#             cc-vs-cc noise rule). It keeps the old name sub4000.jsonl, which the detectors read; it
#             is no longer 4000 rows.
#   python3 sample.py ccpick <sub.jsonl> <grade.jsonl> <out>
#       each sub position with `played` replaced by Cold Clear's seed-0 pick from grade.jsonl, so a
#       seed-1 grade of it compares Cold Clear with itself (grade-s1-ccpick.jsonl). A position whose
#       seed-0 grade has no pick is left out.
import hashlib, json, sys

OPENER = 21     # the opener window (0-based locks 0-21 elsewhere in the repo); mid-game starts after it
STRIDE = 3
SUB_MOD = 12


def mid(night, out_mid, out_sub):
    n = m = s = 0
    with open(night) as f, open(out_mid, 'w') as fm, open(out_sub, 'w') as fs:
        for line in f:
            n += 1
            p = json.loads(line)
            if not p['verified'] or p['lock'] < OPENER or p['lock'] % STRIDE: continue
            m += 1; fm.write(line)
            if int(hashlib.sha256(p['id'].encode()).hexdigest(), 16) % SUB_MOD == 0:
                s += 1; fs.write(line)
    print(f'{night}: {n} positions, {m} mid, {s} sub', file=sys.stderr)


def ccpick(sub, grade, out):
    picks = {}
    for line in open(grade):
        g = json.loads(line)
        if g.get('pick'): picks[g['id']] = g['pick']
    n = k = 0
    with open(out, 'w') as fo:
        for line in open(sub):
            p = json.loads(line); n += 1
            pk = picks.get(p['id'])
            if not pk: continue
            p['played'] = dict(p['played'], piece=pk['piece'], cells=pk['cells'])
            k += 1; fo.write(json.dumps(p, separators=(',', ':')) + '\n')
    print(f'ccpick: {k} of {n} sub positions have a seed-0 pick', file=sys.stderr)


if __name__ == '__main__':
    cmd, *a = sys.argv[1:]
    {'mid': mid, 'ccpick': ccpick}[cmd](*a)
