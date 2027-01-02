# Shared coding-agent setup

Install it first: [install](install.md). The repo's catalogs give [pinned skills](../skills.yaml), no MCP
servers ([mcp.yaml](../mcp.yaml)) and one Claude Code plugin ([plugins.yaml](../plugins.yaml)).

Use the intended account in each CLI. An empty OpenCode config starts with its direct Anthropic
provider disabled. Existing provider choices and API credentials are preserved, so check
billing and model selection before using a migrated profile.

## Changing the catalogs

- Edit [skills.yaml](../skills.yaml) to add a skill. Each entry has a unique name, a GitHub
  repository, a full commit hash and the path to a skill directory or Markdown file.
  Existing local skills take precedence over downloaded defaults.
- To change a skill in this repo's `skills/`, commit it, then pin that commit in `skills.yaml` in a second commit.
  Merge with a merge commit: a squash or rebase drops the pinned commit from `main`.
- Edit [mcp.yaml](../mcp.yaml) to add a server. Each Linux package recipe includes its
  server name, command and arguments, and its `script`, `uninstall` and an optional `skip_if`, run in bash from
  `~/.local/share/agents-dotfiles/`. Commands are relative to that folder.
  An optional fallback resolves a command on PATH. Arguments starting with `./` resolve
  under the same local directory. Keep credentials and private paths out of both catalogs.
- Edit [plugins.yaml](../plugins.yaml) to add a plugin, under its client (`claude:` for now). A Claude
  Code entry is `<plugin>@<marketplace>` and the marketplace's GitHub repository.
