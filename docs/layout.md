# Layout

What each file is, and where `install.sh` links it.

| File | Linked to | What |
|---|---|---|
| `install.sh` | | the installer: `--check`, `--audit`, `--uninstall`, `--no-deps` |
| `skills.yaml`, `mcp.yaml`, `plugins.yaml` | (read in place) | the shared catalogs, the first of the [layers](install.md#layers) |
| `rules/` | (inlined in `~/.agents/AGENTS.md`) | the shared rules, one file per topic |
| `agents/configure.py` | | merges rules, skills, MCP servers and plugins into each client, with rollback (`install`, `plan`, `check`, `migrate`, `migration`, `remove`) |
| `agents/audit.py` | | compares what the three clients get (`install.sh --audit`), read-only |
| `agents/catalog.py` | | merges the layers and checks them |
| `agents/fetch.py` | | fetches the pinned skills into `~/.local/share/agents-dotfiles/skills/`, running nothing from the checkout |
| `agents/mcp.py` | | runs `mcp.yaml`'s package recipes, and uninstalls the ones it ran |
| `agents/agent-mcp` | `~/.local/bin/agent-mcp` | the one launcher every client calls: `agent-mcp <server>` |
| `agents/wiki.js` | `~/.config/opencode/plugins/agent-wiki.js` | OpenCode's wiki start, where project-wiki's `agent-wiki` is installed |
| `agents/happier.conf` | `~/.config/systemd/user/happier-daemon.default.service.d/90-agent-path.conf` | PATH for Happier's daemon, where `happier` is installed |
| `skills/` | | skills written here. `skills.yaml` pins them like any other source, so a machine gets the pinned commit, not the checkout |
| `tests/` | | `lint.sh`, and `run.sh` with its scenarios in fresh Ubuntu containers |

Outside the repo: state in `~/.local/state/agents-dotfiles/` (`agents.json`, the private rollback history;
`agent-originals/`; `backup/`; `mcp.json`, the recipes it ran; `layers`, left once the machine has moved over), fetched skills and MCP packages in
`~/.local/share/agents-dotfiles/`.
