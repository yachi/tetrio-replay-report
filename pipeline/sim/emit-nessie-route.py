#!/usr/bin/env python3
"""analysis/nessie-route-exact.json: the ネッシー砲 endings' exact Tetris-PC route counts, plus one worked route each.

Inputs: the merged route-exact/1 JSON of each ending (`emit-route-exact.py --out`, from route-exact.yml: every bag-3
order x every bag-4 five-piece prefix, no 180, cross-checked against the sampled DFS) and the route-pc binary, run
with MODE=plan on one dealt stream per ending for a worked example (the counts never come from that run).

    emit-nessie-route.py --ending 2=<e2.json> --ending 5=<e5.json> --ending 8=<e8.json> --bin <route-pc> [--out <json>]

Refuses unless each input covers all 210 bag-3 prefixes with no disagreement, its rows are that ending's residue in
analysis/tst-openers-tp-*-no180 (read through pipeline.tst_nessie_page), and every example is a replayed route.
"""
import argparse, hashlib, json, os, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from pipeline import tst_nessie_page as N  # noqa: E402

EXAMPLE = ("IJLOSTZ", "IJLOS")  # one fixed stream, the same for every ending
HASHED = ("pipeline/sim/route-pc-rs/src/exact.rs", "pipeline/sim/route-pc-rs/src/main.rs",
          "pipeline/sim/route-pc-rs/Cargo.lock", "pipeline/sim/emit-route-exact.py", ".github/workflows/route-exact.yml")


def md5(rel):
    """As the page checks it: a workflow file without check_runner_share's scheduling lines."""
    sys.path.insert(0, REPO)
    from pipeline.check_runner_share import schedule_free
    with open(os.path.join(REPO, rel), "rb") as f:
        b = f.read()
    return hashlib.md5(schedule_free(b) if rel.startswith(".github/workflows/") else b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ending", action="append", required=True)
    ap.add_argument("--bin", required=True)
    ap.add_argument("--out", default=os.path.join(REPO, "analysis", "nessie-route-exact.json"))
    a = ap.parse_args()
    d = N.build_data(*N.load_inputs())
    rows = {e["i"]: ",".join(map(str, e["rows"])) for e in d["ends"]}
    ends = []
    for spec in a.ending:
        i, path = spec.split("=", 1)
        i = int(i)
        with open(path, encoding="utf-8") as f:
            x = json.load(f)
        if x.get("schema") != "route-exact/1" or x.get("prefixes") != 210 or x.get("missing") or x.get("disagree") \
                or x.get("no180") is not True or x["streams"] != 5040 * 2520:
            sys.exit(f"{path}: not a complete, checked, no-180 route-exact/1 merge")
        if x["rows"] != rows.get(i):
            sys.exit(f"{path}: rows {x['rows']} are not ending {i}'s residue {rows.get(i)}")
        r = subprocess.run([a.bin], input=f"{x['rows']}\n{' '.join(EXAMPLE)}\n", capture_output=True, text=True,
                           env={**os.environ, "MODE": "plan", "NO180": "1"}, check=True)
        ex = json.loads(r.stdout.strip())
        if not ex["plan"]:
            sys.exit(f"ending {i}: no route for the example stream {EXAMPLE}")
        ends.append({"class": i, "rows": x["rows"], "streams": x["streams"],
                     **{k: x[k] for k in ("pc5", "pc7", "tsd7", "route7")}, "checked": x["checked"],
                     "disagree": x["disagree"], "example": ex})
    out = {"schema": "nessie-route/1", "constructed": True, "report_eligible": False, "no180": True,
           "about": ("ネッシー砲's three picked endings (t556, no 180): every bag-3 order x every bag-4 five-piece prefix "
                     "(5040 x 2520 streams, each standing for two whole bag-4 orders), decided exactly by route-pc-rs "
                     "MODE=exact from an empty hold with all twelve pieces known. route7 = a 7-row Perfect Clear whose "
                     "plan holds a full T-spin Double and a Tetris; pc7 any 7-row PC; tsd7 one holding a full TSD; pc5 a "
                     "5-row PC. `checked` sampled streams were decided again by the DFS, `disagree` of them differently. "
                     "Each example is the first route the DFS finds on one fixed stream, replayed."),
           "md5": {p: md5(p) for p in HASHED}, "ends": sorted(ends, key=lambda e: e["class"])}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
