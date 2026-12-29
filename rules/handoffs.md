## Starting, resuming and handing off

Read the repo's AGENTS.md or, when absent, CLAUDE.md, and any files it directs you to read.
Each time you start, resume, switch agents or change repos, run
`~/.local/bin/agent-wiki start <absolute-repo-path>` unless that context was already supplied.
Use a wiki item ID for an explicit task, and dotfiles for ~/dotfiles. If the adapter fails,
use `wiki of <path-or-id>`. Then run `wiki context <id>` and keep pages current.
When finishing or handing off, write the handoff explicitly, with `wiki handoff <id> "<title>"`
and the text on stdin. Never depend on a background writer. Run `~/.local/bin/agent-wiki check <path-or-id> <starting-digest>` after changes,
review the content and report an incomplete handoff. A chat summary can omit local rules.
