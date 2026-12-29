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
`install.sh` moves the machine's own catalogs from `~/.config/dotfiles/`, the rollback history from
`~/.local/state/dotfiles/` and the fetched skills from `~/.local/share/dotfiles/agent-skills`, so `--uninstall`
still restores what dotfiles changed.

## Layers

What a machine gets is merged by name from up to three places, and the later one wins:

1. **shared:** this repo.
2. **wiki:** `agents/` in a private repo of yours, such as your project wiki. Put the path of its checkout in
   `~/.config/agents-dotfiles/layer`, on one line. Without that file there is no such layer.
3. **machine:** `~/.config/agents-dotfiles/`.

Each takes the same files, all optional:

| File | Holds |
|---|---|
| `skills.yaml`, `mcp.yaml`, `plugins.yaml` | the same format as the repo's. An entry with an earlier name replaces it whole. `skip: [name, ...]` goes without one |
| `skills/<name>/` | a skill kept right there, with no entry or pin needed |
| `rules/<name>.md` | a rule. The same name replaces an earlier one, an empty file drops it. Where two rules conflict, the agents are told to follow the later one |

For example, everything shared except one skill, plus a server of its own:

```yaml
# ~/.config/agents-dotfiles/skills.yaml
skip: [fastapi]
```

`install.sh --check` prints what the later layers changed, such as `skills.yaml fastapi: skipped by machine (was shared)`.
If the repo `layer` names isn't there, or a file isn't valid YAML, the installer stops, says which, and changes nothing.

### Machines set up before layers

A file in `~/.config/agents-dotfiles/` used to replace the repo's instead of adding to it. The first `install.sh` run
moves such a machine over, once, so it keeps what it has: shared entries its files left out go into their `skip`
list, and an installed skill the repo no longer lists moves to `~/.config/agents-dotfiles/skills/`. Delete either
to follow the shared list again. `install.sh --check` says beforehand what would move.

## Uninstall

`install.sh --uninstall` rolls back the client settings, removes the shared skills it added (edited ones are kept),
the MCP packages it installed, the links and the fetched skills, and puts back any file a link replaced. It keeps
`~/.config/agents-dotfiles` and the apt packages.
