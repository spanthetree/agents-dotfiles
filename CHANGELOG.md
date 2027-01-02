# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions: [SemVer](https://semver.org/), tagged `vX.Y.Z`.

## Unreleased

- Claude Code starts every session with Remote Control on (`remoteControlAtStartup`). A machine that has it set to
  `false` in `~/.claude/settings.json` keeps it off.
- Claude Code keeps session transcripts for ten years (`cleanupPeriodDays: 3650`) instead of deleting them after 30 days.
  A machine that already sets a value in `~/.claude/settings.json` keeps it.
- **Layers.** Skills, MCP servers, plugins and rules now merge by name from this repo, then `agents/` in a private repo
  named in `~/.config/agents-dotfiles/layer`, then `~/.config/agents-dotfiles/`. Later wins, `skip:` goes without one,
  and `install.sh --check` prints what each layer changed. See [layers](docs/install.md#layers).
- **Files in `~/.config/agents-dotfiles/` add to the repo's instead of replacing them.** The first run moves a machine
  over once and it keeps what it has: what its files left out goes into `skip:`, and an installed skill the repo no
  longer lists moves to `~/.config/agents-dotfiles/skills/`. `install.sh --check` lists it first.
- `agents/house.md` is split into `rules/`, one file per topic, and is no longer linked in `~/.agents/rules/`.
- House rules: a correction that comes up twice becomes a lint rule, type or test before it becomes prose.
- Rules: before designing something new, look for an existing project to adopt, extend or borrow from, and wait for the
  user's choice.
- Rules: a pull request to a public repo carries no work details, and its description serves as the handoff.
- `--uninstall` no longer leaves a dead link in a client's skills folder for a skill it removes.
- `install.sh` now follows `skills.yaml` and `mcp.yaml` both ways. A skill or MCP server taken out is removed from all
  three clients, and a moved skill pin or changed server arguments reach a machine that already has them. Skills you
  edited or added yourself are kept.
- `find-skills` left the shared list: it installs skills unpinned and outside the catalogs.
- New skill, `repo-sweep`: lists uncommitted, unpushed and leftover work across every git repo and worktree on the
  machine, and changes nothing until you approve. The first skill kept in this repo (`skills/`).
- New skill, `start-coordinator`: names the session `coordinator-YYYYMMDD`, reads this machine's project wikis and open
  sessions in Claude Code, Codex and OpenCode, and shows at most three things that need you and what looks safe to close.
  It changes nothing.
- New skill, `herdr-teleport`: moves a Claude Code Remote Control session into a Herdr tab on the same machine. It archives the
  session, then reopens the same conversation with its title and Remote Control on, and keeps the session's worktree.
- House rules: how to overwrite and delete files under zsh's `noclobber` and the `-i` aliases for `cp`, `mv` and `rm`.
- House rules: caveman is no longer inlined; its skill stays installed for use on request. Exact quoting and full
  sentences for warnings, irreversible actions and questions stay as plain rules. i-have-adhd now covers only replies
  to the user, not docs or product text.
- `install.sh --audit`: reports where Claude Code, Codex and OpenCode no longer get the same rules, skills, MCP servers
  or wiki hooks (exit 1), and what is local to this machine. Read-only.
- House rules: start and hand off with project-wiki's `wiki context` and `wiki handoff`, and skip the rules files a client
  has already loaded.
- Codex: with project-wiki's `wiki` installed, `~/.codex/hooks.json` also gets `wiki hook prompt`, `stop` and
  `session-end`, so Codex sessions get prompt routing, idle handoffs and the session-end backstop like Claude Code.
- New skill, `close-session`: writes the wiki handoff if work changed since the last one, leaves a closing message and
  archives the session. See [closing a session](docs/agents.md#closing-a-session).
- House rules: agents create new Git worktrees in a unique directory under `/tmp`, out of project discovery.
- Skills download in one request each instead of one per file, and a failed download is tried again. With a slow DNS
  server the install ran into its 180-second limit.

## [1.0.0] - 2026-12-19

Split out of [dotfiles](https://github.com/spanthetree/dotfiles) 8.7.1, with its history.

### Added

- `install.sh`: installs on its own, on any Linux or WSL (`--check`, `--uninstall`, `--no-deps`). It fetches the
  skills and runs `mcp.yaml`'s recipes itself (`agents/mcp.py`), which dotfiles' package manager did before. A file
  a link replaces is kept in `~/.local/state/agents-dotfiles/backup/` and put back by `--uninstall`.

### Changed

- Per-machine catalogs moved from `~/.config/dotfiles/` to `~/.config/agents-dotfiles/`, the rollback history from
  `~/.local/state/dotfiles/` to `~/.local/state/agents-dotfiles/`, fetched skills and MCP packages to
  `~/.local/share/agents-dotfiles/`. `install.sh` moves the old ones once, so `--uninstall` still undoes what
  dotfiles did. The managed block in `AGENTS.md` keeps its `<!-- dotfiles:agents -->` markers.
- Without project-wiki's `agent-wiki`, Codex gets no wiki hook and OpenCode no wiki plugin. The Happier drop-in is
  linked only where `happier` is installed.

[1.0.0]: https://github.com/spanthetree/agents-dotfiles/releases/tag/v1.0.0
