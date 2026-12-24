#!/usr/bin/env python3
"""Merge the shards of route-exact.yml and cross-check them against the sampled DFS.

Each shard leaves two files: `sN.json` (route-pc MODE=exact stdout: the counts per 3-piece
bag-3 prefix) and `sN.orders` (its stderr with ORDERS=1: one `O <bag-3 order> <acc> <hex>`
line per bag-3 order that reaches bag 4, one `E <bag-3 prefix> <acc>` line per prefix whose
state set died before the bag ended). The hex is the three bag-4 bitsets (pc7, tsd7, route7),
64-bit words in `exact::ord_index` order.

    emit-route-exact.py --dir <artifacts> [--check <chk.txt> ...] [--out <json>]

Refuses to write unless: every one of the 210 prefixes is covered exactly once; the per-order
lines re-sum to each shard's counts; and every sampled stream in each --check file (lines
`B3 B4P pc5 pc7 tsd7 route7`, the DFS's answers) agrees with the exact bits.
"""
import argparse, glob, itertools, json, os, sys

PIECES = "IJLOSTZ"
# exact::ord_index ranks bag-4 pieces in pc_solver_rs::srs::PIECES order, not alphabetical.
ORD_PIECES = "ITOSZLJ"
PC5, PC7, TSD7, ROUTE7, EITHER = 1, 2, 4, 8, 16


def nord(k):
    a, r, out = 7 - k, 5 - k, 1
    for x in range(a - r + 1, a + 1):
        out *= x
    return out


def ord_index(pre):
    used, idx = 0, 0
    for k, p in enumerate(pre):
        pi = ORD_PIECES.index(p)
        j = sum(1 for q in range(pi) if not used >> q & 1)
        idx += j * nord(k + 1)
        used |= 1 << pi
    return idx


N4 = nord(0)  # 2520 bag-4 prefixes
WORDS = (N4 + 63) // 64


def load(d):
    rows, shards, orders, dead = None, [], {}, {}
    for js in sorted(glob.glob(os.path.join(d, "**", "s*.json"), recursive=True)):
        s = json.load(open(js))
        if rows is None:
            rows = s["rows"]
        if s["rows"] != rows:
            sys.exit(f"{js}: rows {s['rows']} != {rows}")
        shards.append(s)
        for line in open(js[:-5] + ".orders"):
            f = line.split()
            if not f:
                continue
            if f[0] == "O":
                seq, acc, hx = f[1], int(f[2]), f[3]
                if len(hx) != 3 * WORDS * 16:
                    sys.exit(f"{js}: bad hex length for {seq}")
                ws = [int(hx[i * 16:(i + 1) * 16], 16) for i in range(3 * WORDS)]
                bits = [sum(w << (64 * i) for i, w in enumerate(ws[c * WORDS:(c + 1) * WORDS])) for c in range(3)]
                if seq in orders:
                    sys.exit(f"duplicate order {seq}")
                orders[seq] = (acc, bits)
            elif f[0] == "E":
                if f[1] in dead:
                    sys.exit(f"duplicate dead prefix {f[1]}")
                dead[f[1]] = int(f[2])
    return rows, shards, orders, dead


def stream(orders, dead, b3, b4):
    """The flags of one stream (bag-3 order b3, bag-4 prefix b4)."""
    if b3 in orders:
        acc, bits = orders[b3]
        i = ord_index(b4)
        for c, flag in enumerate((PC7, TSD7, ROUTE7)):
            if bits[c] >> i & 1:
                acc |= flag | (EITHER if flag == PC7 else 0)
        return acc
    for k in range(len(b3), 0, -1):
        if b3[:k] in dead:
            return dead[b3[:k]]
    raise KeyError(b3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--check", nargs="*", default=[])
    ap.add_argument("--out")
    a = ap.parse_args()
    rows, shards, orders, dead = load(a.dir)
    if not shards:
        sys.exit("no shards")
    prefixes = {}
    for s in shards:
        for p in s["prefixes"]:
            if p[0] in prefixes:
                sys.exit(f"prefix {p[0]} twice")
            prefixes[p[0]] = p
    allp = ["".join(t) for t in itertools.permutations(PIECES, 3)]
    missing = [p for p in allp if p not in prefixes]
    # Re-sum the per-order lines to each prefix's counts.
    names = ["pc5", "pc7", "tsd7", "route7", "either"]
    flags = [PC5, PC7, TSD7, ROUTE7, EITHER]
    for pre in prefixes:
        tot = [0] * 5
        for b3 in ("".join(pre + "".join(r)) for r in itertools.permutations([p for p in PIECES if p not in pre])):
            if b3 in orders:
                acc, bits = orders[b3]
                cnt = [bin(b).count("1") for b in bits]
                for c, fl in enumerate(flags):
                    if acc & fl:
                        tot[c] += N4
                    elif fl == PC7:
                        tot[c] += cnt[0]
                    elif fl == TSD7:
                        tot[c] += cnt[1]
                    elif fl == ROUTE7:
                        tot[c] += cnt[2]
                    elif fl == EITHER:
                        tot[c] += cnt[0]
            else:
                acc = stream(orders, dead, b3, "")
                for c, fl in enumerate(flags):
                    if acc & fl:
                        tot[c] += N4
        if tot != prefixes[pre][1:6]:
            sys.exit(f"prefix {pre}: orders sum {tot} != shard counts {prefixes[pre][1:6]}")
    # Cross-check the sampled DFS streams.
    checked = disagree = 0
    for chk in a.check:
        lines = open(chk).read().split("\n")
        if lines[0].strip() != rows:
            sys.exit(f"{chk}: rows {lines[0]} != {rows}")
        for line in lines[1:]:
            f = line.split()
            if not f:
                continue
            b3, b4, want = f[0], f[1], [x == "1" for x in f[2:6]]
            if b3[:3] not in prefixes:
                continue
            acc = stream(orders, dead, b3, b4)
            got = [bool(acc & PC5), bool(acc & PC7), bool(acc & TSD7), bool(acc & ROUTE7)]
            checked += 1
            if got != want:
                disagree += 1
                print(f"DISAGREE {b3} {b4} exact {got} dfs {want}", file=sys.stderr)
    streams = sum(1 for _ in prefixes) * 24 * N4
    tot = {n: sum(prefixes[p][1 + i] for p in prefixes) for i, n in enumerate(names)}
    out = {"schema": "route-exact/1", "rows": rows, "no180": shards[0]["no180"], "prefixes": len(prefixes),
           "missing": len(missing), "streams": streams, **tot,
           "rates": {n: tot[n] / streams for n in names}, "checked": checked, "disagree": disagree}
    print(json.dumps(out))
    if disagree:
        sys.exit("sampled streams disagree")
    if a.out:
        if missing:
            sys.exit(f"{len(missing)} prefixes missing; not writing")
        json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
