#!/usr/bin/env python3
"""Merge route-pc.yml's shards into analysis/mountainous2-video-pc.json (CONSTRUCTED, quarantined).

usage: emit-route-pc.py <dir of s<seed>.json> --run-id <id> --out analysis/mountainous2-video-pc.json

Each shard is one pipeline/sim/route-pc-rs run: SAMPLE streams drawn from its SEED, each decided exactly. This
checks every shard ran on the same board with no 180 and replayed every plan (bad_plans 0), recounts each count
from the shard's own stream list, and writes the sums with the per-stream answers. No interval is stored: the page
computes it from the counts.
"""
import argparse
import glob
import hashlib
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from pipeline.check_runner_share import schedule_free  # noqa: E402
HASHED = ["pipeline/sim/route-pc-rs/src/main.rs", "pipeline/sim/route-pc-rs/Cargo.lock",
          "pipeline/sim/route-pc-rs/Cargo.toml", ".github/workflows/route-pc.yml"]
KEYS = ["pc5", "pc7", "tsd7", "route7"]


def md5(rel):
    with open(os.path.join(REPO, rel), "rb") as f:
        data = f.read()
    if rel.startswith(".github/workflows/"):  # without the runner-share lines (pipeline/check_runner_share.py)
        data = schedule_free(data)
    return hashlib.md5(data).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    shards = []
    for p in sorted(glob.glob(os.path.join(a.dir, "s*.json"))):
        with open(p) as f:
            shards.append(json.loads(f.read()))
    if not shards:
        sys.exit("no shards")
    rows = {s["rows"] for s in shards}
    if len(rows) != 1:
        sys.exit(f"shards disagree on the board: {rows}")
    if not all(s["no180"] for s in shards):
        sys.exit("a shard ran with 180")
    seeds = sorted(s["seed"] for s in shards)
    if len(set(seeds)) != len(seeds):
        sys.exit("duplicate seed")
    tot = {k: 0 for k in KEYS}
    streams = []
    for s in sorted(shards, key=lambda s: s["seed"]):
        if s["bad_plans"] != 0:
            sys.exit(f"seed {s['seed']}: {s['bad_plans']} plans failed their replay")
        if len(s["streams"]) != s["sample"]:
            sys.exit(f"seed {s['seed']}: {len(s['streams'])} streams, sample {s['sample']}")
        for j, k in enumerate(KEYS):
            n = sum(st[2 + j] for st in s["streams"])
            if n != s[k]:
                sys.exit(f"seed {s['seed']}: {k} {s[k]} but its streams give {n}")
            tot[k] += n
        for st in s["streams"]:
            pc5, pc7, tsd7, route7 = st[2:]
            if (route7 and not tsd7) or (tsd7 and not pc7):
                sys.exit(f"seed {s['seed']}: stream {st} breaks route7 => tsd7 => pc7")
            streams.append([s["seed"]] + st)
    art = {
        "schema": "route-video-pc/1",
        "constructed": True,
        "report_eligible": False,
        "about": "Board after the 山岳積み2号 video's TST (pipeline/openers/mountainous2-video.json), no 180. Each "
                 "stream is a bag-3 order plus bag 4's first five pieces (each prefix stands for two whole bag-4 "
                 "orders), drawn uniformly with replacement from splitmix64(seed), and decided exactly by "
                 "pipeline/sim/route-pc-rs: pc5 a 5-row PC, pc7 a 7-row PC, tsd7 one whose plan holds a full TSD, "
                 "route7 one holding a full TSD and a Tetris. Every plan found was replayed.",
        "rows": rows.pop(),
        "no180": True,
        "space": 5040 * 2520,
        "run_id": a.run_id,
        "seeds": seeds,
        "sample": len(streams),
        "counts": tot,
        "md5": {rel: md5(rel) for rel in HASHED},
        "streams_columns": ["seed", "bag3", "bag4_first5"] + KEYS,
        "streams": streams,
    }
    with open(a.out, "w") as f:
        f.write(json.dumps(art, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({k: art[k] for k in ("sample", "counts")}))


if __name__ == "__main__":
    main()
