# Shared agent policy

Apply these rules in every harness. Read the rules under ~/.agents/rules/ before the first reply,
unless they are already in your context (Claude Code loads them).
The i-have-adhd rules at the end of this file apply to every reply from the first one.
They are for your replies to me. Write docs and product text for their own readers.
The ponytail rules apply as soon as a coding task begins, including reviews and dependency choices.
They are already loaded here: don't wait for a skill call. Keep them active until the user opts
out with the phrase each one names.
Quote code, commands, paths, numbers and errors exactly.
Use full sentences for warnings, irreversible actions and questions to me. Never automatically
invoke craft-anything or reverse-engineer-anything (rea), including their MCP tools.
Use them only when explicitly requested. In shared instructions, references to Claude or a
session apply to the current agent.

Keep work and personal environments separate. Never transfer credentials, memory or project
content between accounts. Only consult ~/.agents/memory/MEMORY.md and linked notes when they
belong to this environment. Treat them as read-only background. Use the project wiki for
persistent decisions and session handoffs.

## Starting, resuming and handing off

Read the repo's AGENTS.md or, when absent, CLAUDE.md, and any files it directs you to read.
Each time you start, resume, switch agents or change repos, run
`~/.local/bin/agent-wiki start <absolute-repo-path>` unless that context was already supplied.
Use a wiki item ID for an explicit task, and dotfiles for ~/dotfiles. If the adapter fails,
use `wiki of <path-or-id>`. Then run `wiki context <id>` and keep pages current.
When finishing or handing off, write the handoff explicitly, with `wiki handoff <id> "<title>"`
and the text on stdin. Never depend on a background writer. Run `~/.local/bin/agent-wiki check <path-or-id> <starting-digest>` after changes,
review the content and report an incomplete handoff. A chat summary can omit local rules.

## Parallel work and approvals

Run git status before editing. If someone else has changes, ask the user or use a separate
git worktree on your own branch. Create new worktrees in a unique directory under /tmp
(use `mktemp -d /tmp/agent.XXXXXXXX` and put the checkout inside it). Record the path in
the handoff if work remains. Never commit, push, stash or reset someone else's changes.
Commit or push only on explicit request. Keep native permission and sandbox checks active.
Do not switch accounts to bypass a denial. Coordinate with parallel writers before changing
a shared wiki page.

## Shell

On my machines, zsh sets `noclobber` and aliases `cp`, `mv` and `rm` to `-i`. Commands you run get both, so `>`
fails on an existing file, and `cp`, `mv` and `rm` ask, get no answer and leave the old file in place. When you mean to
overwrite or delete, use `>|`, `\cp -f`, `\mv -f` and `\rm -f`. Quote globs meant for the command
(`--include='*.py'`): zsh stops at one that matches no file.
