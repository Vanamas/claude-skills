#!/bin/bash
# Builds a throwaway repo with one worktree per situation the skill must tell apart.
# Usage: make_fixture.sh <empty-dir>; writes prs.json there as the stand-in for `gh pr list`.
set -euo pipefail
root=$1; mkdir -p "$root"; root=$(cd "$root" && pwd -P); cd "$root"
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
git init -q --bare origin.git -b main
git clone -q origin.git repo 2>/dev/null; cd repo
git checkout -q -b main 2>/dev/null || true
printf 'build/\n*.secret\nnotes/\n.claude/\n' > .gitignore; echo one > a.txt
git add .; git commit -qm init; git push -q -u origin main
git remote set-head origin main >/dev/null
echo k > app.secret
wt() { git worktree add -q ".claude/worktrees/$1" -b "$1"; }
change() { (cd ".claude/worktrees/$1"; echo "$1" > "$1.txt"; git add .; git commit -qm "$1"); }

wt merged-real; change merged-real; git merge -q --no-ff -m m merged-real; git push -q
wt squashed-pr; change squashed-pr; git -C .claude/worktrees/squashed-pr push -q origin squashed-pr
git merge -q --squash squashed-pr; git commit -qm 'squash (#2)'; git push -q
echo more >> a.txt; git commit -qam later; git push -q
SQUASH=$(git rev-parse squashed-pr)
wt big-merged
mkdir -p .claude/worktrees/big-merged/build; dd if=/dev/urandom of=.claude/worktrees/big-merged/build/out.bin bs=1048576 count=20 2>/dev/null
wt old-merged
wt dirty-merged; echo x >> .claude/worktrees/dirty-merged/a.txt
wt untracked-merged; echo x > .claude/worktrees/untracked-merged/draft.md
wt ignored-notes; mkdir .claude/worktrees/ignored-notes/notes; echo plan > .claude/worktrees/ignored-notes/notes/plan.md
wt same-secret; cp app.secret .claude/worktrees/same-secret/app.secret
wt other-secret; echo different > .claude/worktrees/other-secret/app.secret
wt unpushed; change unpushed
wt pushed-unmerged; change pushed-unmerged; git -C .claude/worktrees/pushed-unmerged push -q origin pushed-unmerged
wt open-pr; change open-pr; git -C .claude/worktrees/open-pr push -q origin open-pr
mkdir -p .claude/worktrees/open-pr/build; dd if=/dev/urandom of=.claude/worktrees/open-pr/build/out.bin bs=1048576 count=30 2>/dev/null
OPEN=$(git rev-parse open-pr)
wt closed-pr; change closed-pr; git -C .claude/worktrees/closed-pr push -q origin closed-pr
CLOSED=$(git rev-parse closed-pr)
wt locked-one; git worktree lock --reason 'keep me' .claude/worktrees/locked-one
git worktree add -q --detach .claude/worktrees/detached-work; (cd .claude/worktrees/detached-work; echo d > d.txt; git add .; git commit -qm d)
git worktree add -q --detach .claude/worktrees/agent-detached-clean
wt gone-dir; rm -rf .claude/worktrees/gone-dir
mkdir -p .claude/worktrees/orphan-dir; echo x > .claude/worktrees/orphan-dir/f
wt recent
git branch merged-no-worktree HEAD~3
git branch unmerged-no-worktree unpushed
git branch squashed-no-worktree "$SQUASH"
cat > ../prs.json <<JSON
[{"number":2,"state":"MERGED","headRefName":"squashed-pr","headRefOid":"$SQUASH","baseRefName":"main","createdAt":"2026-01-01T00:00:00Z"},
 {"number":3,"state":"OPEN","headRefName":"open-pr","headRefOid":"$OPEN","baseRefName":"main","createdAt":"2026-01-02T00:00:00Z"},
 {"number":4,"state":"CLOSED","headRefName":"closed-pr","headRefOid":"$CLOSED","baseRefName":"main","createdAt":"2026-01-03T00:00:00Z"}]
JSON
# Everything old except `recent`, so that the idle guard only speaks where it is meant to.
old=$(date -v-45d +%Y%m%d%H%M 2>/dev/null || date -d '45 days ago' +%Y%m%d%H%M)
for d in .git/worktrees/*; do [ "$(basename "$d")" = recent ] || find "$d" -type f -exec touch -t "$old" {} +; done
find .claude/worktrees -type f -not -path '*/recent/*' -exec touch -t "$old" {} +
