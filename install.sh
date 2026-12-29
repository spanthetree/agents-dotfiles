#!/usr/bin/env bash
# install.sh [--check | --audit | --uninstall] [--no-deps]: one agent setup for Claude Code, Codex and OpenCode, on Linux or WSL.
#   (none)       shared rules in ~/.agents/AGENTS.md, the skills in skills.yaml, the MCP servers in mcp.yaml and the
#                plugins in plugins.yaml, for all three. Safe to re-run: it changes only what's out of date.
#   --check      report what's missing or out of date, change nothing (exit 1 if anything is)
#   --audit      --check, then whether the three clients still get the same setup, whoever changed it (exit 1 on drift)
#   --uninstall  put every file it changed back as it was (your later edits kept), and remove what it installed
#   --no-deps    skip apt (a caller such as dotfiles installs git and python3-yaml)
# Per machine, never in the repo: ~/.config/agents-dotfiles/ takes the same files (skills.yaml, mcp.yaml, plugins.yaml,
# rules/, skills/), added to the repo's by name. Its `layer` file names a repo whose agents/ comes in between.
set -euo pipefail
REPO=$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)
CONF=$HOME/.config/agents-dotfiles
STATE=${XDG_STATE_HOME:-$HOME/.local/state}/agents-dotfiles
SHARE=$HOME/.local/share/agents-dotfiles
PY=(/usr/bin/python3 -I)
# repo file -> link under $HOME. wiki.js only where project-wiki's agent-wiki is installed; the Happier drop-in
# only where Happier's daemon is.
LINKS=(
  agents/agent-mcp       .local/bin/agent-mcp
  agents/wiki.js         .config/opencode/plugins/agent-wiki.js
  agents/happier.conf    .config/systemd/user/happier-daemon.default.service.d/90-agent-path.conf
)

log() { printf '  %s\n' "$*"; }
warn() { printf '  ! %s\n' "$*" >&2; }
have() { command -v "$1" >/dev/null 2>&1; }
skip() {
  case $1 in
    .config/opencode/plugins/agent-wiki.js) [[ ! -x $HOME/.local/bin/agent-wiki ]] ;;
    .config/systemd/user/happier-*) ! have happier ;;
    *) false ;;
  esac
}
configure() { "${PY[@]}" "$REPO/agents/configure.py" "$@"; }
unlink_house() {  # until layers, the house rules were linked here as well as inlined in AGENTS.md
  local old=$HOME/.agents/rules/house.md
  [[ -L $old && $(readlink "$old") == */agents/house.md ]] || return 0
  command rm -f "$old" && log "unlinked ~/.agents/rules/house.md: the rules are in ~/.agents/AGENTS.md"
}

link() {  # link <repo file> <dest under $HOME>: replaces a symlink; anything else is kept, and --uninstall puts it back
  local src=$REPO/$1 dest=$HOME/$2 backup=$STATE/backup/$2
  [[ -L $dest && $(readlink "$dest") == "$src" ]] && return 0
  if [[ -e $dest && ! -L $dest && ! -e $backup ]]; then
    mkdir -p "$(dirname "$backup")" && mv "$dest" "$backup" && log "kept ~/$2 in $STATE/backup"
  elif [[ -e $dest && ! -L $dest ]]; then
    mv "$dest" "$dest.bak.$(date +%Y%m%d%H%M%S)" && log "backed up $dest"
  fi
  mkdir -p "$(dirname "$dest")"
  ln -sfn "$src" "$dest"
  log "linked ~/$2"
}

