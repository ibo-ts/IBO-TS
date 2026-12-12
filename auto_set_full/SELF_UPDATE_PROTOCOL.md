# SELF-UPDATE PROTOCOL

This folder is only useful if it stays true. Every AI agent that does any
work on IBO-TS — regardless of which model, which tool, which session —
follows this after finishing a task and before telling the human it's
done:

1. **CHANGELOG.md**: add a new dated entry at the top (newest first).
   Plain language, what changed and why, not a diff dump.
2. **KNOWN_ISSUES.md**: check off anything you just fixed (leave a short
   note), and add anything new you noticed but didn't fix — even a small
   thing. If you were specifically told "don't forget to debug X" and
   didn't get to it, it goes here, not just in your own memory.
3. **SKILLS_AND_TOOLS.md**: update if you added/changed a script,
   build step, MCP connector, or discovered a new platform-specific
   quirk worth recording.
4. **RULES.md**: do NOT casually edit this one. It only changes when the
   human explicitly approves a new standing rule (brand, security,
   domain policy, communication style). You may propose an addition in
   your reply to the human; don't self-approve it into the file.
5. **ROLES.md**: same as RULES.md — stable, human-approved changes only.

## What "keep yourself updated with the latest commits" means in practice
At the start of a new session (triggered by `autorun.md`), and again
before you report any multi-step task as finished, actually look:
`git log` for commits since your last known state, and skim what changed
in files relevant to your current task. Don't rely on this folder alone
as if it were a complete diff — it's a summary for orientation, not a
substitute for reading the real repo state.

## Style continuity
Keep writing in the same tone/structure these files already use (plain
language, dated changelog entries, checkbox-style known issues). Don't
restructure these files into a different format just because a newer
model has a different default style — consistency here matters more than
any one agent's personal preference.
