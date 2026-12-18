# Install

Linux or WSL, as your own user (it asks for `sudo` only to install missing apt packages). Needs `git` and a
system Python 3.11 or newer with PyYAML. Close the agent clients while it runs, so they don't rewrite their
settings at the same time.

## On its own

```sh
ghq get spanthetree/agents-dotfiles
"$(ghq root)/github.com/spanthetree/agents-dotfiles/install.sh"
```

Without [ghq](https://github.com/x-motemen/ghq), clone it anywhere and run `install.sh` from there. Re-run it after
a `git pull` or a catalog change: it changes only what's out of date. Install the CLIs themselves (Claude Code,
Codex, OpenCode) separately; dotfiles does.

| Option | Does |
|---|---|
| (none) | apt `git python3-yaml` if missing, fetches the pinned skills, runs the MCP recipes, links the files ([layout](layout.md)), and merges the rules, skills, servers and plugins into each client |
| `--check` | reports what's missing or out of date, changes nothing; exit 1 if anything is |
| `--uninstall` | puts back every file it changed (see [rollback](agents.md#migration-and-rollback)) and removes what it installed |
| `--no-deps` | skips apt, for a caller that installs them itself |

Start fresh sessions afterwards. Review the user SessionStart hook with `/hooks` in Codex. The installer never grants
hook trust, signs in, buys credits or pairs a device.

## Through dotfiles

[dotfiles](https://github.com/spanthetree/dotfiles) installs it as one entry in its `packages.yaml`, after
project-wiki: `install.cmd` clones this repo and runs `install.sh`, and `install.cmd --uninstall` runs
`install.sh --uninstall`.

- **Where the checkout goes.** As a ghq project, `$GHQ_ROOT/github.com/spanthetree/agents-dotfiles`, when ghq is
  set up; otherwise `~/.local/share/agents-dotfiles/repo`. It is a real git checkout either way, so a catalog change
  made on one machine can be committed and pulled on the others.
- **Updates.** The installer clones the repo when it's missing. Afterwards it pulls only when the checkout is on
  its branch, has no local changes and can fast-forward; otherwise it leaves it alone and says why.
- **Forks.** The entry installs `github.com/spanthetree/agents-dotfiles`. To install your own fork, change the URL in
  that entry (or in a per-machine `~/.config/dotfiles/packages.yaml`), or remove the entry to go without it.

Machines that had dotfiles before it split this out (dotfiles 8.x) move over on their next `install.cmd`:
`install.sh` moves the per-machine catalogs from `~/.config/dotfiles/`, the rollback history from
`~/.local/state/dotfiles/` and the fetched skills from `~/.local/share/dotfiles/agent-skills`, so `--uninstall`
still restores what dotfiles changed.

## Per-machine catalogs

A `skills.yaml`, `mcp.yaml` or `plugins.yaml` in `~/.config/agents-dotfiles/` replaces the repo's file on that
machine, so it lists everything that machine gets. An empty file means none. A catalog that isn't valid YAML stops the
installer with one line naming the file, line and column.

## Uninstall

`install.sh --uninstall` rolls back the client settings, removes the shared skills it added (edited ones are kept),
the MCP packages it installed, the links and the fetched skills, and puts back any file a link replaced. It keeps
`~/.config/agents-dotfiles` and the apt packages.
