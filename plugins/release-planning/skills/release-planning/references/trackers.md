# Tracker adapters

Detect in this order; the first hit wins.

1. **CLAUDE.md / rules name the tracker** ("new tickets are GitHub issues on
   X/Y", "Linear team Z", "Jira project PROJ"). Trust this over the remote — repos
   migrate trackers gradually and the remote says nothing about it.
2. **Remote host.** `git remote get-url origin`: `github.com` → GitHub; a
   self-hosted Gitea/Forgejo host with `mcp__gitea__*` tools available → Gitea.
3. **MCP tools available** for Jira (`searchJiraIssuesUsingJql`) or Linear
   (`list_issues`) *and* the project key is findable in commit messages
   (`git log --oneline -200 | grep -oE '[A-Z]+-[0-9]+' | sort | uniq -c`).
4. **Fallback: files.** `docs/release-<version>/tickets/NN-<slug>.md` in the repo,
   plus `docs/release-<version>/TRACKING.md`. The autonomous run then reads tickets
   from files and records progress in them; say so in the runbook.

If two trackers are live (e.g. Jira for old work, GitHub for new), plan only in
the one new tickets go to, and mention in-flight items from the other in the
tracking ticket.

## GitHub (`gh`)

```bash
# read — bodies and comments in one go, to scratch
gh issue list --state open --limit 200 --json number,title,labels,milestone,assignees,body,updatedAt > "$S/open.json"
gh issue view <n> --comments                        # when comments matter
gh pr list --state merged --search "merged:>=<last-release-date>" --limit 100 --json number,title,mergedAt,closingIssuesReferences
gh issue list --state closed --search "closed:>=<date>" --limit 100 --json number,title
gh pr list --state open --json number,title,headRefName,baseRefName,files
gh api repos/{owner}/{repo}/milestones?state=all

# write (after the Phase 6 confirmation)
gh api repos/{owner}/{repo}/milestones -f title="<version>" -f description="<theme>"
gh label create auto-ok --color 0E8A16 --description "Brief complete, the autonomous run may implement it" 2>/dev/null || true
gh label create needs-decision --color D93F0B --description "Decision missing; the run prepares options, not code" 2>/dev/null || true
gh label create epic --color 5319E7 --description "Breaks down into a spec, not code" 2>/dev/null || true
python3 <this skill's directory>/scripts/file_tickets.py "$S/tickets" --repo owner/name --milestone "<version>" --dry-run
gh issue edit <n> --milestone "<version>" --add-label auto-ok
gh issue comment <n> --body-file "$S/tickets/<KEY>.md.body"
```

Only create shape labels the repo doesn't already have an equivalent for —
an earlier repo used `autonomy:auto` / `autonomy:human-at-end`; reuse existing
vocabulary and write the mapping into the runbook.

Gotcha: `Closes #N` in a PR whose base is **not** the default branch does not
close the issue on merge (stacked PRs). The tracking ticket's merge-order section
should say "after merging the stacked PR, close #N by hand", and the runbook too.

## Gitea (`mcp__gitea__*`)

Read: `list_issues` (state open, paginate), `issue_read` for comments,
`list_pull_requests`, `milestone_read`. Write: `milestone_write`, `label_write`,
`issue_write` (create / edit / comment). Gitea parses `Closes #N` like GitHub.
There is no `file_tickets.py` path — create in dependency order by hand and keep a
`KEY → #N` map in scratch, then substitute before each create.

## Jira (Atlassian MCP)

Read: `searchJiraIssuesUsingJql` (`project = X AND statusCategory != Done`),
`getJiraIssue`. Write: `createJiraIssue`, `editJiraIssue` (fixVersion = the
release), `createIssueLink` for dependencies ("blocks"), `addCommentToJiraIssue`.
Use a fixVersion instead of a milestone. Jira bodies are ADF/markdown via the
tool — keep the template's headings. The PR ↔ ticket link is the key in the branch
name and PR title (`PROJ-123`), not `Closes`.

## Linear

`list_issues` / `save_issue` (with `projectMilestone` or a cycle), relations via
`save_issue` `blockedBy`. Keys in branch names link PRs.

## Files (fallback)

One markdown file per ticket with the template's front matter kept (the run
parses it), a `TRACKING.md` with the tracking-ticket content, and a `STATUS`
line the run updates in each file (`STATUS: open | pr #N | blocked: <why>`). No
milestone needed: the directory is the milestone.
