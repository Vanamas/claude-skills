---
name: autonomous-oversight
description: "Unattended find-fix-PR maintenance pass over a KMP or Android codebase: \"fix what you find and open PRs\", \"autonomous maintenance\", \"najdi a oprav co najdeš\", \"autonomní údržba\", scheduled runs. Reuses the oversight review panel, fixes small/medium findings with TDD in worktrees, verifies, safety-reviews each diff, opens one PR per finding (max 10 open); large ones become plans + issues. Never merges or touches deps/CI/secrets. Stops at a read-only report on repos whose rules forbid agent PRs before owner review. Read-only report: oversight. Interactive roadmap work: a skill such as autopilot, if you have one."
---

# autonomous-oversight

Run one unattended maintenance pass: review → triage → implement → safety-review → PR. The run ends with open pull requests, filed issues, and a report — with no user interaction in between. The user's control points are (1) starting the run and (2) merging or closing the PRs. Everything between must therefore be conservative, verified, and logged. Keep going through every phase until the report is written; do not stop to ask for confirmation.

The skill is the autonomous sibling of `oversight` and deliberately reuses its specialist panel and finding schema — one source of truth for what "a finding" is. What it adds is everything after the report.

## Hard boundaries

These are what make it safe to run unattended. They are not defaults to tune; they are the contract.

- **Never merge a PR. Never push, rebase, or commit the default branch. Never force-push anything.**
- **Never edit**: dependency versions/catalogs, CI workflows, release/fastlane config, signing, `.env`/secrets/keystores, DB schema. Findings that require any of these are routed to plan + issue, never implemented (see triage policy).
- **Never touch the user's working tree.** All edits happen in disposable `git worktree` checkouts; the directory the skill was invoked in stays byte-identical (except `docs/oversight/`, which is never staged).
- **Never ship a red PR.** A fix whose verification fails is dropped and logged, not opened "for discussion".
- **Never implement feature ideas.** Product decisions stay with the user; ideas go to the report only.
- At most `--max-prs` (default 10) of this skill's PRs **open at once** — the cap is a queue, not a per-run quota. A run only fills the slots left by PRs the user hasn't merged or closed yet (Phase 3, free slots). An unattended agent that stacks a second batch on top of an unreviewed first one has failed at prioritization; the first run of this skill did exactly that and ended at 20 PRs.
- **Never install on a physical device anything but a build variant that talks to a real server, and never uninstall the app or clear its data there** — a physical device carries the user's own data (see the implementer's device rules).

## Language

Prose follows its reader. Resolve both languages once, in Phase 0, step 9.

- **The user's language** for what only the user reads: the final chat summary and the run report. That is the language the user invoked the skill in. A scheduled or otherwise bare invocation gives no signal: use a language the user's `~/.claude/CLAUDE.md` names, else English.
- **The repo's language** for what the repo's people read: PR bodies, issue bodies, and plan files (a plan goes into an issue body). A language the repo's `CLAUDE.md` names wins. Otherwise it is the language of the prose in recent human-written PR bodies, skipping this skill's own: `gh pr list --state all --limit 10 --json body,labels`, then drop those labelled `autonomous-oversight`. No PRs → recent issue bodies. No `gh`, no history, or a mix with no clear majority → **English**.
- **Always English**, per the repo conventions: everything in the repo's engineering namespace, meaning code, code comments, test names, commit messages, branch names, and PR titles (the PR title is the conventional-commit line). The same goes for what later runs or GitHub read literally: `Closes #<n>`, label names, the `needs a decision` marker (Phase 1), and `history` keys.

The templates under `references/` are English skeletons. When the target language differs, translate their headings and prose, and keep commands, file paths, code identifiers, finding IDs, and finding titles verbatim. No later run parses a report's or PR body's headings, so translating them is safe.

## Inputs

The slash command optionally takes:

