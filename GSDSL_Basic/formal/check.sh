#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export LEAN_PATH=.
lean --version
for name in Core9 Edges9 Guard9 Merge9 Search9 Boundary9; do
  lean -o "$name.olean" "$name.lean"
done
lean Example9.lean
dest=../experiments/results
for n in 15 25; do
  expected=2199
  if [ "$n" = 25 ]; then expected=2997; fi
  for stem in certs mutated; do
    test "$(wc -l < "$dest/$stem$n.txt")" -eq "$expected"
  done
done
lean --run Batch9.lean "$dest"/{certs,mutated}{15,25}.txt
tmpfile="$(mktemp)"
trap 'rm -f "$tmpfile"' EXIT
lean --run Trials9.lean > "$tmpfile"
cmp "$tmpfile" "$dest/lean.txt"
echo 'Kernel examples passed. Trial rows match the reference.'
