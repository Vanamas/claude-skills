# release-planning

Prepares a release so that a fresh session can implement it unattended, for example overnight, and afterwards
reviews how that run went.

The result is a milestone of tickets that can be worked through without asking anyone anything, a runbook, and
the prompt that starts the run. The skill stops there: it doesn't execute the run, bump versions or ship builds.

Most autonomous runs fail in ways you could have seen while planning: stale tickets, two PRs editing the same
file, a missing merge order, a product decision the agent made alone. This skill checks for those before anything
starts. Your part is one batched round of decisions in the middle, and a finished plan at the end.

## When to use it

| Good for | Not for |
|---|---|
| "Prepare the next release as tickets" | Writing a single issue |
| Turning a range of tickets into a milestone | Checking a ticket's status |
| Triaging open issues and flagging stale ones | A roadmap for the whole codebase |
| Tickets with acceptance criteria for an unattended session | Executing the run or shipping a build |
| "How did the overnight run go?" | A find-and-fix pass that invents its own work |

## How it works

| Phase | What happens |
|---|---|
| 0 Orient | Reads the base branch, tracker, repo rules and CI gates. Finds what a merge deploys, how many builds the machine can run at once, and whether git hooks run builds. If an earlier run exists, starts with its retro. |
| 1 Hard state | Reads tickets with their comments as evidence, not as a to-do list. Finds work already in flight, and tickets that are already done. A fix claimed in notes counts only if it's on the base branch. |
| 2 Discover | Three read-only agents look for what else is worth shipping (below). Skipped if you asked only for triage or a given ticket range. |
| 3 Shape | Drafts a one-sentence theme, the items with their effort and shape, a recommended version, and what's explicitly out of scope. |
| 4 Decide | Asks what it can't derive, in one round. What has a sensible default it decides itself and lists for your review. |
| 5 Briefs | Writes each ticket as a file and verifies every claim about the code. A script checks paths and dependencies and prints a file-collision matrix. |
| 6 File | Shows a table and asks once. Then files the milestone, the tickets in dependency order, and a tracking ticket. |
| 7 Runbook | Creates or amends `docs/AUTONOMOUS_TICKETS.md`, checks it against every ticket, and writes the launch prompt. |
| 8 Hand over | Gives you the streams, its own decisions, a preflight checklist and the launch prompt. |

### The discovery agents

| Agent | Asks |
|---|---|
| signal-scout | What do users and production say? Crash reports, support mail, store reviews, analytics, whatever the project has connected |
| state-auditor | What does the code say? Debt blocking the work, test gaps, stale docs, platform deadlines |
| product-ideator | What's missing? Dead ends, unused data, half-shipped features, platform parity |

### Ticket shapes

Each ticket gets a shape, which tells the run what it may do:

| Shape | Meaning | The run does |
|---|---|---|
| `auto-ok` | Complete brief, no product choice left | A fix PR with tests |
| `needs-decision` | A real choice is still open | A PR with options, evidence and a recommendation, no production code |
| `epic` / spec | Too big or not designed yet | A spec PR, no code |
| human-only | Store, legal, pricing, device sign-off | Nothing; it goes on your checklist |

Anything where the code encodes a verdict about health, money, privacy, security, auth or data loss stays
`needs-decision` unless you decide it now.

### What you decide

Only what an agent must not guess, typically:

- which proposed additions go in, and the version
- open product questions that a ticket depends on
- named exceptions to hard boundaries, such as "may this ticket add one migration?"
- stacked PRs, or waiting for each merge
- whether the run may use devices, and whether review findings get fixed in the same PR

## What you get

- **Tickets** in your tracker, each with context, decisions with name and date, what to do, boundaries, and
  done-when criteria, including a test that must fail against the old code, and the files it expects to touch, so
  the run can see collisions. Filing is safe to re-run: an interrupted run updates its comments instead of
  doubling them.
- **A tracking ticket** with the merge order and predicted conflicts, your manual steps, what a merge deploys, the
  skill's own decisions for review, and what's not in this release.
- **A runbook** in the repo, so the contract can be reviewed and reused, plus one docs PR that must be merged before
  launch. It keeps PRs free of open questions (choices made conservatively are listed as defaults taken) and ends
  with a regression pass of the whole release candidate.
- **A launch prompt** for an orchestrator that doesn't write code itself, with hard limits and machine-safety rules.
  A PR stays draft until its review fixes and device pass are in, so only ready PRs reach the merge order.
  The prompt describes the guard rails and doesn't grant them: autonomy starts only when you send its final sentence.

The skill follows your repo's git rules. If a human must review first, it stages by explicit path and stops.

## After the run

Ask "how did the run go?", or start planning the next release, where the retro runs first. It reads the run's report, what
happened to its PRs, merge conflicts, tickets that never became PRs, and every place you had to step in. Each
intervention points at something the plan left out.

Repo-specific traps go into the runbook, unfinished work becomes candidates for the next release, and it proposes general
lessons for your approval. A plugin update overwrites the plugin's own files, so keep those lessons in your own notes.

## Where the rules come from

[`lessons.md`](skills/release-planning/references/lessons.md) lists 55 failures from real runs with the step that now prevents
each. For example, one Gradle install landed a debug build on someone's own phone, parallel builds exhausted memory, a contract
said deploys were manual while every merge deployed, and one run made a health-related call on its own.

## Use

Run `/release-planning:release-planning`, or just ask in your own words. It talks to you in your language, and writes tickets in
the language the repo already uses. Keywords that tools parse, such as `Closes #N` and `Depends on:`, stay in English.

## Requires

- Python 3 and git.
- A tracker. Filing by script needs GitHub and `gh`. Gitea, Jira and Linear work through their MCP tools, and plain Markdown files in
  the repo work too. See [`trackers.md`](skills/release-planning/references/trackers.md).
- A repo with CI gates that a session can run. The rules assume mobile and Gradle projects, but the procedure works elsewhere.

The `oversight` plugin can replace the state-auditor for a deep audit if you have it, but it isn't required.
