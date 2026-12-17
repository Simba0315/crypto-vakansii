#!/usr/bin/env bash
# The daily Search Console record (gsc_report.py) on the "data" branch, folder gsc/, without downloading the jobs database.
#
#   gscstore.sh get <dir>     the branch's gsc/ files into <dir> (exit 2: no data branch yet)
#   gscstore.sh put <dir>     the files of <dir> into gsc/ of the branch, as a new commit on top of it (needs GH_TOKEN)
#
# The data branch holds about 500 MB of jobs; a blobless, shallow, sparse fetch reads only its tree and the gsc/ files (under a
# second). update.yml rebuilds the branch as one fresh commit, so before each of its pushes it calls "get" into the folder it
# pushes: the record is carried over. gsc.yml also keeps the record in the Actions cache and puts back what a lost push dropped.
set -euo pipefail
repo="https://github.com/${GITHUB_REPOSITORY:-Simba0315/crypto-vakansii}.git"
auth_repo="$repo"
[ -n "${GH_TOKEN:-}" ] && auth_repo="https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY:-Simba0315/crypto-vakansii}.git"

checkout() {   # a temporary repository with the branch's gsc/ checked out; prints its path
  local w; w="$(mktemp -d)"
  git -C "$w" init -q
  git -C "$w" remote add origin "$auth_repo"
  if ! git -C "$w" ls-remote --exit-code --heads origin data >/dev/null 2>&1; then rm -rf "$w"; return 2; fi
  git -C "$w" fetch -q --depth=1 --filter=blob:none origin data
  git -C "$w" sparse-checkout set --no-cone /gsc/ >/dev/null
  git -C "$w" checkout -q -B data FETCH_HEAD
  echo "$w"
}

case "${1:-}" in
  get)
    out="${2:?get needs a directory}"
    w="$(checkout)" || exit $?
    mkdir -p "$out"
    [ -d "$w/gsc" ] && cp -R "$w/gsc/." "$out/"
    rm -rf "$w"
    ;;
  put)
    src="${2:?put needs a directory}"
    [ -n "${GH_TOKEN:-}" ] || { echo "gscstore: no GH_TOKEN, not saved"; exit 1; }
    for attempt in 1 2 3; do
      w="$(checkout)" || { echo "gscstore: no data branch, not saved"; exit 1; }
      mkdir -p "$w/gsc"
      cp -R "$src/." "$w/gsc/"
      git -C "$w" add gsc
      if git -C "$w" diff --cached --quiet; then echo "gscstore: nothing new"; rm -rf "$w"; exit 0; fi
      git -C "$w" -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
        commit -q -m "Search Console record"
      if git -C "$w" push -q origin data:data 2>/dev/null; then echo "gscstore: saved to the data branch"; rm -rf "$w"; exit 0; fi
      rm -rf "$w"; echo "gscstore: the branch moved, trying again ($attempt)"; sleep 10
    done
    echo "gscstore: could not push"; exit 1
    ;;
  *) echo "usage: gscstore.sh get <dir> | put <dir>" >&2; exit 2 ;;
esac
