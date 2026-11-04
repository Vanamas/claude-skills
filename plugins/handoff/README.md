# handoff

Writes the prompt that carries a session's work into the next one, when context runs out or you stop for the day. The next session
has none of this conversation and can't ask a follow-up question, so the prompt has to stand on its own.

A handoff written from memory at the end of a long session comes from the part of the context most likely to have been summarised away.
That leads to two expensive failures, which this skill is built to prevent:

- **Confident wrongness:** "all green" when a gate never ran, and the next session builds on it.
- **Repeated debugging:** a dead end already mapped gets walked again, because nobody wrote it down.

## How it works

1. **Collects hard state before writing anything:** branch, recent commits, every uncommitted file, how far ahead of the base, open PRs
   and tickets, background tasks. If something external is blocking the work, it probes it and records the result.
2. **Splits "done" in two.** An item counts as verified only with evidence next to it: a count, an exit code, an HTTP status, or a named
   observation. "Should work" and "all green" aren't accepted. It also checks that an aggregate gate really included what its name implies,
   and ran rather than reporting `UP-TO-DATE`.
3. **Writes the prompt** in 40 to 70 lines, in your language, without secrets.
4. **Hands it over** through the first channel available:

   | Where | How |
   |---|---|
   | Claude desktop app | Starts the new session directly, or offers it as a one-click card |
   | Terminal | Puts it on the clipboard and gives you one command that starts the session |
   | Staying in this folder | `/clear`, then paste it, for example with a running emulator or uncommitted work you want to keep |

A copy always goes to `~/.claude/handoffs/<repo>/`, outside every repo and worktree, so it's never committed and survives cleanup.

Before handing over, the skill rereads the prompt as someone who wasn't there: do I know what to do first, is every "done" backed by something
I could re-run, and would following only this text break anything?

## What a handoff looks like

Invented example, shortened:

```markdown
## Offline sync: retry queue done, UI not started

**Where it is:** branch `feat/sync-retry`, HEAD `a1b2c3d`, 3 commits ahead of `main` (`d4e5f6a`).

**Start with this:** run the iOS tests, they haven't run since the last commit.

### Done / verified
- Retry queue: `SyncQueueTest` 14/14 on the JVM target
- Backoff: seen in the log, 3 retries at 1 s, 2 s and 4 s

### Unverified
- iOS target: compiled, tests never run

### In progress, uncommitted
- `SyncScreen.kt`: banner added, not wired to state

### Next
1. Wire the banner to `SyncState`.

### Traps
- The 401 in the log isn't auth: the dev clock is off, and the token only looks expired.
```

Sections the session didn't produce are left out. **Prohibitions** record what must not be done and why; **Traps** name a false signal and its
real cause.

## Modes

| | Normal | Autonomous (`auto`) |
|---|---|---|
| At a fork | Asks you | Picks a sensible default, records it, moves on |
| May do unprompted | Nothing beyond the usual | Commit, push, open a PR |
| Must never | | Merge, deploy, touch production |
| Stops when | At every fork | It reaches something irreversible, or fails twice on the same thing |

A handoff can't authorise itself. A prompt written by an earlier session isn't your instruction, so an autonomous handoff only describes the guard
rails and ends with the sentence you send to switch them on. Until you send it, the next session behaves normally. If you name different permissions,
those go in instead.

## Use

Run `/handoff:handoff` or `/handoff:handoff auto`. You can also just ask: "write a handoff", "continue in a new session", or "we're running out of
context".

In a linked worktree the new session gets its own fresh worktree, so uncommitted work blocks the move. The skill asks whether to make a WIP commit or stay in
the folder, and never commits on its own.

## Requires

git. `gh` or an MCP tool for your forge adds PRs and tickets; without one, the handoff covers local state only.
