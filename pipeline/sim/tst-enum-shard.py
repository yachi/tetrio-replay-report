#!/usr/bin/env python3
"""One shard of the one-off exhaustive TST finish enumeration (tst-enum.yml, workflow_dispatch only).

Every kept board of analysis/tst-openers-tp.json and every candidate board of analysis/tst-openers-tp-x.json is
a SEED: six pieces placed, one kind held. For each seed, pipeline/sim/tst-enum-rs enumerates every 52-cell
two-bag finish holding the seed's pieces as placed (survey_ok, a stood T clearing three rows) and says per finish
whether it is buildable from the seed, with the bag-3 Perfect Clear count (PC=1; no leftover held).

  --list                 print every seed as `name held seed`, in artefact order, and exit
  --shard I --of N       run seeds I, I+N, I+2N, ... and write <out>/<name>.jsonl.gz plus <out>/times.txt

Seeds are dealt round-robin so the slow boards (the held ones come last in the kept list) spread over shards.
Constructed and quarantined like the other tst-openers artefacts: nobody played these boards.
"""
import argparse, ast, gzip, json, os, subprocess, sys, time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BIN = os.path.join(REPO, "pipeline/sim/tst-enum-rs/target/release/tst-enum")


def _lit(v):
    return ast.literal_eval(v) if isinstance(v, str) else v


def seeds():
    out = []
    for path in ("analysis/tst-openers-tp.json", "analysis/tst-openers-tp-x.json"):
        with open(os.path.join(REPO, path)) as f:
            d = json.load(f)
        for b in d["boards"]:
            pieces = sorted(_lit(b["pieces"]))
            seed = "/".join(f"{k}:{','.join(str(c) for c in cs)}" for k, cs in pieces)
            out.append((b["name"], b["held"], seed))
    names = [n for n, _, _ in out]
    assert len(names) == len(set(names)), "duplicate board name across the two artefacts"
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--shard", type=int)
    ap.add_argument("--of", type=int)
    ap.add_argument("--out", default="tst-enum-out")
    a = ap.parse_args()
    s = seeds()
    if a.list:
        for row in s:
            print(*row)
        return
    if a.shard is None or not a.of or not 0 <= a.shard < a.of:
        sys.exit("need --shard I --of N with 0 <= I < N")
    os.makedirs(a.out, exist_ok=True)
    env = dict(os.environ, PC="1", JOBS=str(os.cpu_count() or 4))
    with open(os.path.join(a.out, "times.txt"), "w") as times:
        for name, held, seed in s[a.shard::a.of]:
            t0 = time.time()
            r = subprocess.run([BIN, seed], env=env, capture_output=True)
            if r.returncode != 0:
                sys.stderr.write(r.stderr.decode(errors="replace"))
                sys.exit(f"{name}: tst-enum exited {r.returncode}")
            with gzip.open(os.path.join(a.out, f"{name}.jsonl.gz"), "wb") as g:
                g.write(r.stdout)
            stat = r.stderr.decode().strip().splitlines()
            times.write(f"{name} {held} {time.time() - t0:.1f} {stat[-1] if stat else ''}\n")
            times.flush()
            print(name, f"{time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
