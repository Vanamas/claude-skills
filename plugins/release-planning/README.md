# release-planning

Prepares a release so that a fresh session can implement it unattended, for example overnight, and
afterwards reviews how that run went.

The result is a milestone of tickets that can be worked through without asking anyone anything, a
runbook, and the prompt that starts the run. The skill plans; it doesn't run the release, bump versions
or ship builds.

Your part is two moments: one batched round of decisions in the middle, and a finished plan to approve
at the end.

## When to use it

- "Prepare the next release as tickets", or turn a range of tickets into a milestone.
- Triage open issues for a release and flag the stale ones.
- Write tickets with acceptance criteria that an unattended session can implement.
- "How did the overnight run go?": what landed and what to learn from it.

Not for one issue, a status check, a codebase roadmap, or the run itself.

## What it does

| Phase | What happens |
|---|---|
| 0 Orient | Detects the tracker and reads the repo's rules, gates, release mechanics and what a merge deploys. Works out how many builds the machine can run at once. |
| 1 Hard state | Finds tickets already in flight (branch, worktree, PR) and checks in the code whether each one is already done. A fix claimed in notes counts only if it's on the base branch. |
| 2 Discover | A panel of specialists proposes candidates from signals, the state of the code and product ideas. |
| 3 Shape | Recommends the scope and version. Anything safety-relevant is marked as needing your decision. |
| 4 Decide | Asks every open question in one round: devices allowed, whether review findings get fixed in the PR, product choices. |
| 5 Briefs | Writes each ticket with the files it touches. A script checks that the paths exist and finds collisions, so conflicting tickets are serialized or placed in the merge order. |
| 6 File | Shows the plan and files the tickets after you confirm, or a dry run first. |
| 7 Runbook | Writes the runbook and launch prompt, and checks them for contradictions with the tickets and the repo. |
| 8 Hand over | Gives you the launch prompt and a preflight checklist. |

After a run, the retro compares what the plan promised with what landed, then fixes repo-specific
problems and records the general ones.

The steps come from real overnight runs. [`lessons.md`](skills/release-planning/references/lessons.md)
lists each failure, such as parallel builds exhausting memory or a debug build landing on someone's own
phone, along with the step that now prevents it.

## Use

Run `/release-planning:release-planning`, or just ask in your own words. It talks to you in your language
and writes tickets in the language the repo already uses.

## Requires

Python 3 and git. Filing tickets by script needs GitHub and `gh`. Gitea, Jira and Linear are supported
through their MCP tools, see [`trackers.md`](skills/release-planning/references/trackers.md). The
`oversight` plugin can serve as a deeper audit if you have it, but it isn't required.
