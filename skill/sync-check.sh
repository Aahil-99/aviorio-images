#!/bin/sh
# Checks the aviorio-image-optimizer skill folder and this repo hold the same files.
# Usage: sh skill/sync-check.sh [skill folder]   (run from the repo root)
S=${1:-/mnt/project-files/aviorio-skill-updates/aviorio-image-optimizer}
bad=0
for pair in "skill/SKILL.md $S/SKILL.md" "skill/SETUP.md $S/SETUP.md" \
  "imgtool.py $S/scripts/imgtool.py" "imgtool.py $S/github-repo/imgtool.py" \
  "requirements.txt $S/github-repo/requirements.txt" \
  ".github/workflows/images.yml $S/github-repo/.github/workflows/images.yml"; do
  set -- $pair
  if ! cmp -s "$1" "$2"; then echo "DIFFERS: $1 vs $2"; bad=1; fi
done
[ $bad = 0 ] && echo "all in sync"
exit $bad
