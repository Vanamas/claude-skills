# Triage policy (v1)

How a merged, deduped finding list becomes three buckets: **implement**, **plan + issue**, **report only**. The policy errs conservative on purpose: a false "report only" costs the user one manual pass; a false "implement" costs them an unwanted PR and eroded trust in the whole skill.

## Step 1 — Hard-boundary screen (before anything else)

A finding goes to **plan + issue** regardless of size or confidence if the fix would require any of:

- adding, removing, or upgrading a dependency (incl. version catalog changes)
- DB schema change (new/altered tables or columns, migrations)
- CI workflow, release, fastlane, signing, or build-infrastructure changes
- touching secrets, credentials, `.env`, keystores
- breaking or changing a public/wire API (DTOs, server endpoints, published contracts)
- changing behavior that a convention file marks as a deliberate invariant (e.g. a CRDT merge strategy, a compliance gate). If a specialist flagged an invariant as a "bug", the finding is **misinformed — report only**, with a note; do not "fix" documented invariants and do not file issues against them.

## Step 2 — Effort estimate

Read the finding's location(s) and suggested fix; skim the actual files. Then:

| Effort | Rubric |
|---|---|
| **S** | Localized change, ≤3 files, the fix is evident from the finding itself; existing tests cover the area or one new test pins it. |
| **M** | One module, needs new/changed tests, roughly ≤150 changed lines; no design decisions — the "how" is unambiguous once you read the code. |
| **L** | Cross-module, needs a design decision between real alternatives, or you can't confidently bound the blast radius after reading the code. When unsure between M and L, it's L. |

The last sentence matters: effort estimation under uncertainty rounds **up**. "I can't tell how big this is" is itself the signal that an unattended agent shouldn't start it.

## Step 3 — Bucket assignment

| Condition | Bucket |
|---|---|
| category `feature-idea` | report only — always |
| confidence `low` | report only |
| effort L | plan + issue |
| effort S/M, confidence high/medium, category bug / convention / architecture / compose-perf / coverage | implement |

## Step 4 — Capacity cap

Before sorting, form tidy-up bundles (SKILL.md Phase 3): up to 4 low/S non-bug findings in the same module count as one entry and one slot.

Sort the **implement** bucket by severity desc, then confidence desc, then effort asc (S before M). Keep the top **free slots**, where free slots = `--max-prs` (default 10) − the open PRs labelled `autonomous-oversight` (counted in Phase 0). The rest move to **deferred** in the report. Deferred findings are prime candidates for the next run — the report says so.

The cap counts the queue, not the run, because what it protects is the user's review time: ten PRs merged since the last run leave room for ten new ones; ten still open leave room for none. A finding that has to wait for a PR in the queue (file conflict, Phase 4 step 2) is also **deferred**, with the PR number as its reason.

The full decision taxonomy a report may use is therefore: **implement**, **plan+issue**, **deferred**, **report-only** — plus the execution outcomes **rejected-by-review**, **attempted-failed**, and **not-on-base** that only real (non-dry) runs produce. A `--dry-run` report annotates every finding with one of the first four.

In Mode D (issues as the source) the same steps apply to each issue-turned-finding, with one addition to Step 1: an issue whose body leaves a product question open is **report-only** — quote the question, and don't file a new issue about it (it already is one).

## Notes for the issue-filing path

- One issue per finding. Title = finding title (English). Body = prose in the repo's language (per SKILL.md Language): the finding (description, location, severity) + the generated plan inline. Always inline, because the saved plan under `docs/oversight/plans/` is never committed, so a path to it would lead nowhere for anyone reading the issue. A plan over ~150 lines goes in a collapsed `<details>` block.
- Label `oversight`. Don't assign anyone.
- Before filing, search existing open issues (`gh issue list --label oversight --search`) for the same file/topic — a duplicate issue is noise. On a hit, add a comment with the fresh finding instead of a new issue.
