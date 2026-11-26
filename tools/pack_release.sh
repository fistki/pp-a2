#!/usr/bin/env bash
# Pack the released dataset tree into gzip tarballs for GitHub Release assets.
# Usage: tools/pack_release.sh <release-tree-dir> <out-dir> [dir-with-earlier-assets]
# Tree layout: events/ attacks/ metadata/ kinds/ streams/ baseline_scores/ README.md LICENSE MANIFEST.json
# The event files of the three high-volume identities do not change between versions. When the third argument
# names a directory that holds their earlier tarballs, those are copied unchanged, so their checksums stay the same.
set -euo pipefail
SRC=${1:?release tree}; OUT=${2:?out dir}; V1=${3:-}; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
[ -n "$V1" ] && V1=$(cd "$V1" && pwd)
cd "$SRC"
# GNU tar writes the entries in name order and without the packer's user and group; other tars pack with their defaults.
if tar --version 2>/dev/null | grep -q "GNU tar"; then T="tar --owner=0 --group=0 --numeric-owner --sort=name -cf -"
elif command -v gtar >/dev/null 2>&1; then T="gtar --owner=0 --group=0 --numeric-owner --sort=name -cf -"
else T="tar -cf -"; export COPYFILE_DISABLE=1; fi
$T attacks metadata README.md LICENSE MANIFEST.json | gzip -n -6 > "$OUT/nhi-dataset-meta.tar.gz"
big="app-platform-role service-role-ecs admin-sso-role"
for n in $big; do
  if [ -n "$V1" ] && [ -f "$V1/nhi-events-$n.tar.gz" ]; then cp "$V1/nhi-events-$n.tar.gz" "$OUT/"
  else $T events/events_train_$n.jsonl events/events_test_$n.jsonl | gzip -n -6 > "$OUT/nhi-events-$n.tar.gz"; fi
done
pat=$(echo $big | sed 's/ /|/g')
rest=$(ls events | grep -v -E "events_(train|test)_($pat)\.jsonl")
$T $(for f in $rest; do echo events/$f; done) | gzip -n -6 > "$OUT/nhi-events-rest.tar.gz"
$T streams | gzip -n -6 > "$OUT/ambit-streams.tar.gz"
$T kinds | gzip -n -6 > "$OUT/ambit-kinds.tar.gz"
$T baseline_scores | gzip -n -6 > "$OUT/ambit-baseline-scores.tar.gz"
cd "$OUT"
for f in *.tar.gz; do
  sz=$(stat -f%z "$f" 2>/dev/null || stat -c%s "$f")
  if [ "$sz" -gt 1900000000 ]; then split -b 1900m "$f" "$f.part" && rm "$f"; fi
done
rm -f SHA256SUMS                      # the list must not contain itself
if command -v sha256sum >/dev/null 2>&1; then sha256sum *.tar.gz* > SHA256SUMS.tmp; else shasum -a 256 *.tar.gz* > SHA256SUMS.tmp; fi
mv SHA256SUMS.tmp SHA256SUMS
ls -la "$OUT"