deps() {
  local missing=() p
  for p in git python3 python3-yaml; do
    dpkg-query -W -f='${db:Status-Abbrev}' "$p" 2>/dev/null | grep -q '^ii' || missing+=("$p")
  done
  ((${#missing[@]})) || return 0
  if have apt-get; then
    log "apt: ${missing[*]}"
    sudo apt-get install -y -qq --no-upgrade "${missing[@]}" >/dev/null
  else
    warn "install ${missing[*]} with your package manager, then re-run"; exit 1
  fi
}

migrate() {  # from dotfiles before it split this out (dotfiles 9.0.0): catalogs, rollback history, fetched skills;
  # then from before layers
  local before='' f old=$HOME/.config/dotfiles olds=${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles
  for f in skills.yaml mcp.yaml plugins.yaml; do
    [[ -f $old/$f && ! -L $old/$f && ! -e $CONF/$f ]] || continue
    mkdir -p "$CONF" && mv "$old/$f" "$CONF/$f" && before=before && log "moved ~/.config/dotfiles/$f to ~/.config/agents-dotfiles/"
  done
  for f in agents.json agent-originals; do
    [[ -e $olds/$f && ! -e $STATE/$f ]] || continue
    mkdir -p "$STATE" && chmod 700 "$STATE" && mv "$olds/$f" "$STATE/$f" && log "moved the rollback history ($f) to $STATE"
  done
  if [[ -d $HOME/.local/share/dotfiles/agent-skills && ! -e $SHARE/skills ]]; then
    mkdir -p "$SHARE" && mv "$HOME/.local/share/dotfiles/agent-skills" "$SHARE/skills"
  fi
  unlink_house
  configure migrate $before
}

do_install() {
  echo "agents-dotfiles: installing from $REPO"
  ((NO_DEPS)) || deps
  migrate
  log "skills: fetching what is pinned (new revisions only)"
  "${PY[@]}" "$REPO/agents/fetch.py"
  "${PY[@]}" "$REPO/agents/mcp.py" install
  configure plan >/dev/null  # reject incompatible config before linking or replacing files
  local i
  for ((i = 0; i < ${#LINKS[@]}; i += 2)); do skip "${LINKS[i+1]}" || link "${LINKS[i]}" "${LINKS[i+1]}"; done
  configure install
  echo "agents-dotfiles: done"
}

do_check() {
  local bad=0 i dest
  if ! configure migration; then
    warn "set up before layers: run install.sh once to move this machine over, then check again"; return 1
  fi
  "${PY[@]}" "$REPO/agents/catalog.py"
  for ((i = 0; i < ${#LINKS[@]}; i += 2)); do
    dest=$HOME/${LINKS[i+1]}
    skip "${LINKS[i+1]}" && continue
    [[ -L $dest && $(readlink "$dest") == "$REPO/${LINKS[i]}" ]] || { warn "$dest: not linked to $REPO/${LINKS[i]}"; bad=1; }
  done
  "${PY[@]}" "$REPO/agents/mcp.py" check || bad=1
  configure check || bad=1
  ((bad)) || echo "agents-dotfiles: up to date"
  return $bad
}

do_audit() {
  local bad=0
  do_check || bad=1
  "${PY[@]}" "$REPO/agents/audit.py" || bad=1
  return $bad
}

do_uninstall() {
  echo "agents-dotfiles: uninstalling"
  configure remove
  unlink_house
  local house=.agents/rules/house.md
  [[ ! -e $STATE/backup/$house || -e $HOME/$house ]] || mv "$STATE/backup/$house" "$HOME/$house"
  "${PY[@]}" "$REPO/agents/mcp.py" remove
  local i dest
  for ((i = 0; i < ${#LINKS[@]}; i += 2)); do  # only links into this repo: anything else there isn't ours
    dest=$HOME/${LINKS[i+1]}
    [[ -L $dest && $(readlink "$dest") == "$REPO/${LINKS[i]}" ]] && command rm -f "$dest" && log "unlinked ~/${LINKS[i+1]}"
    if [[ -e $STATE/backup/${LINKS[i+1]} && ! -e $dest && ! -L $dest ]]; then
      mv "$STATE/backup/${LINKS[i+1]}" "$dest" && log "restored ~/${LINKS[i+1]}"
    fi
  done
  command rm -rf "$SHARE/skills"
  echo "agents-dotfiles: removed. Kept: ~/.config/agents-dotfiles, apt packages"
}

NO_DEPS=0 MODE=do_install
for a in "$@"; do
  case $a in
    --check) MODE=do_check ;;
    --audit) MODE=do_audit ;;
    --uninstall) MODE=do_uninstall ;;
    --no-deps) NO_DEPS=1 ;;
    -h|--help) sed -n '2,10s/^# \{0,1\}//p' "$0"; exit 0 ;;
    *) echo "install.sh: unknown option $a (--help)" >&2; exit 2 ;;
  esac
done
$MODE
