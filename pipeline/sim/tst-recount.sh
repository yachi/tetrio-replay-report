#!/usr/bin/env bash
# The full recount of analysis/tst-openers-tp.json and its sibling artefacts, split into stages so each stage's counter runs can
# be sharded over parallel CI jobs (.github/workflows/tst-recount.yml) or run on one machine (`all`). The steps are the
# emitter's docstring recipe (O1-O5, H1-H5, X1-X5, B1-B2, T1, S1) with two changes that leave every output byte the same:
# stage C's four soft-drop budgets come from one ALLSDB run, and X1's two FIXED_BOARDS runs are not run (their board lists
# are the LASTONLY runs' of O3 and H2, see stage B). Every merge reader keys a
# counter line by its `name` (or `line`), never by position, so a stage's shards are cut by input line (`NR % n == k`) and
# their outputs concatenated.
#
#   tst-recount.sh build                 build the five counter crates
#   tst-recount.sh prep                  write stage A's inputs into $W
#   tst-recount.sh shard <S> <k> <n>     run stage S's counter runs over input lines with (line number % n) == k
#   tst-recount.sh merge <S>             concatenate stage S's shard outputs, run its merge steps, write the next stage's inputs
#   tst-recount.sh all                   every stage on this machine, one shard
#
# $W (default ./tst-recount-work) holds the inputs, the shard outputs (out/<run>.<k>) and the merged outputs (<run>.out).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
cd "$ROOT"
W=${W:-$ROOT/tst-recount-work}
E="python3 pipeline/sim/emit-tst-openers-tp.py"
REL=pipeline/sim
B=$REL/tst2bag-tp-rs/target/release/tst2bag-tp
D=$REL/tst-d-rs/target/release/tst-d
V=$REL/tst-b1vec-rs/target/release/tst-b1vec
T=$REL/tst-tsd-rs/target/release/tst-tsd
export JOBS=${JOBS:-$(nproc)}
# NO180=1 (exported, so every counter and the emitter read it): the no-180 ranking. Its artefacts are the -no180 siblings
# of the 180 ones, and stage A also recounts the original shapes, which the 180 run reads from analysis/tst-openers.json.
TAG=""; [ "${NO180:-}" = 1 ] && TAG="-no180"
mkdir -p "$W/out"

# the run names a spec line stands for (a split run @<p> stands for four)
names() { case $1 in @*) local p=${1#@}; echo "${p}sd0 ${p}sd1 ${p}sd2 ${p}inf" ;; *) echo "$1" ;; esac; }

# run spec per stage: <name> <input> <binary> <env...>
runs() {
  case $1 in
    A) echo "mirror mirror.in $B"; echo "enum enum.in $B"; [ -z "$TAG" ] || echo "orig orig.in $B" ;;
    # the candidate lists (FIXED_BOARDS=1) are these two runs' board lists: FIXED_BOARDS lists the same buildable boards in
    # the same order and only skips the counting, and --cand-merge reads names and pieces alone, so it reads last/lasth
    B) echo "last tpl.in $B FIXED=1 TPL=1 LASTONLY=1"; echo "lasth tpl.in $B FIXED=1 LASTONLY=1" ;;
    # ALLSDB: one DP per input line for the four soft-drop budgets at once (each output line is `<b>\t<the SDB=<b> line>`);
    # a run named @<p> is split by that tag into <p>sd0 <p>sd1 <p>sd2 <p>inf, the runs the merge reads
    C) echo "@ multi.in $B MULTI=1 ALLSDB=1"; echo "@h hmulti.in $B MULTI=1 ALLSDB=1" ;;
    D) echo "kept kept.in $D"; echo "x x.in $D"; echo "b1 b1.in $V"; echo "xb1 xb1.in $V" ;;
    E) echo "tsd tsd.in $T" ;;
    *) echo "unknown stage $1" >&2; exit 2 ;;
  esac
}

build() {
  for c in tst2bag-tp-rs tst-d-rs tst-b1vec-rs tst-tsd-rs tst-sets-rs; do
    cargo build --release --locked --manifest-path $REL/$c/Cargo.toml
  done
}

shard() {
  local S=$1 k=$2 n=$3 pids=() name input bin envs
  # a stage's runs go side by side, so one run's tail does not leave the runner's cores idle; each must succeed
  while read -r name input bin envs; do
    run_one "$S" "$k" "$n" "$name" "$input" "$bin" "$envs" &
    pids+=($!)
  done < <(runs "$S")
  local p; for p in "${pids[@]}"; do wait "$p"; done
}

