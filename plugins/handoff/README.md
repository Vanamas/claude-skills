# handoff

Writes the prompt that carries a session's work into the next one. It collects state from git and
your forge instead of trusting recall, and splits "done" into what has evidence and what is only
claimed.

- **Normal:** `/handoff:handoff` writes a handoff where the next session asks before it decides.
- **Autonomous:** `/handoff:handoff auto` adds guard rails. It never authorises itself: it ends with
  the sentence you send to switch the mode on.

A copy always goes to `~/.claude/handoffs/<repo>/`. In the Claude desktop app the handoff can start a
new session directly; in a terminal it goes to the clipboard, with a command that starts the session.
