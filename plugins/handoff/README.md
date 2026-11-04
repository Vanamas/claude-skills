# handoff

Writes the prompt that carries a session's work into the next one, when context runs out or you stop for
the day.

Handoffs written from memory tend to overstate what's finished. This skill collects state from git and
your forge instead, and splits "done" into what has evidence and what is only claimed, so the next
session doesn't build on an assumption.

## What it does

1. **Collects hard state:** branch, uncommitted changes, commits, PRs and their checks.
2. **Separates evidence from claims:** what was seen working, and what was merely reported as done.
3. **Writes the prompt** from a fixed template: where the work is, the first thing to do, what is done
   and verified, what is unverified or unfinished, next steps, prohibitions and traps.
4. **Hands it over without copy-paste.** In the Claude desktop app it can start the new session directly
   or offer it as a card. In a terminal it goes to the clipboard, with a command that starts the session.

A copy always goes to `~/.claude/handoffs/<repo>/`.

## Modes

- **Normal:** `/handoff:handoff` writes a handoff where the next session asks before it decides.
- **Autonomous:** `/handoff:handoff auto` adds guard rails, so the next session can keep going within
  them. It never authorises itself: it ends with the sentence you send to switch the mode on.

You can also just ask in your own words, for example "write a handoff" or "continue in a new session".

## Requires

git. A forge CLI such as `gh` adds PR and CI state; without one, the handoff covers local state only.
