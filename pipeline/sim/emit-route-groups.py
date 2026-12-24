#!/usr/bin/env python3
"""analysis/nessie-route-groups.json: ネッシー砲's Tetris-PC route split by WHERE the TSD and the Tetris go (sampled).

Inputs per ending: the shard directory of route-pc.yml run with mode=gsample (every group each sampled stream reaches)
and the route-exact.yml shard directory of that ending (every stream's exact route7 answer, read with
emit-route-exact.py's own loader). A group is (the T's
cells of the first full TSD, in the frame it was placed in; the rows cleared before it; the column of the first
Tetris). Refuses unless a sampled stream has some group exactly when its exact route7 answer is 1.
One worked play per group, from route-pc MODE=gplan on the first sampled stream holding it.

    emit-route-groups.py --ending 2=<gsample dir>:<route-exact dir> ... --bin <route-pc> [--out <json>]
"""
import argparse, glob, hashlib, importlib.util, json, math, os, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HASHED = ("pipeline/sim/route-pc-rs/src/groups.rs", "pipeline/sim/route-pc-rs/src/main.rs",
          "pipeline/sim/route-pc-rs/Cargo.lock", ".github/workflows/route-pc.yml")


def md5(rel):
    """As the page checks it: a workflow file without check_runner_share's scheduling lines."""
    sys.path.insert(0, REPO)
    from pipeline.check_runner_share import schedule_free
    with open(os.path.join(REPO, rel), "rb") as f:
        b = f.read()
    return hashlib.md5(schedule_free(b) if rel.startswith(".github/workflows/") else b).hexdigest()


def exact_module():
    spec = importlib.util.spec_from_file_location("emit_route_exact", os.path.join(REPO, "pipeline", "sim", "emit-route-exact.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def shards(d):
    out = {}
    for f in glob.glob(os.path.join(d, "**", "s*.json"), recursive=True):
        x = json.load(open(f))
        out[x["seed"]] = x
    return out


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ending", action="append", required=True)
    ap.add_argument("--bin", required=True)
    ap.add_argument("--out", default=os.path.join(REPO, "analysis", "nessie-route-groups.json"))
    ap.add_argument("--plan-cache", help="JSON-lines file of route-pc MODE=gplan answers to reuse and extend")
    a = ap.parse_args()
    cache = {}
    if a.plan_cache and os.path.exists(a.plan_cache):
        for line in open(a.plan_cache):
            k, v = json.loads(line)
            cache[k] = v
    ends = []
    for spec in a.ending:
        i, dirs = spec.split("=", 1)
        gd, dd = dirs.split(":")
        X = exact_module()
        G = shards(gd)
        erows, _sh, orders, dead = X.load(dd)
        rows = {x["rows"] for x in G.values()} | {erows}
        if len(rows) != 1 or not G:
            sys.exit(f"ending {i}: rows differ {rows}, or no shards")
        rows = rows.pop()
        streams, counts, first = [], {}, {}
        for seed in sorted(G):
            for b3, b4, gs in G[seed]["streams"]:
                r7 = X.stream(orders, dead, b3, b4) & X.ROUTE7
                if bool(gs) != bool(r7):
                    sys.exit(f"ending {i}: stream {b3} {b4} has groups {gs} but route7 {r7}")
                streams.append([b3, b4, [[c, cl, q] for c, cl, q in gs]])
                for c, cl, q in gs:
                    k = (tuple(c), cl, q)
                    counts[k] = counts.get(k, 0) + 1
                    first.setdefault(k, (b3, b4))
        n = len(streams)
        groups = []
        for k, cnt in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            (c, cl, q), (b3, b4) = k, first[k]
            line = f"{rows}\n{b3} {b4} {','.join(map(str, c))} {cl} {q}\n"
            if line in cache:
                ex = cache[line]
            else:
                r = subprocess.run([a.bin], input=line, capture_output=True, text=True,
                                   env={**os.environ, "MODE": "gplan", "NO180": "1"}, check=True)
                ex = json.loads(r.stdout.strip())
                if a.plan_cache:
                    with open(a.plan_cache, "a") as f:
                        f.write(json.dumps([line, ex]) + "\n")
            if not ex["plan"]:
                sys.exit(f"ending {i}: no play for group {k} on {b3} {b4}")
            lo, hi = wilson(cnt, n)
            groups.append({"tsd": list(c), "cleared_before": cl, "tetris_col": q, "streams": cnt,
                           "lo_pm": math.floor(lo * 1000), "hi_pm": math.ceil(hi * 1000), "example": ex})
        ends.append({"class": int(i), "rows": rows, "sample": n, "route7": sum(1 for s in streams if s[2]),
                     "seeds": sorted(G), "groups": groups, "streams": streams})
    out = {"schema": "nessie-route-groups/1", "constructed": True, "report_eligible": False, "no180": True,
           "about": ("ネッシー砲's picked endings: the Tetris-PC route (7-row PC holding a full TSD and a Tetris) split by "
                     "group = (T cells of the first full TSD in the frame it was placed in, rows cleared before it, column "
                     "of the first Tetris). Each stream is a bag-3 order + bag-4 five-piece prefix drawn by route-pc's "
                     "splitmix64 from each seed, all twelve pieces known, empty hold at bag-3 start, no 180; every group a "
                     "stream reaches is listed, so groups overlap. A stream has a group exactly when the default mode's "
                     "route7 answer on the same stream is 1 (checked). lo/hi: Wilson 95% interval, per mille."),
           "md5": {p: md5(p) for p in HASHED}, "ends": sorted(ends, key=lambda e: e["class"])}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
