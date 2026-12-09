# worktree-cleanup

Finds git worktrees whose work is finished, reports them by size and age, and moves the ones you pick to the Trash. Worktrees pile up
quietly: one repo had 100 of them, 800 merged local branches and most of its disk in a handful of build folders.

Deleting the wrong one is expensive: uncommitted work, or a plan in a globally ignored folder that `git worktree remove` deletes without a
word. So the job is split in two. A script gathers the facts and judges them the same way every time; you decide.

## How it works

1. **Gathers.** A read-only script lists every worktree with its size, age, idle time, PR state, uncommitted and ignored files. In the
   Claude desktop app it also reads your sessions, because a worktree can belong to a session that is idle right now.
2. **Sorts each worktree into a group:**

   | Group | Meaning | Removable |
   |---|---|---|
   | `safe` | Proof that the work landed, nothing uncommitted, no ignored files worth keeping | yes |
   | `review` | Something could be lost or the work looks unfinished; the reason says what | only after a decision on that item |
   | `keep` | Main checkout, this session, locked, open PR, running session, a process holding files, recent activity | script refuses |
   | `pool` | Idle checkout from the app's reuse pool; the app reaps those itself | leave it |
   | `stale-entry` | Git remembers a directory that is gone | pruned |

   Proof of "landed" is one of: no commits beyond base; a merged PR at this commit or containing it; every commit already in base as the
   same patch; merging into base changes nothing. A merged PR with newer commits on top isn't proof, and neither is a closed PR. Ignored
   files count as work unless they're build output or byte-identical to the main checkout's copy.
3. **Presents** what you need to choose: the biggest space hogs in plain words, work somebody started and left (with the gist of where
   its session stopped), the `safe` total, every `review` item with what is really at stake.
4. **Asks** with real numbers: all safe ones, only those idle 30 days, only the biggest, nothing. `review` items, slimming build output
   and deleting merged branches are asked separately.
5. **Moves** what you approved to the Trash, judging each item again right before the move, since other sessions run at the same time.
   Commits of a detached worktree that aren't in base get a `refs/worktree-rescue/<name>` ref first, so they survive garbage collection.
6. **Reports back** what moved, what was skipped and why, and that the disk space returns only once you empty the Trash.

Every action and commit id is logged to `<git-common-dir>/worktree-cleanup.log`, so a deleted branch comes back with
`git branch <name> <sha>`.

## What it never does

- Delete permanently. No emptying the Trash, no `rm -rf`, `git worktree remove --force` or `git clean`.
- Push, or touch remote branches. The report's only write is `git fetch --prune`, which updates remote-tracking refs.
- Remove a `review` item on a yes to "all safe", or anything in `keep`.
- Delete a branch unless you asked for it, and then only with proof of merge and never one a known session needs to resume.
- Move anything in an unattended or scheduled run: it stops at the report.

## Use

Run `/worktree-cleanup:worktree-cleanup`, or just ask: "clean up merged worktrees", "which worktrees can go", "I'm running out of disk".
For only an overview, say so; it stops after the report.

The script also runs on its own:

```bash
python3 skills/worktree-cleanup/scripts/worktrees.py report      # read-only
python3 skills/worktree-cleanup/scripts/worktrees.py --help
```

## Requires

Python 3.9 or newer and git. `gh` is optional and adds PR evidence; without it, proof of merge comes from git alone. The Trash is
`/usr/bin/trash` or `~/.Trash` on macOS and `gio trash` on Linux; with neither, nothing is removed. Session awareness needs the
Claude desktop app; elsewhere the report warns that it couldn't see sessions.

Run the tests from the repo root:

```bash
python3 -m unittest discover -s plugins/worktree-cleanup/tests
```
