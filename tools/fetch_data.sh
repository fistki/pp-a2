#!/usr/bin/env bash
# Download the dataset release assets from GitHub, check them against SHA256SUMS, unpack into data/, and check
# every unpacked file against data/MANIFEST.json. Exits with an error if a check fails.
# Usage: tools/fetch_data.sh [tag]   (default: latest release). Needs the GitHub CLI (gh).
set -euo pipefail
REPO=fistki/pp-a2; TAG=${1:-}
cd "$(dirname "$0")/.."; mkdir -p data/_dl
if [ -n "$TAG" ]; then gh release download "$TAG" -R $REPO -D data/_dl --clobber
else gh release download -R $REPO -D data/_dl --clobber --pattern '*'; fi
cd data/_dl
python3 - <<'PY'
import hashlib,pathlib,sys
bad=0
for line in open('SHA256SUMS'):
    h,name=line.split()[0],line.split()[-1].lstrip('*')
    p=pathlib.Path(name)
    if name=='SHA256SUMS': continue
    if not p.exists(): print('listed but not downloaded',name); bad+=1; continue
    d=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1<<22), b''): d.update(chunk)
    if d.hexdigest()!=h: print('checksum mismatch',name); bad+=1
print('asset checksums:', 'OK' if bad==0 else f'{bad} bad'); sys.exit(1 if bad else 0)
PY
for p in $(ls | grep -E '\.partaa$' || true); do base=${p%.partaa}; cat "$base".part* > "$base"; rm "$base".part*; done
for t in *.tar.gz; do tar -xzf "$t" -C .. 2>/dev/null || tar -xzf "$t" -C ..; done
find .. -name '._*' -type f -delete     # macOS metadata entries inside some tarballs
cd ../.. && rm -rf data/_dl
python3 - <<'PY'
import json,hashlib,pathlib
m=json.load(open('data/MANIFEST.json')); bad=0
for e in m['files']:
    p=pathlib.Path('data')/e['path']
    if not p.exists(): print('missing',e['path']); bad+=1; continue
    d=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1<<22), b''): d.update(chunk)
    if d.hexdigest()!=e['sha256']: print('sha mismatch',e['path']); bad+=1
print('manifest check:', 'OK' if bad==0 else f'{bad} problems')
import sys; sys.exit(1 if bad else 0)
PY