- A positional path under the repo → targeted scan of that area (Mode C).
- `--since=<sha>` → custom baseline for diff review (Mode A).
- `--rotate` → force rotation mode (Mode B) even if there are new commits.
- `--max-prs=<n>` → size of the open-PR queue (default 10); see the free slots in Phase 3.
- `--dry-run` → run review + triage, write a report describing what WOULD be implemented / filed, then stop. No worktrees, no code, no PRs, and **no state update** — a dry run must leave no trace besides its report, so a later real run reviews the same scope. Use this to build trust in the triage policy before letting it act.
- `--no-ideate` → skip the feature-ideator. It runs by default; its findings are report-only regardless. (`--ideate` is still accepted from older invocations and changes nothing.)
- `--issues` → Mode D: the work source is the repo's open GitHub issues instead of the review panel (see Phase 1). Cannot be combined with a path, `--since` or `--rotate`.

Parse with:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/parse_args.py "$ARGUMENTS"
```

If the JSON contains an `error` key, surface it and stop.

## Phase 0 — Preflight

1. `git rev-parse --show-toplevel` — must be a git repo; otherwise stop. Then resolve the **state root** — the main checkout, which is the first entry of `git worktree list --porcelain`. Every `docs/oversight/` path in this file (state, rotation, reports, raw dumps, plans) is relative to the state root, never to the invocation checkout or the review root. `docs/oversight/` is never committed, so it exists only in the main checkout: a run launched from a worktree that reads its own `docs/oversight/` finds no state, mistakes itself for a first run, and reviews `HEAD~10` instead of everything since the last audit (this has happened, and it swept up 96 commits).
   **Stop if agent PRs are forbidden here.** Read `~/.claude/CLAUDE.md`, `~/.claude/rules/*.md`, and the repo's `CLAUDE.md` and `.claude/rules/*.md`. If an instruction that applies to this repo forbids the agent opening PRs (or pushing them) before the owner has reviewed the work, such as a rule that nothing reaches a PR before the owner has reviewed it, run read-only: behave exactly as `--dry-run`, so no implementation, push, PR or issue happens and state stays untouched. The report's first line names the file and the rule. Starting this skill does not count as that review or as the owner's go-ahead.
2. Resolve the default branch: `git symbolic-ref refs/remotes/origin/HEAD --short` (fall back to `master`/`main` probe). Call it `BASE`. Run `git fetch origin` so `origin/BASE` is current. No `origin` remote at all → use the local default branch as `BASE`, skip the fetch, and wherever this file says `origin/BASE`, read the local branch.
3. **Review the fresh default branch, not the launch branch.** The skill is often launched from a stale feature branch. After the fetch, compare `HEAD` with `origin/BASE`: if they point at different commits (behind, ahead, or diverged), do **not** review the invocation checkout — create a disposable read-only worktree at `origin/BASE` (`git worktree add <scratchpad>/review-base --detach origin/BASE`) and treat it as the **review root** for everything below: scope, convention detection, the review panel, and verification baselines. Wherever this file says `HEAD`, read the review root's `HEAD`. Note in the report which branch the run was launched from and that `origin/BASE` was reviewed instead. Remove this worktree during wrap-up. If `HEAD` equals `origin/BASE`, the invocation checkout is the review root as before.
4. `gh auth status` — if it fails or there is no GitHub remote, note it: the run will still implement fixes but leave **local branches** instead of PRs, and file no issues (they go into the report instead). Degrade, don't abort.
5. The specialist panel is `${CLAUDE_SKILL_DIR}/../oversight/agents/`. Get the stack with `python3 ${CLAUDE_SKILL_DIR}/../oversight/scripts/scope.py detect-stack .` (`kmp` when any module has `commonMain`, else `android`); the matching addendum is `${CLAUDE_SKILL_DIR}/../oversight/references/stack-<stack>.md`. The finding schema is `${CLAUDE_SKILL_DIR}/../oversight/references/finding_schema.md`.
6. Detect convention files:
   ```bash
   python3 ${CLAUDE_SKILL_DIR}/../oversight/scripts/scope.py detect-conventions .
   ```
   Read them. They drive the implementer AND the safety reviewer — project invariants (sync/CRDT rules, compliance flags, localization parity, DI rules) live there.
7. Derive the **verification command set** for this repo: prefer what CLAUDE.md names (test commands, lint, architecture tests); fall back to what the CI workflow runs. You need, at minimum: a targeted test command, the lint command, and the architecture-test command if one exists. Record them — the implementer and the report both use them. Two additions the CI config won't tell you about:
   - **Every KMP target, not only the JVM.** For a multiplatform module, "tests pass" means the JVM tests ran *and* the test sources compile for every other target the module declares (`compileTestKotlin<Target>` — e.g. `IosSimulatorArm64`, `WasmJs`). Check what CI actually builds before trusting it: a job that compiles only main sources leaves a `commonTest` that breaks on iOS or wasm invisible until someone runs it there. On the iOS side, running `iosSimulatorArm64Test` beats compiling when a simulator is available.
   - **`--rerun-tasks` on any gate whose result you report.** The Gradle build cache replays an old green result for inputs it thinks are unchanged, and stale `build/test-results` XML inflates test counts, so a number read without a rerun isn't evidence.
8. **Count the open-PR queue**: `gh pr list --state open --label autonomous-oversight --json number,headRefName,files`. Keep the list — Phase 3 derives the free slots from it and Phase 4 uses its file lists to spot conflicts. No `gh` → the queue is unknown; treat it as empty and say so in the report's degradations.
9. **Resolve the languages** per the Language section: the user's for chat and the report, the repo's for PR bodies, issue bodies and plans. Read the PR and issue bodies for their language only.

## Phase 1 — Scope and state

State lives in `docs/oversight/autonomous-state.json` — deliberately separate from oversight's `state.json` so the two skills can run side by side without stealing each other's diff baseline or rotation pointer. Manage it with the shared helper:

```bash
python3 ${CLAUDE_SKILL_DIR}/../oversight/scripts/state.py load docs/oversight/autonomous-state.json
```

(Run it against `<state root>/docs/oversight/autonomous-state.json` — see Phase 0, step 1.) Before trusting `last_reviewed_sha`, check that it is an ancestor of the review root's `HEAD` (`git merge-base --is-ancestor`); if it isn't (history rewritten, state copied from elsewhere), treat the state as missing and say so in the report.

Mode resolution (same semantics as oversight, plus Mode D):

```
if args.issues              → Mode D (open issues are the source; see below)
elif args.area              → Mode C (targeted; state untouched)
elif args.since             → Mode A from that SHA
elif state is null          → first run: Mode A from HEAD~10, or the root
                              commit when history is shorter (say so in the report)
elif args.rotate            → Mode B
elif new commits since last → Mode A
else                        → Mode B
```

First runs get no interview — this skill's promise is "just run it". `HEAD~10` is a sane unattended default; the report states the assumption so the user can rerun with `--since`.

For Mode A capture the diff and changed-file list; for Mode B parse `<state root>/docs/oversight/rotation.md`; if it is missing, generate it from `python3 ${CLAUDE_SKILL_DIR}/../oversight/scripts/scope.py default-rotation <review root>` (one area per Gradle module) and `${CLAUDE_SKILL_DIR}/../oversight/references/rotation_default_template.md`; for Mode C validate the path exists in the repo. Also pick 2–3 neighboring files for the convention-keeper, as oversight does.

**Mode D — issues as the source.** No review panel runs (the feature-ideator neither). Instead: `gh issue list --state open --json number,title,body,labels,comments --limit 100`, then drop every issue that already has an open PR referencing it (`gh pr list --search "<number>"`) and every issue labelled `oversight` whose last comment is this skill's own note starting with the literal text `needs a decision`, with no human reply since. That marker stays English in every repo language, so this filter keeps recognising it. Turn each remaining issue into a finding in the shared schema: `category` from the issue's nature, `location` from the files you find while reading the code it names, and the issue number kept in a `source_issue` field. An issue body that asks an open product question ("should it…?", "decide between…") is a **decision**, not a spec — it goes to report-only with that question quoted, however small the code change looks. Mode D needs `gh`; without it, stop with that reason. State: Mode D does not touch `last_reviewed_sha` or the rotation pointer (it reviewed no diff), but it appends a history entry.

**The `history` entries** are free-form enough to record what actually happened, but a later run reads these keys, so use them when they apply: `run` (run id), `mode` (`A`/`B`/`C`/`D`), `base_start` / `base_end` (the `origin/BASE` SHA at start and end — they differ when the user merges mid-run), `prs_opened`, `prs_merged_during_run`, `issues_filed`, `issues_commented`, `baseline_tests` (the green-gate count from Phase 4, step 0), and a one-sentence `note` in the user's language.

## Phase 2 — Review panel

Dispatch the four specialists — bug-hunter, convention-keeper, architecture-reviewer, compose-and-coverage — **in one message, in parallel**, `subagent_type: "general-purpose"`, each prompt being the agent file and the part of the stack addendum for that agent verbatim — or an instruction to `cat` those and the finding schema as its first action, which saves the orchestrator's context — plus the same per-run context block oversight uses (mode, repo root, scope, convention files, neighbors, inline diff for Mode A). A Mode A diff too large to inline (roughly >100 KB) goes in as a per-module map of changed files with the instruction to pull hunks via `git diff <since>..HEAD -- <path>`; say in the report that no one walked the diff commit by commit. Dispatch the **feature-ideator** in the same message unless `--no-ideate`. Do **not** use oversight's `--ideate` "aim for 4–8 ideas" instruction — this is a routine run, so the ideator's normal "few, well-anchored ideas" calibration applies. Append instead the product backlog it must not re-propose: the paths of the roadmap/product documents the repo keeps (e.g. `docs/PRODUCT_ROADMAP.md`) and the titles of all open issues (`gh issue list --state open --json number,title --limit 200`), with the instruction *"An idea that one of these already covers is not a finding — skip it. If yours extends one, say which issue number in the description."* An ideator that runs on every pass and ignores the backlog turns the report into a wall of ideas the user has already triaged.

Each returns YAML per the shared finding schema. Malformed YAML → dump raw output to `docs/oversight/reports/<run_id>.raw.<agent>.txt`, continue with the rest, and note the failure in the report.

Merge exactly as oversight does: validate (drop findings with missing fields or nonexistent files), dedupe by `file:lines` (keep higher severity), sort by severity, renumber F1, F2, …

## Phase 3 — Triage

Read `references/triage_policy.md` and classify every finding. Summary of the policy (the reference file is authoritative):

- Estimate **effort**: S / M / L per the rubric there.
- **Ideator findings that are really defects.** A feature-idea whose evidence is a verifiable defect (the code contradicts itself, a user is told something false) — once you've confirmed it in the code yourself — is re-categorized as `bug` and goes through triage like any other bug. Unverified, it stays an idea.
- **Implement**: effort S or M, confidence high or medium, category bug / convention / architecture / compose-perf / coverage — and none of the hard-boundary triggers (deps, schema, CI, secrets, public API breaks).
- **Plan + issue**: effort L, or any hard-boundary trigger regardless of size. Write a plan (goal, files, test-first steps, verification), save it as `docs/oversight/plans/YYYY-MM-DD-<slug>.md`, then `gh issue create` with the finding + the full plan in the body and label `oversight` (create the label once if missing). The body carries the whole plan because `docs/oversight/` is never committed: the saved file is the user's local copy, and nobody reading the issue can reach it. Don't save it to a plans folder the repo keeps elsewhere, since that would dirty the working tree this skill promises not to touch. No gh → plan only, noted in report.
- **Report only**: feature-idea (always), confidence low, or anything past the free slots (highest severity wins them; the rest are logged as *deferred*, not silently dropped).
- **Tidy-up bundles**: up to 4 findings that are all severity low, effort S, category convention/architecture/coverage, and in the same Gradle module go into **one** branch and PR (one commit per finding, PR title `chore(<module>): …tidy-up`), and take **one** slot. Bugs never bundle, and neither does anything the safety reviewer would have to judge separately — if one bundled fix is rejected, the whole bundle is.
- **Free slots** = `--max-prs` − the open-PR queue counted in Phase 0. Zero or less → implement nothing this run: every implement-bucket finding becomes *deferred*, the report opens with "the PR queue is full (n open PRs)", and plan+issue work still proceeds, since issues don't add to the review burden the cap protects.

If `--dry-run`: write the report now — each finding annotated with the decision it *would* get, using the full taxonomy (implement / plan+issue / deferred / report-only) — do **not** touch `autonomous-state.json`, and stop.

## Phase 4 — Implement (one finding at a time)

Work sequentially — parallel Gradle builds thrash the daemon and interleave failures into noise.

0. **Baseline gate, once, before the first finding.** Run the whole verification command set with `--rerun-tasks` on untouched `origin/BASE` (the review root works, if it sits there) and record the test count. Red → stop the implement phase entirely: you could not tell your breakage from pre-existing breakage. Every implement-bucket finding becomes report-only, and the report's first line says the base is red and which task failed. Green → the count goes into the report and the state history, so the user can check that the run's PRs add tests rather than lose them.

For each finding picked for implementation:

1. **Re-check the base before each finding.** `git fetch origin`; if `origin/BASE` moved since the run started (the user merges while it runs — in one run three PRs landed two minutes after start), check the finding against the new base: the flagged code may be gone (→ `not-on-base`) or a freshly merged PR may already fix it (→ `not-applicable`). Branches for the remaining findings are cut from the new base.
2. **Check for file conflicts with the queue and with this run.** If the fix touches files that an open PR in the queue (Phase 0) or a branch already made this run also touches:
   - *same hunks or a few lines apart* → **stack**: cut the branch from that PR's branch instead of `origin/BASE`, open the PR against that branch, and say so in the PR body and in the report's merge order. Stack at most one level deep — a chain of three waits on two merges before the user can even review the third.
   - *already a stacked PR there, or the other PR is from an earlier run* → **defer** with the reason "waiting on #n". A PR stacked on a branch the user hasn't looked at yet makes them review someone else's diff first.
   - *different parts of the same file* → normal branch from `origin/BASE`; name the expected conflict in the merge guidance.

   Stacking gotcha: GitHub retargets a stacked PR to the base branch when its parent merges, but only if the parent's branch still exists at that moment. Create the stacked PR right after pushing, before anything can merge and delete the parent branch.
3. **Create an isolated worktree** from the base picked in step 2:
   ```bash
   git worktree add <scratchpad>/wt-<slug> -b oversight/<YYYY-MM-DD>-<slug> origin/BASE   # or the parent PR's branch when stacking
   ```
4. **Dispatch the implementer subagent** — prompt = `agents/implementer.md` verbatim + the finding, the worktree path, the convention files, the verification command set, and the neighboring files. The implementer works TDD, runs the verification ladder (unit and every KMP target → Compose UI test → Maestro on a simulator/emulator, each level only where it applies — the agent file defines when), and commits with a conventional-commit message. **No AI co-author trailers on commits.**
5. **Read the implementer's result.** It returns a structured summary: files changed, tests added, verification commands actually run with outcomes, and any UI-verification skip reasons. If it reports failure (couldn't fix, couldn't get green after two attempts, base was already broken), remove the worktree and branch, log as `attempted-failed` with its reason, and move on. Two attempts is the budget — an unattended agent grinding on one stubborn fix burns the run.

## Phase 5 — Adversarial safety review (veto gate)

This is the run's substitute for the user's eyes. For each successfully implemented finding, dispatch a **fresh** subagent — never the implementer, a reviewer that shares no context with it — with `agents/safety-reviewer.md` verbatim plus: the finding, the full diff (`git diff origin/BASE...HEAD` in the worktree), the convention files, and the verification evidence.

The reviewer returns a verdict:

- **approve** → proceed to PR.
- **revise** (with concrete remarks) → send the remarks back to the implementer for **one** revision round in the same worktree, then re-review. A second `revise` counts as reject.
- **reject** → remove the worktree, delete the branch, log the finding as `rejected-by-review` with the reviewer's reasoning in the report. A rejected fix is dropped, not argued with — the veto is the point.

## Phase 6 — Pull requests

For each approved finding:

1. Push the branch: `git push -u origin oversight/<date>-<slug>`.
2. `gh pr create` against `BASE` (or the parent PR's branch when stacked — Phase 4, step 2), body per `references/pr_template.md` — it includes the finding, what changed and why, the verification evidence (real commands, real outcomes), the safety-review verdict, and a short review checklist for the human. Title = the commit's conventional-commit line. Add label `autonomous-oversight` (create once if missing). In Mode D, put `Closes #<source_issue>` on the body's first line so the merge closes the issue.
3. Remove the worktree (`git worktree remove`); the branch lives on the remote now.

No gh / no remote → keep the local branch, list it in the report under "local branches awaiting push".

## Phase 7 — Report, state, wrap-up

Write `docs/oversight/reports/YYYY-MM-DD-HHMM-autonomous.md` from `references/report_template.md` (in the user's language — see Language): PRs opened (links), issues filed (links), plans written, and — just as important — everything that did **not** ship: deferred, rejected-by-review (with reasons), attempted-failed, not-on-base, report-only. The negative space is what lets the user audit the skill's judgment. Two more things the report must carry:

- **Environmental degradations**, stated explicitly: no remote → local branches, `gh` unauthenticated → no issues, first-run baseline assumption, emulator unavailable → E2E skipped. The user must see what the run *couldn't* do, not infer it.
- **Merge guidance when >1 branch shipped**: since all branches share the same base, note the suggested merge order and any expected cross-branch conflicts (touching the same files) so the user isn't ambushed at merge time.

Update state under the state root (never on `--dry-run`): Mode A → `last_reviewed_sha = HEAD` of the reviewed checkout; Mode B → advance `rotation_pointer`; Mode C → untouched; Mode D → neither pointer moves. Modes A, B and D append a `history` entry (keys in Phase 1). The report itself stays uncommitted, like everything under `docs/oversight/`.

Final message to the user (in the user's language): PR links, issue links, one-line list of rejects/failures with reasons, report path. Remind them: nothing was merged; the PRs are theirs to judge.

## Failure handling

- **Base already red**: caught by the baseline gate (Phase 4, step 0) before any finding is touched. If a later finding's verification fails in a task the fix didn't touch and the base moved in between, re-run the gate on the new base before blaming the fix.
- Subagent returns garbage → raw-dump + continue (Phase 2) or drop the finding (Phases 4–5). Never let one agent's failure kill the run.
- `git`/`gh` errors mid-phase → finish what can be finished, report what couldn't. Partial success with an honest report beats a clean abort.
- Always `git worktree prune` leftovers at the end, even after errors.

## What this skill does NOT do

- Merge, approve, or comment on existing PRs.
- Re-review or modify PRs from previous runs (each run is independent; stale open PRs are the user's queue — they only shrink this run's free slots, and the report lists them).
- Run across multiple repos.
- Maintain a roadmap/wiki (out of scope here; a roadmap skill such as `autopilot`, if you have one, covers that).
- Ask the user anything mid-run. If a decision can't be made safely inside these rules, the safe answer is "route to plan + issue" or "report only".