- Edit a file in [rules/](../rules) to change a rule, or add one. Each file is one topic.
- For one machine, or a private set shared by several, use a [layer](install.md#layers).
- Rerun the installer and check the result. Skills and MCP servers follow the catalogs both ways, and a second run
  changes nothing:
  - A skill you add is installed, one whose pin moved is replaced, and one you take out is removed.
    Copies you edited, and skills you added yourself, are kept.
  - An MCP server you add is set up in all three clients, and one you take out is removed from them. Its package is
    uninstalled if this installer installed it. Changed arguments reach the clients, unless you edited the entry in
    `~/.agents/mcp.json`. A server you already had in Claude Code goes back there as it was.
  - An MCP recipe runs once: a changed `script` does not run again while the server is installed.
  - A plugin taken out of `plugins.yaml` stays enabled. Turn it off in Claude Code.

## What goes where

| Location | Purpose |
| --- | --- |
| `~/.agents/AGENTS.md` | The shared [rules](../rules), the i-have-adhd and ponytail rules inlined from their skills, then the later layers' rules. A later rule wins over an earlier one, and text outside the managed block wins over the block. Fresh client instruction files link here. Existing local text stays with a managed block appended. |
| `~/.agents/rules/` | project-wiki's guidance, where installed. This repo's own rules are in `AGENTS.md`. |
| `~/.agents/skills/` | Local skills take priority. The installer fetches public defaults at pinned Git revisions. Claude gets links. Codex and OpenCode discover the shared directory. |
| `~/.agents/mcp.json` | Machine-local stdio definitions for the servers in `mcp.yaml`. Clients call `~/.local/bin/agent-mcp NAME`. Only use commands and arguments without secrets here. |
| `~/.agents/memory/` | Optional read-only notes for this account. Only create `MEMORY.md` here for notes intended for every agent in this home. |
| `~/.config/agents-dotfiles/` | This machine's [layer](install.md#layers): `skills.yaml`, `mcp.yaml`, `plugins.yaml`, `rules/`, `skills/`, and `layer`, which names the private repo in between. |
| `~/.config/project-wiki/wikis` | [project-wiki](https://github.com/spanthetree/project-wiki)'s wiki routing. Use the project wiki for durable handoffs. |
| `~/.claude/settings.json` | Declares and enables the Claude Code plugins in [plugins.yaml](../plugins.yaml), by default OpenAI's [Codex plugin](https://github.com/openai/codex-plugin-cc): Claude Code hands reviews and tasks to the local Codex CLI with its ChatGPT login, against Codex's plan limits. Claude Code installs them on its next start. A plugin set to `false` there stays off. Also turns on `remoteControlAtStartup`, so every session can be opened from claude.ai and the Claude app; set it to `false` there to keep it off on one machine. Sets `cleanupPeriodDays` to `3650`, so Claude Code keeps session transcripts for ten years instead of deleting them after 30 days; a value already there stays. Codex has no such setting and needs none: it doesn't delete old sessions by age. |
| `~/.config/systemd/user/happier-daemon.default.service.d/` | PATH for the optional default service, linked where `happier` is installed. Install and pair Happier separately. Named instances need their own settings. |

Use a separate OS account or machine for work. A model instruction cannot isolate files.
Never copy a home, agent journal or sign-in from another machine. This installer leaves native
memory, auth files, synced Claude skills and unrelated MCP entries in place. Other agent plugins,
approval UIs and automatic memory remain client-specific.

## Closing a session

In Codex CLI, type `$close-session` or select it from `/skills`. In Claude Code, use `/close-session`.
The skill writes a wiki handoff if work changed since the last one, leaves a closing message and archives the
session. Open questions go in the handoff. Only work that archiving would lose keeps the session open.

A Claude Code session left for over an hour loses its prompt cache, so its next message pays to write the whole
conversation again. A new session that starts from the wiki costs less. Run the skill within the hour: later, closing
pays for the same rewrite.

Archiving needs the session tools that Remote Control provides, and may wait for your approval. Without them you close
the session by hand.

## Migration and rollback

The installer checks for conflicts before replacing config links. It migrates local skill folders
from Claude, Codex and OpenCode, backing up originals. If two folders disagree, compare them
and keep the intended version in the shared directory before rerunning. External links,
malformed settings, incompatible server definitions or custom config symlinks can require
manual reconciliation. Only local absolute stdio commands with plain arguments can be
imported from Claude. Other server names stay native. Local settings win over defaults.

Keep `~/.local/state/agents-dotfiles/agents.json` (under `XDG_STATE_HOME` if configured) private.
It holds before/after copies of changed files, potentially including secrets. Original
skill folders live beside it under `agent-originals/`, and files a link replaced under `backup/`. JSONC comments and formatting may change during configuration.
Unchanged files regain their original contents on uninstall. If you edit settings afterwards,
uninstall reverses managed settings and keeps unrelated edits. Resolve conflicting edits
before removing managed tools. Edited shared skills are kept. The managed block keeps its
`<!-- dotfiles:agents -->` markers from before this repo split out of dotfiles: the rollback history names them.

## Another harness

Load `~/.agents/AGENTS.md`, discover the shared skills and use the two stdio commands above.
On entering a repo run `agent-wiki start "$PWD"` and keep its digest. Use an item ID for a
specific task. Follow the start instructions and write the handoff when done. Run
`agent-wiki check ITEM STARTING_DIGEST` and review the resulting file. Both come from
[project-wiki](https://github.com/spanthetree/project-wiki); without it the Codex hook and the OpenCode plugin are left out. A changed hash
cannot identify its writer. Codex has a SessionStart adapter and OpenCode a session plugin.
When hooks are unavailable or the session changes repos, use the command directly.
Claude's existing background fallback is specific to Claude.

## Checking for drift

`install.sh --check` says whether the installer has work to do. `install.sh --audit` runs it, then compares what
Claude Code, Codex and OpenCode get, whoever put it there. It changes nothing and starts no client or server.

- **drift** (exit 1): a rule or skill only one client has, an MCP server missing from a client or refused by
  `agent-mcp`, or a Codex wiki hook that is off or not trusted yet.
- **note** (exit 0): local choices another machine won't have, such as text outside the managed block, skills that
  differ from their pin or aren't in `skills.yaml`, and native MCP servers in only some clients.

It reads configuration only. It can't tell whether a model follows the rules, and it doesn't compare models,
permissions, plugins, account connectors or native memory, which stay client-specific.

## Verification

`tests/run.sh agents` runs offline fixtures after container setup. `tests/run.sh live`
downloads the configured skills and MCP packages, initializes each server without calling
tools, checks a rerun and uninstalls. Neither test needs credentials. CI runs both scenarios
on Ubuntu 24.04 and 26.04. The live test remains opt-in locally because of the downloads. These tests exercise configuration and startup. They cannot guarantee
identical model responses or verify mobile pairing.