# The lines of shard k of n. Stage E is split by LPT on a per-line cost estimate, because its cost is set by how many
# pieces the line leaves over (old per-line CPU, 2026-12-06 180 run: 0 left ~1 s, 1 ~4 s, 2 ~30 s, 4 ~13400 s), so
# NR % n put up to three of the heavy lines on one shard and it hit the job timeout. Heaviest first, each line to the
# least loaded shard (ties to the lowest), every shard's lines in input order: deterministic, and the shards partition
# the input. Other stages keep NR % n.
select_lines() {
  local S=$1 k=$2 n=$3 f=$4
  if [ "$S" = E ]; then
    python3 - "$k" "$n" "$f" <<'PY'
import sys
k, n, f = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
lines = [l.rstrip("\n") for l in open(f) if l.strip()]
cost = {0: 1, 1: 4, 2: 30, 3: 1000, 4: 13400}
def w(l):
    left = l.split("|")[1] if "|" in l else ""
    return cost.get(len(left), 13400)
load, owner = [0] * n, [0] * len(lines)
for i in sorted(range(len(lines)), key=lambda i: (-w(lines[i]), i)):
    s = min(range(n), key=lambda j: (load[j], j)); owner[i] = s; load[s] += w(lines[i])
sys.stdout.write("".join(l + "\n" for i, l in enumerate(lines) if owner[i] == k))
PY
  else
    awk -v k="$k" -v n="$n" 'NF && (NR % n) == k' "$f"
  fi
}

run_one() {
  local S=$1 k=$2 n=$3 name=$4 input=$5 bin=$6 envs=$7 t0=$SECONDS
  if [[ $name == @* ]]; then
    local p=${name#@}
    # shellcheck disable=SC2086
    select_lines "$S" "$k" "$n" "$W/$input" | env $envs "$bin" \
      | awk -F'\t' -v o="$W/out" -v p="$p" -v k="$k" '
          BEGIN { f["0"] = p "sd0"; f["1"] = p "sd1"; f["2"] = p "sd2"; f["inf"] = p "inf"; for (t in f) printf "" > (o "/" f[t] "." k) }
          !($1 in f) { print "bad ALLSDB tag: " $1 > "/dev/stderr"; exit 1 }
          { print substr($0, length($1) + 2) > (o "/" f[$1] "." k) }'
  else
    # shellcheck disable=SC2086
    select_lines "$S" "$k" "$n" "$W/$input" | env $envs "$bin" > "$W/out/$name.$k"
  fi
  local r; for r in $(names "$name"); do
    echo "$S $r shard $k/$n: $(wc -l < "$W/out/$r.$k") lines in $((SECONDS - t0)) s" | tee -a "$W/out/times.$S.$k"
  done
}

cat_runs() {
  runs "$1" | while read -r spec _; do for name in $(names "$spec"); do
    # every shard of a run must be present (a missing shard is a smaller, silently wrong count)
    local got; got=$(ls "$W/out/$name".* 2>/dev/null | wc -l)
    [ "$got" -eq "${NSHARDS:-$got}" ] || { echo "$name: $got shard files, want $NSHARDS" >&2; exit 1; }
    cat "$W/out/$name".* > "$W/$name.out"
    echo "$name: $(wc -l < "$W/$name.out") lines"
  done; done
}

prep() {
  $E --shape-input > "$W/mirror.in"
  $E --enum-input > "$W/enum.in"
  [ -z "$TAG" ] || $E --orig-input > "$W/orig.in"
  wc -l "$W"/*.in
}

merge() {
  local S=$1
  cat_runs "$S"
  case $S in
    A) [ -z "$TAG" ] || $E --orig-merge "$W/orig.out"
       $E --enum-merge "$W/enum.out"
       $E --tpl-input --mirror-out "$W/mirror.out" > "$W/tpl.in" ;;
    B) $E --multi-input --last "$W/last.out" --mirror-out "$W/mirror.out" > "$W/multi.in"
       $E --multi-input --held --last-held "$W/lasth.out" --mirror-out "$W/mirror.out" > "$W/hmulti.in" ;;
    C) $E --merge --last "$W/last.out" --mirror-out "$W/mirror.out" --sd0 "$W/sd0.out" --sd1 "$W/sd1.out" \
          --sd2 "$W/sd2.out" --inf "$W/inf.out" --out "analysis/tst-openers-tp$TAG.json"
       $E --merge --reuse-placed "analysis/tst-openers-tp$TAG.json" --last-held "$W/lasth.out" --hsd0 "$W/hsd0.out" \
          --hsd1 "$W/hsd1.out" --hsd2 "$W/hsd2.out" --hinf "$W/hinf.out" --out "analysis/tst-openers-tp$TAG.json"
       $E --validate
       $E --cand-merge "$W/last.out" "$W/lasth.out" --cand-out "$W/cand.json"
       $E --x-input --cand "$W/cand.json" > "$W/x.in"
       $E --x-input --kept > "$W/kept.in"
       $E --b1-input > "$W/b1.in"
       cut -d'#' -f1,2 "$W/x.in" > "$W/xb1.in" ;;
    D) $E --b1-merge "$W/b1.out"
       $E --x-verify "$W/kept.out"
       $E --x-merge "$W/x.out" "$W/xb1.out" --cand "$W/cand.json"
       $E --families
       $E --tsd-input > "$W/tsd.in" ;;
    E) $E --tsd "$W/tsd.out"
       $E --tsd-check
       $E --sets
       $E --check ;;
  esac
}

case ${1:-} in
  build) build ;;
  prep) prep ;;
  shard) shard "$2" "$3" "$4" ;;
  lines) select_lines "$2" "$3" "$4" "$W/$5" ;;
  merge) merge "$2" ;;
  all) build; prep; for S in A B C D E; do shard $S 0 1; NSHARDS=1 merge $S; done ;;
  *) sed -n '2,15p' "$0"; exit 2 ;;
esac
