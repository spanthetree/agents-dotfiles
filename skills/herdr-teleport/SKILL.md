---
name: herdr-teleport
description: Move this Claude Code Remote Control session into a Herdr tab on the same machine - archive it, then reopen the same conversation there with its title and Remote Control on. Claude Code only, and only when the user types "/herdr-teleport". Not for sessions already in a terminal, cloud sessions, Codex or OpenCode.
disable-model-invocation: true
---

# Herdr teleport

It moves the session it runs in, and ends that session on the way. Everything said so far comes along.

1. Stop and say why if a background command, subagent or monitor you started is still running: archiving ends it. Uncommitted
   changes and unpushed commits are fine, they stay where they are.
2. Call the claude-code-remote tool `get_session` without arguments. Note `ccr.id` and `ccr.title`. If the tool is missing, stop and
   say that this session most likely runs in a terminal already, so there is nothing to move.
3. Run this with the title in single quotes (write a `'` in it as `'\''`):

   ```sh
   python3 -I ~/.agents/skills/herdr-teleport/scripts/teleport.py '<title>'
   ```

   If it fails, give the user its message and stop. Nothing has changed.
4. Its `archive:` line must show the same ID as `ccr.id`. If not, stop and don't archive: the helper gives up once your turn ends.
5. Tell the user, before the next call: approve "Archive session" when Claude asks. The conversation then reopens in Herdr in a few
   seconds, as a new entry with the same title in the Claude app. Give the `by hand:` command, in case it doesn't.
6. As the last thing you do, call `archive_session` with that ID. The session ends there. If the user refuses, say so: nothing moves.

If you read this in a session that came through the move, it worked. The archive call may look interrupted. Don't run any of it again:
say in one line that the conversation is now in Herdr.
