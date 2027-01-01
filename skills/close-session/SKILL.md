---
name: close-session
description: Close this session - write the wiki handoff if work changed since the last one, leave a short closing message, then archive the session. Use for "/close-session", "close this session" or "wrap up and archive". Not for a handoff alone, and not for closing other sessions.
---

# Close session

Start no other work. The next session starts from the wiki, so what matters goes in the handoff, not in the chat.

1. **Handoff.** For each tracked repo or wiki item worked on here (`wiki of <path>` names a repo's item): if anything changed or was decided
   since this session's last `wiki handoff` for it, write one now with `wiki handoff <id> "<title>"`, text on stdin. Include
   open questions, the next step, and where uncommitted or unpushed work is. If nothing changed, write none. Without the `wiki` command, or
   with `PROJECT_WIKI_OFF=1` set, skip this step and put the same points in the closing message.
2. **Check what archiving would lose.** Only these keep the session open:
   - a background command, subagent or monitor you started that is still running
   - git-ignored files someone still needs in this session's own worktree: archiving can remove a worktree that `git status` calls clean
   - unpushed work in a cloud session: its container goes away
   - a handoff that failed to write

   Open questions don't, and neither do uncommitted changes on the user's own machine: they stay where they are. Don't commit, push or stop
   anything to get past this step.
3. **Closing message.** At most five lines: what is done, what is open, whether a handoff was written and for which item, and the first
   message to paste into a new session, such as `Continue <id>: <next step>`. If step 2 found something, say what it is and stop here.
4. **Archive.** As the last thing you do, call the claude-code-remote tool `get_session` without arguments, then `archive_session` with its
   `ccr.id`. The user may have to approve it. If the tools are missing, as in Codex, OpenCode and some terminal sessions, say that the session is ready to
   close by hand. If the user refuses, leave it open and don't ask again.
