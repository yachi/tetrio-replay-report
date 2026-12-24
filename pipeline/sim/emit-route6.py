#!/usr/bin/env python3
"""Wrap one pipeline/sim/route-pc-rs `route6` run into analysis/stickspin-video-routes.json (CONSTRUCTED, quarantined).

usage: echo 911,911,515,2 | NO180=1 JOBS=4 pipeline/sim/route-pc-rs/target/release/route6 > /tmp/r6.json
       python3 pipeline/sim/emit-route6.py /tmp/r6.json --out analysis/stickspin-video-routes.json

The run is EXACT (every bag-2 order times bag 3's first two pieces, nothing sampled), so there is one run and no
shards. This checks the run is no-180 over all 211680 streams, replayed every worked plan (bad_plans 0), and that its
counts hold together (route <= tss <= pc <= streams, every group <= route, the TSS groups <= tss), then stores it with
the md5 of the code that computed it. The page (pipeline/route_video.py) refuses the artefact once that code changes,
and replays every worked plan again by its own rules.
"""
import argparse
import hashlib
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HASHED = ["pipeline/sim/route-pc-rs/src/bin/route6.rs", "pipeline/sim/route-pc-rs/Cargo.lock",
          "pipeline/sim/route-pc-rs/Cargo.toml"]
STREAMS = 5040 * 42


def md5(rel):
    with open(os.path.join(REPO, rel), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(a.run) as f:
        r = json.load(f)
    if r["no180"] is not True or r["streams"] != STREAMS:
        sys.exit(f"not a full no-180 run: no180 {r['no180']}, streams {r['streams']} (want {STREAMS})")
    if r["bad_plans"] != 0:
        sys.exit(f"{r['bad_plans']} worked plans failed their replay")
    if not r["route"] <= r["tss"] <= r["pc"] <= r["streams"]:
        sys.exit("counts do not hold together")
    if any(g["streams"] > r["route"] or not g["plan"] for g in r["groups"]) or any(g["streams"] > r["tss"] or not g["plan"] for g in r["tss_groups"]):
        sys.exit("a group count exceeds its category, or a group has no worked plan")
    art = {
        "schema": "route-video-exact/1",
        "constructed": True,
        "report_eligible": False,
        "about": "Board after the stick spin video's bag-1 TSS (pipeline/openers/stickspin-video.json, bag1.pc.after), "
                 "no 180, hold empty at the start of bag 2. Every stream (bag-2 order x bag 3's first two pieces) "
                 "decided exactly by pipeline/sim/route-pc-rs route6 in a 5-row frame: pc a Perfect Clear, tss one "
                 "whose play holds a full T-spin Single, route one holding a full TSS and a Tetris. A group is (the "
                 "first full TSS's T cells in the frame it was placed in, rows cleared before it, the first Tetris's "
                 "column); its worked plan comes from the first stream (perms order) that reaches it, replayed.",
        **{k: r[k] for k in ("rows", "h", "no180", "streams", "pc", "tss", "route")},
        "md5": {rel: md5(rel) for rel in HASHED},
        "groups": r["groups"],
        "tss_groups": r["tss_groups"],
    }
    with open(a.out, "w") as f:
        f.write(json.dumps(art, ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {a.out}: pc {r['pc']} tss {r['tss']} route {r['route']} of {r['streams']}, {len(r['groups'])} groups")


if __name__ == "__main__":
    main()
