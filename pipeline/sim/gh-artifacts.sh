#!/usr/bin/env bash
# gh-artifacts.sh <run-id> <name | glob> <dest>: download a run's artifacts through the REST API, every page.
# actions/download-artifact with run-id lists only the first 100 artifacts of a run, and a tst-recount run holds more
# (2026-11-30: merge-D found 34 of its 40 shards). A plain name extracts into <dest>; a glob extracts each match into
# <dest>/<name>, the action's layouts. A name that matches no artifact, or two, is an error; so is a glob matching none.
set -euo pipefail
run=$1 want=$2 dest=$3 repo=${GITHUB_REPOSITORY:?}
mapfile -t rows < <(gh api --paginate "repos/$repo/actions/runs/$run/artifacts?per_page=100" \
  --jq '.artifacts[] | select(.expired | not) | "\(.id) \(.name)"')
picked=()
for r in "${rows[@]}"; do
  # shellcheck disable=SC2053
  [[ ${r#* } == $want ]] && picked+=("$r")
done
glob=0; [[ $want == *[*?[]* ]] && glob=1
if [ "$glob" = 0 ] && [ "${#picked[@]}" -ne 1 ]; then echo "artifact $want in run $run: ${#picked[@]} found" >&2; exit 1; fi
if [ "${#picked[@]}" -eq 0 ]; then echo "no artifact matches $want in run $run" >&2; exit 1; fi
mkdir -p "$dest"; tmp=$(mktemp -d)
for r in "${picked[@]}"; do
  id=${r%% *} name=${r#* } out=$dest; [ "$glob" = 1 ] && out=$dest/$name
  gh api "repos/$repo/actions/artifacts/$id/zip" > "$tmp/a.zip"
  mkdir -p "$out"; unzip -q -o "$tmp/a.zip" -d "$out"
done
rm -rf "$tmp"
echo "$want from run $run: ${#picked[@]} artifact(s) of ${#rows[@]}"
