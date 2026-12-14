#!/usr/bin/env bash
# One Stage-3 unit (see .github/workflows/pc8-s3.yml). Usage: THREADS=n s3-unit.sh <unit>. Writes out/u<unit>.txt.
set -euo pipefail
u=$1; d=pipeline/sim/pc8-rs
set -a; source $d/s3-task.env; set +a
# Exact S2X solves one board at a time with S2XT threads; board-level THREADS>1 would run several ~3.5 GB solves at once (OOM).
if [ "${S2X:-0}" = 1 ]; then THREADS=1; fi
mkdir -p out
# S2XDISK keeps each DP layer on disk in S2PATHDIR (held-Z board peaks ~12 GB); /mnt needs sudo on GitHub runners.
if [ -n "${S2PATHDIR:-}" ]; then mkdir -p "$S2PATHDIR" 2>/dev/null || { sudo mkdir -p "$S2PATHDIR"; sudo chown "$(id -u)" "$S2PATHDIR"; }; df -h "$S2PATHDIR"; fi
if [ "$SPLIT" = pairs ]; then
  # One unit per (deal, board): SEEDS lists seed offsets, unit u = deal u / nb, board u % nb (fits deals one unit cannot).
  nb=$(grep -c . $d/s3-boards.txt); set -- $SEEDS; shift $((u / nb)); seed=$((SEED + $1))
  awk -v b=$((u % nb + 1)) 'NF && ++n == b' $d/s3-boards.txt > out/in-$u.txt
elif [ "$SPLIT" = boards ]; then
  awk -v u=$u -v n=$NSH '(NR-1) % n == u' $d/s3-boards.txt > out/in-$u.txt; seed=$SEED
else
  cp $d/s3-boards.txt out/in-$u.txt; seed=$((SEED + u))
fi
echo "unit $u: $(wc -l < out/in-$u.txt) boards, seed $seed, K2=$K2 B2=$B2 FINN=$FINN FINH=$FINH FREE=${FREE:-0} THREADS=$THREADS"
# NOCHECK=1 drops the C-Spin probe from every unit (solve it once per deal elsewhere, or reuse an earlier run on the same seeds).
chk=40300f0793f7fb; [ "${NOCHECK:-0}" = 1 ] && chk=
env ${chk:+CHECK=$chk} S2IN=out/in-$u.txt S2PER=1 FREE=${FREE:-0} K2=$K2 B2=$B2 FINN=$FINN FINH=$FINH MC_SEED=$seed MC_BUDGET=2000000 \
  THREADS=$THREADS S2OUT=out/u$u.txt $d/target/release/pc8 2> out/log-$u.txt
tail -3 out/log-$u.txt
rm -f out/in-$u.txt
