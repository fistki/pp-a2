#!/usr/bin/env bash
# Author-run: create the GitHub Release and upload the packed dataset assets.
# Usage: tools/publish_release.sh <tag> <pack-dir>      e.g. tools/publish_release.sh v2.1 <dir written by tools/pack_release.sh>
set -euo pipefail
TAG=${1:?tag}; PACK=${2:?pack dir}; REPO=fistki/pp-a2
gh release create "$TAG" -R $REPO --title "Ambit code + dataset $TAG" --notes-file "$(dirname "$0")/../RELEASE_NOTES.md" --verify-tag 2>/dev/null \
  || gh release create "$TAG" -R $REPO --title "Ambit code + dataset $TAG" --notes-file "$(dirname "$0")/../RELEASE_NOTES.md"
gh release upload "$TAG" -R $REPO "$PACK"/* --clobber
gh release view "$TAG" -R $REPO
