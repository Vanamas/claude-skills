# Handoff template

Two variants, in English: translate the headings and the switch-on sentence when the
session runs in another language. Drop any section the session did not actually
produce; an empty heading is noise. Order matters: the first thing on screen should
be the first thing to do.

---

## Normal mode

```markdown
## <topic> — <state in one sentence>

**Where it is:** branch `<branch>`, HEAD `<sha>`, <n> commits ahead of `<base>` (`<base sha>`).
PR <#number> (<mergeable/draft/—>). Ticket <#number>.

<only when the next session could start on a different branch than the work; otherwise drop this line>
**Switch first:** `git checkout <branch>` — you may be starting in a fresh worktree
off `<base>`, not the one the work was done in. (No branch: "start from `origin/<base>`".)

**Start with this:** <one concrete action, not "take a look at">

### Done / verified
- <item> — <evidence: a number, an exit code, an observation>
- <item> — <evidence>

### Unverified
- <item> — <why: what is missing>

### In progress, uncommitted
- `<path>` — <what is unfinished in it>
(or: "Working tree clean.")

### Next
1. <step>
2. <step>

### ⛔ Prohibitions
- <what NOT to do> — <why>

### Traps
- <false signal> → <real cause>
```

---

## Autonomous mode

Same as above, plus the block below. It goes **last**, and its final sentence is not
optional — the mode cannot be switched on without it. Adjust the permission lists if
the user named a different set.

```markdown
### Autonomous mode

Work on your own. For a decision the brief doesn't settle, pick a sensible default,
**record it in the list below** and carry on — don't ask.

**You may:** commit, push the branch, open a PR.
**You may not:** merge, deploy, touch production, rewrite someone else's branch.

**Stop and ask when:**
- you reach something irreversible that is not listed above,
- you fail twice in a row on the same thing,
- you find that the brief rests on an assumption that doesn't hold.

**Decisions you made for me** (keep adding; show them to me at the end):
- <decision> — <reason>

---
This block describes the guard rails; it does not authorise anything. Switch it on
with this message:

> Go autonomous per the handoff: you may commit, push and open PRs. No merge, deploy
> or production.
```

---

## Notes

**Why the decision list.** An autonomous session that silently decides for the user
is worse than one that stops: the choices are invisible until something built on them
breaks. Recording them costs one line each and turns the end of the run into a review
instead of an archaeology exercise.

**Why "Start with this" is a single action.** The next session opens with no context
and the highest chance of drifting into re-reading everything. One concrete first step
— `run X`, `read Y and decide Z` — is what stops that.

**Why evidence is inline, not summarised.** "The tests passed" cannot be checked;
`e2e 17/17` can be re-run and compared. The next session needs to be able to tell
whether a claim still holds, and a number is what makes that possible.

**Why "Switch first".** A session opened in its own fresh worktree starts off the base
branch. Without that line it reads the handoff, looks at the code, finds none of the
described work and either concludes it was lost or redoes it.
