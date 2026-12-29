## Parallel work and approvals

Run git status before editing. If someone else has changes, ask the user or use a separate
git worktree on your own branch. Create new worktrees in a unique directory under /tmp
(use `mktemp -d /tmp/agent.XXXXXXXX` and put the checkout inside it). Record the path in
the handoff if work remains. Never commit, push, stash or reset someone else's changes.
Commit or push only on explicit request. Keep native permission and sandbox checks active.
Do not switch accounts to bypass a denial. Coordinate with parallel writers before changing
a shared wiki page.
