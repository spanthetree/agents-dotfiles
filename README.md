<p align="center">
  <img src="docs/logo.svg" alt="agents-dotfiles: one setup for Claude Code, Codex and OpenCode. Shared rules, pinned skills, MCP, plugins" width="780">
</p>

<p align="center">
  <a href="https://github.com/spanthetree/agents-dotfiles/actions/workflows/checks.yml"><img src="https://img.shields.io/github/actions/workflow/status/spanthetree/agents-dotfiles/checks.yml?branch=main&label=checks&style=flat-square&labelColor=262335&color=36f9f6" alt="checks"></a>
  <a href="https://github.com/spanthetree/agents-dotfiles/releases/latest"><img src="https://img.shields.io/github/v/release/spanthetree/agents-dotfiles?style=flat-square&labelColor=262335&color=ff7edb" alt="latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/spanthetree/agents-dotfiles?style=flat-square&labelColor=262335&color=b893ce" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/runs_on-Linux_%7C_WSL-fede5d?style=flat-square&labelColor=262335" alt="runs on Linux and WSL">
</p>

```sh
ghq get spanthetree/agents-dotfiles                                   # or: git clone https://github.com/spanthetree/agents-dotfiles
"$(ghq root)/github.com/spanthetree/agents-dotfiles/install.sh"       # --check, --audit, --uninstall
```

One agent setup for Claude Code, Codex and OpenCode, from YAML catalogs: the same house rules, the same pinned
skills, the same MCP servers and the plugins each client takes. It merges into the settings you already have, and
`--uninstall` puts every file it changed back, keeping the edits you made since. Part of
[dotfiles](https://github.com/spanthetree/dotfiles), which installs it, and installable on its own. With
[project-wiki](https://github.com/spanthetree/project-wiki), Codex and OpenCode also get the wiki start and handoff.

- **Rules:** [`rules/`](rules), one file per topic, plus two style skills, inlined in `~/.agents/AGENTS.md`, which
  every client's instruction file links to.
- **Skills:** [`skills.yaml`](skills.yaml), each pinned to a full commit, fetched without running anything from
  the checkout, shared through `~/.agents/skills/`.
- **MCP:** [`mcp.yaml`](mcp.yaml) (none by default), each server behind one launcher, `agent-mcp <name>`.
- **Plugins:** [`plugins.yaml`](plugins.yaml), by client; Claude Code gets OpenAI's Codex plugin.

These are the author's own rules and picks. Fork it, or add to them, replace them and skip them by name in
[layers](docs/install.md#layers): this repo, then a private repo of yours, then the machine.

## Docs

| Doc | Covers |
|---|---|
| [Install](docs/install.md) | on its own or through dotfiles, checkout location, forks, layers, uninstall |
| [Agents](docs/agents.md) | changing the catalogs, what goes where, migration and rollback, another harness |
| [Layout](docs/layout.md) | what each file in the repo is and where it is linked |
| [Development](docs/development.md) | versioning, checks and CI |
| [Changelog](CHANGELOG.md) | every release |

## Contributing

Pull requests are accepted only for verified bug fixes and interface improvements. For anything else, fork it and maintain your own copy however you like.

## License

[MIT](LICENSE)
