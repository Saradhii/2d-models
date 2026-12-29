#!/bin/bash
# ship.sh "Title" "PR text" : put the finished character on main through a pull request with a merge commit. Never forces, never deletes branches.
set -euo pipefail
cd /home/ubuntu/projects/2d-models-lab/repo
B=claude/new-characters; R=Saradhii/2d-models
[ "$(git branch --show-current)" = "$B" ]
git add README.md reference/README.md reference/still-to-draw.md reference/characters reference/gallery
git commit -q -m "$1" -m "Co-Authored-By: Claude Code <noreply@anthropic.com>"
git fetch -q origin main 2>/dev/null; git merge -q --no-edit origin/main 2>/dev/null || { echo "main changed and does not combine cleanly"; exit 1; }
git push -q -u origin "$B" 2>&1 | grep -v 'WARNING: gh' || true
url=$(gh pr create -R $R --base main --head "$B" --title "$1" --body "$2

🤖 Generated with [Claude Code](https://claude.com/claude-code)")
gh pr merge "$url" --merge >/dev/null; sleep 2
echo "$url $(gh pr view "$url" --json state --jq .state)"
git fetch -q origin main 2>/dev/null; git merge -q --ff-only origin/main; echo "main is now $(git log -1 --format='%h %s' origin/main)"
