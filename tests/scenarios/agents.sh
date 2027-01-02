# shellcheck shell=bash
# Each case runs the real install.sh with a clean HOME, no accounts and no model traffic.
# The repo ships no MCP servers: two fixture servers, run by the stub tools setup makes.
cat >| mcp.yaml <<'EOF'
linux:
  - name: rea
    server:
      name: rea
      command: rea/bin/node
      args:
        - ./rea/bin/rea
        - mcp
    script: 'true'
    uninstall: 'true'
  - name: craft-anything
    server:
      name: craft-anything
      command: craft-anything/bin/craft-anything-cli
      fallback: craft-anything-cli
      args:
        - mcp
    script: 'true'
    uninstall: 'true'
EOF
setup() {
  export HOME="/tmp/home-$1"
  export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
  mkdir -p "$HOME/.local/bin"
  git config --global --add safe.directory '*'
  # Give config-only installs synthetic package outputs with the real manifest layout.
  /usr/bin/python3 -I - <<'PYTHON'
from pathlib import Path
import yaml
for entry in yaml.safe_load(Path('skills.yaml').read_text())['skills']:
    path = Path.home()/'.local/share/agents-dotfiles/skills'/entry['revision']/entry['name']
    path.mkdir(parents=True, exist_ok=True)
    (path/'SKILL.md').write_text(entry['name'] + '\n')
PYTHON
  mkdir -p ~/.local/share/agents-dotfiles/rea/bin
  for tool in node rea craft-anything-cli; do
    printf '#!/bin/sh\necho "$@"\n' > "$HOME/.local/bin/$tool"
    chmod +x "$HOME/.local/bin/$tool"
  done
  ln -s ~/.local/bin/{node,rea} ~/.local/share/agents-dotfiles/rea/bin/
}
run_install() { ./install.sh --no-deps </dev/null; }
purge() { ./install.sh --uninstall </dev/null; }
check() { ./install.sh --check; }
audit() { ./install.sh --audit; }
snapshot() { (cd ~ && find . \( -type f -o -type l \) -printf '%p %l %T@\n' | grep -v 'agents-dotfiles/mcp.json\|skills/fetched' | sort | sha256sum); }

step 'fresh, parity, re-run and drift'
setup fresh
run_install
ok 'clean' check
ok 'rules in all three CLIs' /usr/bin/python3 -I - <<'PY'
import json, tomllib, yaml
from pathlib import Path
h = Path.home()
for path in ('.claude/CLAUDE.md', '.config/opencode/AGENTS.md', '.codex/AGENTS.md'):
    assert (h/path).samefile(h/'.agents/AGENTS.md')
rules = (h/'.agents/AGENTS.md').read_text()
assert 'mktemp -d /tmp/agent.XXXXXXXX' in rules
for name in ('i-have-adhd', 'ponytail'):
    assert f': {name}\n' in rules and 'Report it.' not in rules, name
skills = {entry['name'] for entry in yaml.safe_load(Path('skills.yaml').read_text())['skills']}
assert {p.name for p in (h/'.agents/skills').iterdir()} == skills
for p in (h/'.agents/skills').iterdir():
    assert p.samefile(h/'.claude/skills'/p.name)
oc = json.loads((h/'.config/opencode/opencode.jsonc').read_text())
codex = tomllib.loads((h/'.codex/config.toml').read_text())
claude = json.loads((h/'.claude.json').read_text())
assert codex['approval_policy'] == 'on-request'
assert 'anthropic' in oc['disabled_providers']
settings = json.loads((h/'.claude/settings.json').read_text())
assert settings['enabledPlugins']['codex@openai-codex'] is True
assert settings['remoteControlAtStartup'] is True
assert settings['cleanupPeriodDays'] == 3650
assert settings['extraKnownMarketplaces']['openai-codex']['source']['repo'] == 'openai/codex-plugin-cc'
for name in ['rea','craft-anything']:
    assert codex['mcp_servers'][name]['default_tools_approval_mode'] == 'prompt'
    assert oc['mcp'][name]['command'] == [claude['mcpServers'][name]['command'], name]
    assert oc['mcp'][name]['command'][0] == codex['mcp_servers'][name]['command']
PY
proof=$(sha256sum ~/.codex/config.toml ~/.claude.json ~/.agents/AGENTS.md ~/.local/state/agents-dotfiles/agents.json)
run_install
ok 'no rewrite or duplicate on rerun' sha256sum -c - <<<"$proof"
command rm ~/.claude/skills/caveman
no 'missing skill detected' check
no 'check did not repair' test -L ~/.claude/skills/caveman
run_install
ok 'rerun repaired missing link' check
ok 'audit: the clients match' audit
mkdir -p ~/.claude/rules && echo x > ~/.claude/rules/only.md
no 'audit: a rule only Claude Code has' audit
command rm ~/.claude/rules/only.md
mkdir -p ~/.codex/skills/only && echo x > ~/.codex/skills/only/SKILL.md
no 'audit: a skill only Codex has' audit
command rm -r ~/.codex/skills/only
cp mcp.yaml ~/mcp.yaml.good
echo 'linux:' >| mcp.yaml
no 'audit: registered servers the launcher refuses' /usr/bin/python3 -I agents/audit.py
mv ~/mcp.yaml.good mcp.yaml
sed -i.good '/^\[mcp_servers.rea\]/,$d' ~/.codex/config.toml
no 'audit: a server one client lacks' /usr/bin/python3 -I agents/audit.py
mv ~/.codex/config.toml.good ~/.codex/config.toml
ok 'audit: clean again' audit
mv ~/.claude.json /tmp/unused.json
mv ~/.claude /tmp/unused
ok 'standalone launcher without Claude home' agent-mcp rea
no 'unknown server rejected' agent-mcp unknown
mv /tmp/unused.json ~/.claude.json
mv /tmp/unused ~/.claude
step 'without project-wiki: no wiki hook for Codex, no OpenCode plugin'
no 'no Codex hook' grep -q agent-wiki ~/.codex/hooks.json
no 'no OpenCode plugin' test -e ~/.config/opencode/plugins/agent-wiki.js
printf '#!/bin/sh\n' > ~/.local/bin/agent-wiki && chmod +x ~/.local/bin/agent-wiki
run_install
ok 'with agent-wiki: the Codex hook' grep -q agent-wiki ~/.codex/hooks.json
no '  no wiki hook without wiki' grep -q 'wiki hook' ~/.codex/hooks.json
printf '#!/bin/sh\n' > ~/.local/bin/wiki && chmod +x ~/.local/bin/wiki
run_install
ok '  with wiki: prompt, stop and session-end too' python3 -c "
import json; h = json.load(open('$HOME/.codex/hooks.json'))['hooks']
assert all(any(x['command'].endswith('wiki hook ' + n) for g in h[e] for x in g['hooks'])
           for e, n in [('UserPromptSubmit', 'prompt'), ('Stop', 'stop'), ('SessionEnd', 'session-end')])"
no 'audit: Codex hooks not trusted' audit
cp ~/.codex/config.toml ~/config.toml.good
for e in session_start user_prompt_submit stop session_end; do
  printf '\n[hooks.state."%s/.codex/hooks.json:%s:0:0"]\ntrusted_hash = "x"\n' "$HOME" "$e" >> ~/.codex/config.toml
done
ok 'audit: trusted' audit
echo 'enabled = false' >> ~/.codex/config.toml
no 'audit: a Codex hook turned off' audit
mv ~/config.toml.good ~/.codex/config.toml
ok '  and the OpenCode plugin' test -L ~/.config/opencode/plugins/agent-wiki.js
ok 'clean' check
purge
no 'fresh removed' test -e ~/.codex/config.toml
no 'managed skill removed' test -e ~/.agents/skills/caveman
no 'launcher gone' test -L ~/.local/bin/agent-mcp

step 'existing work settings and credentials'
setup work
mkdir -p ~/.claude/skills/caveman ~/.config/opencode ~/.codex ~/.config/project-wiki
echo local > ~/.claude/skills/caveman/SKILL.md
echo '# local' > ~/.claude/CLAUDE.md
echo '{"cleanupPeriodDays": 60}' > ~/.claude/settings.json
echo '# notes' > ~/.codex/AGENTS.md
echo 'approval_policy = "never"' > ~/.codex/config.toml
echo '{"hooks":{"Stop":[{"hooks":[]}]}}' > ~/.codex/hooks.json
echo 'local login' > ~/.codex/auth.json
echo '# local wiki routing' > ~/.config/project-wiki/wikis
echo '{"mcpServers":{"rea":{"command":"/bin/echo","args":["custom"]},"other":{"type":"http"}},"theme":"light"}' > ~/.claude.json
printf '{\n // enterprise\n "model":"internal/model","permission":{"bash":"deny"},\n}\n' > ~/.config/opencode/opencode.jsonc
before=$(sha256sum ~/.claude.json ~/.claude/{CLAUDE.md,settings.json} ~/.codex/{hooks.json,config.toml,auth.json,AGENTS.md} ~/.config/opencode/opencode.jsonc ~/.config/project-wiki/wikis ~/.claude/skills/caveman/SKILL.md)
run_install
run_install
ok 'preserved work overrides' grep -q '"bash": "deny"' ~/.config/opencode/opencode.jsonc
ok 'preserved transcript retention' grep -q '"cleanupPeriodDays": 60' ~/.claude/settings.json
ok 'preserved approval choice' grep -q '"never"' ~/.codex/config.toml
ok 'custom skill wins' grep -qx local ~/.agents/skills/caveman/SKILL.md
ok 'custom server wins' grep -qx custom < <(agent-mcp rea)
ok 'no imported memory' test ! -e ~/.agents/memory/MEMORY.md
ok 'clean migration' check
purge
ok 'original files byte for byte' sha256sum -c - <<<"$before"
no 'original skill is no longer a link' test -L ~/.claude/skills/caveman

step 'conflict and invalid settings'
setup conflict
mkdir -p ~/.claude/skills/custom ~/.agents/skills/custom
echo one > ~/.claude/skills/custom/SKILL.md
echo two > ~/.agents/skills/custom/SKILL.md
no 'conflict refused' run_install
ok 'native skill intact' grep -qx one ~/.claude/skills/custom/SKILL.md
ok 'shared skill intact' grep -qx two ~/.agents/skills/custom/SKILL.md
echo two > ~/.claude/skills/custom/SKILL.md
echo '{' > ~/.claude.json
no 'malformed config refused' run_install
ok 'invalid input untouched' grep -qx '{' ~/.claude.json
echo '{}' > ~/.claude.json
run_install
echo after >> ~/.agents/skills/custom/SKILL.md
/usr/bin/python3 -I - <<'PY'
from pathlib import Path
import json
p=Path.home()/'.claude.json'
p.write_text(json.dumps(dict(json.loads(p.read_text()),theme='later')))
PY
purge
ok 'new settings survive rollback' grep -q later ~/.claude.json
ok 'edited skill retained' grep -qx after ~/.agents/skills/custom/SKILL.md

step 'adopt an existing shared setup, keep local memory and later project edits'
setup pilot
mkdir -p ~/.agents/{memory,skills/team} ~/.config/opencode ~/.codex ~/.claude/skills
printf '# prior policy\n' > ~/.agents/AGENTS.md
printf '# team note\n' > ~/.agents/memory/MEMORY.md
echo 'team' > ~/.agents/skills/team/SKILL.md
ln -s ../../.agents/skills/team ~/.claude/skills/team
ln -s ../.agents/AGENTS.md ~/.codex/AGENTS.md
ln -s ../../.agents/AGENTS.md ~/.config/opencode/AGENTS.md
echo '@~/.agents/AGENTS.md' > ~/.claude/CLAUDE.md
echo 'model = "existing"' > ~/.codex/config.toml
echo 'previous helper' > ~/.local/bin/agent-mcp
echo '{"mcpServers":{"rea":{"command":"/bin/echo","args":["pilot"]}}}' > ~/.agents/mcp.json
before=$(sha256sum ~/.agents/{AGENTS.md,memory/MEMORY.md,mcp.json} ~/.local/bin/agent-mcp)
run_install
run_install
ok 'pilot went through twice' check
ok 'shared MCP preserved' grep -qx pilot < <(agent-mcp rea)
ok 'journal is private' test "$(stat -c %a ~/.local/state/agents-dotfiles/agents.json)" = 600
printf '\n[projects.example]\ntrust_level = "trusted"\n' >> ~/.codex/config.toml
purge
ok 'existing setup restored' sha256sum -c - <<<"$before"
ok 'existing link kept' test -L ~/.codex/AGENTS.md
ok 'new Codex project kept' grep -q projects.example ~/.codex/config.toml
no 'new MCP entries removed' grep -q agent-mcp ~/.codex/config.toml

step 'policy upgrade followed by local edits and plain OpenCode JSON'
setup upgrade
mkdir -p ~/.config/opencode ~/.codex
echo '# my original policy' > ~/.codex/AGENTS.md
echo '{"model":"local/first"}' > ~/.config/opencode/opencode.json
run_install
no 'no shadow JSONC' test -e ~/.config/opencode/opencode.jsonc
echo 'upgraded policy' >> rules/shell.md
run_install
echo '# later note' >> ~/.codex/AGENTS.md
sed -i 's|local/first|local/second|' ~/.config/opencode/opencode.json
purge
ok 'original policy survives' grep -qx '# my original policy' ~/.codex/AGENTS.md
ok 'later note survives' grep -qx '# later note' ~/.codex/AGENTS.md
no 'managed region removed' grep -q dotfiles:agents ~/.codex/AGENTS.md
ok 'new model retained' grep -q local/second ~/.config/opencode/opencode.json

step 'new YAML entries reach the installer, adapters, permission rules and launcher'
/usr/bin/python3 -I - <<'PYTHON'
from pathlib import Path
import yaml
p = Path('skills.yaml')
doc = yaml.safe_load(p.read_text())
doc['skills'].append(dict(name='example-skill', github='example/repo', revision='1'*40, path='skill'))
p.write_text(yaml.safe_dump(doc))
PYTHON
cat >>mcp.yaml <<'YAML'
  - name: example
    server:
      name: example-test
      command: example/bin/test
      fallback: echo
      args:
        - from-catalog
    script: 'true'
    uninstall: 'true'
YAML
setup catalog
run_install
ok 'additional skill' test -f ~/.agents/skills/example-skill/SKILL.md
ok 'additional server' grep -qx from-catalog < <(agent-mcp example-test)
ok 'additional Codex entry' grep -Fq '[mcp_servers.example-test]' ~/.codex/config.toml
ok 'additional OpenCode permission' grep -Fq 'example_test_*' ~/.config/opencode/opencode.jsonc
ok 'clean with extra entries' check
purge
no 'additional skill removed' test -e ~/.agents/skills/example-skill

step 'layers: the repo, then agents/ in the repo `layer` names, then this machine; later wins by name'
setup layers
conf=~/.config/agents-dotfiles wiki=~/my-wiki/agents
mkdir -p $conf/{rules,skills} $wiki/{rules,skills/team} ~/bin
printf '%s/my-wiki\n' '~' > $conf/layer
sum() { sha256sum ~/.agents/AGENTS.md ~/.claude.json ~/.codex/config.toml; }
cat > $wiki/skills.yaml <<'YAML'
skip: [fastapi, grilling]
YAML
echo team-one > $wiki/skills/team/SKILL.md
cat > $wiki/mcp.yaml <<'YAML'
skip: [craft-anything]
linux:
  - name: rea
    server: {name: rea, command: none/run, fallback: echo, args: [from-wiki]}
    script: 'true'
  - name: team-server
    server: {name: team-server, command: none/run, fallback: echo, args: [team]}
    script: 'true'
YAML
printf 'skip: ["codex@openai-codex"]\n' > $wiki/plugins.yaml
echo 'wiki handoffs rule' > $wiki/rules/handoffs.md
echo 'wiki own rule' > $wiki/rules/team.md
: > $wiki/rules/explicit-tools.md
mkdir -p $conf/skills/grilling && echo mine > $conf/skills/grilling/SKILL.md
echo 'machine own rule' > $conf/rules/team.md
run_install
ok 'clean' check
ok 'a later layer adds a skill folder' grep -qx team-one ~/.agents/skills/team/SKILL.md
no 'and skips a shared skill' test -e ~/.agents/skills/fastapi
ok 'which this machine can add back' grep -qx mine ~/.agents/skills/grilling/SKILL.md
ok 'replaces a server' grep -qx from-wiki < <(agent-mcp rea)
ok 'adds one' grep -qx team < <(agent-mcp team-server)
no 'skips one' grep -q craft-anything ~/.claude.json
no 'skips a plugin' grep -q codex@openai-codex ~/.claude/settings.json
rules=~/.agents/AGENTS.md
ok 'rules: replaced' grep -qx 'wiki handoffs rule' $rules
no '  without the shared one' grep -q 'agent-wiki start' $rules
no '  an empty file drops one' grep -q 'Only when asked' $rules
ok '  this machine wins' grep -qx 'machine own rule' $rules
no '  over the wiki' grep -qx 'wiki own rule' $rules
ok '  later layers come after the inlined skills' test "$(grep -n ': ponytail' $rules | cut -d: -f1)" -lt "$(grep -n 'wiki handoffs' $rules | cut -d: -f1)"
ok 'check says which layer won' grep -qx 'mcp.yaml rea: replaced by wiki (was shared)' < <(check)
no 'the layers keep their own folders' test -L $wiki/skills/team -o -L $conf/skills/grilling
echo team-two > $wiki/skills/team/SKILL.md
no 'check: a skill folder changed' check
run_install
ok 'the change arrives' grep -qx team-two ~/.agents/skills/team/SKILL.md
before=$(sum); mv ~/my-wiki ~/away
no 'a missing layer stops the installer' run_install
ok '  and removes nothing' test "$before$(cat ~/.agents/skills/team/SKILL.md)" = "$(sum)team-two"
mv ~/away ~/my-wiki
command rm $conf/layer
run_install
no 'without the layer: its skill goes' test -e ~/.agents/skills/team
ok '  and the shared one is back' test -e ~/.agents/skills/fastapi
printf 'skills:\n    github: a/b\n  - name: x\n' >| $conf/skills.yaml
status=0; broken=$(/usr/bin/python3 -I agents/catalog.py 2>&1) || status=$?
ok 'broken catalog fails' test "$status" = 1
ok 'broken catalog names its file and line' grep -qx '[~]/.config/agents-dotfiles/skills.yaml: line 3, column 3: expected <block end>.*' <<<"$broken"
command rm $conf/skills.yaml
purge

step 'a machine set up before layers keeps what it has, once'
setup before
run_install
state=~/.local/state/agents-dotfiles conf=~/.config/agents-dotfiles
command rm $state/layers
mkdir -p $conf ~/.agents/rules
ln -s /old/agents/house.md ~/.agents/rules/house.md
printf '# my list\nskills:\n  - name: caveman\n    github: a/b\n    revision: "%s"\n    path: x' "$(printf '3%.0s' {1..40})" > $conf/skills.yaml
: > $conf/mcp.yaml
for n in left edited; do
  mkdir -p ~/.agents/skills/$n ~/.local/share/agents-dotfiles/skills/old/$n
  echo $n | tee ~/.agents/skills/$n/SKILL.md > ~/.local/share/agents-dotfiles/skills/old/$n/SKILL.md
done
echo changed >> ~/.agents/skills/edited/SKILL.md
mkdir -p ~/.local/share/agents-dotfiles/skills/"$(printf '3%.0s' {1..40})"/caveman
echo caveman > ~/.local/share/agents-dotfiles/skills/"$(printf '3%.0s' {1..40})"/caveman/SKILL.md
before=$(cd ~ && find . -type f -not -path './.local/bin/*' -exec sha256sum {} + | sort)
no 'check: still to move' check
ok '  changed nothing' test "$before" = "$(cd ~ && find . -type f -not -path './.local/bin/*' -exec sha256sum {} + | sort)"
run_install
ok 'moved' check
ok 'its own list still leaves the rest out' grep -qx '  - ponytail' $conf/skills.yaml
ok '  with its comment' grep -qx '# my list' $conf/skills.yaml
no 'an empty mcp.yaml still means none' grep -q agent-mcp ~/.claude.json
ok 'a skill the repo stopped listing stays' grep -qx left ~/.agents/skills/left/SKILL.md
ok '  now listed by this machine' test -f $conf/skills/left/SKILL.md
ok 'so does an edited one' grep -qx changed ~/.agents/skills/edited/SKILL.md
no 'the old rules link is gone' test -L ~/.agents/rules/house.md
before=$(snapshot); run_install
ok 'a second run changes nothing' test "$before" = "$(snapshot)"
command rm -r $conf/skills/left
run_install
no 'deleting its folder removes it' test -e ~/.agents/skills/left
mkdir -p $conf/skills/left && echo left > $conf/skills/left/SKILL.md
ln -s ../../.agents/skills/left ~/.claude/skills/left  # the user's, so not recorded
run_install
purge
no 'uninstall leaves no dead link' test -L ~/.claude/skills/left

step 'mcp.yaml recipes: run once, recorded, uninstalled when taken out'
setup recipes
cp mcp.yaml ~/mcp.yaml.good
cat >>mcp.yaml <<'YAML'
  - name: marker
    server:
      name: marker
      command: marker/run
      args: []
    skip_if: test -x marker/run
    script: mkdir -p marker && printf '#!/bin/sh\n' > marker/run && chmod +x marker/run
    uninstall: rm -rf marker
YAML
run_install
ok 'recipe ran in the share folder' test -x ~/.local/share/agents-dotfiles/marker/run
ok '  recorded' grep -q '"marker"' ~/.local/state/agents-dotfiles/mcp.json
cp ~/mcp.yaml.good mcp.yaml
no 'check: an entry left mcp.yaml' check
run_install
no 'taken out: uninstalled' test -e ~/.local/share/agents-dotfiles/marker
purge

step 'skills follow skills.yaml: added, moved to a new pin and removed, but never an edited or own one'
setup follow
cp skills.yaml ~/skills.yaml.good
skill() {  # skill <name> <revision digit> [text]: list it at that pin, with its fetched package
  /usr/bin/python3 -I - "$@" <<'PYTHON'
from pathlib import Path
import sys, yaml
name, rev, text = sys.argv[1], sys.argv[2] * 40, (sys.argv[3:] or [sys.argv[2]])[0]
p = Path('skills.yaml')
skills = [s for s in yaml.safe_load(p.read_text())['skills'] if s['name'] != name]
p.write_text(yaml.safe_dump({'skills': [*skills, dict(name=name, github='a/b', revision=rev, path='x')]}))
package = Path.home() / '.local/share/agents-dotfiles/skills' / rev / name
package.mkdir(parents=True, exist_ok=True)
(package / 'SKILL.md').write_text(text + '\n')
PYTHON
}
for n in plain edited unlisted; do skill $n 1; done
skill ponytail 1 old-ponytail
mkdir -p ~/.agents/skills/unlisted ~/.claude/skills/own ~/.agents/skills/linked
echo mine >| ~/.agents/skills/unlisted/SKILL.md
echo mine >| ~/.claude/skills/own/SKILL.md
echo mine >| ~/.agents/skills/linked/SKILL.md
ln -s SKILL.md ~/.agents/skills/linked/link.md
run_install
ok 'clean' check
before=$(snapshot); run_install
ok 'a second run changes nothing' test "$before" = "$(snapshot)"
echo changed >| ~/.agents/skills/edited/SKILL.md
mkdir ~/.agents/skills/plain/__pycache__ && touch ~/.agents/skills/plain/__pycache__/x.pyc
for n in plain edited; do skill $n 2; done
skill ponytail 2 new-ponytail
no 'check: a pin moved' check
run_install
ok 'moved to the new pin' grep -qx 2 ~/.agents/skills/plain/SKILL.md
ok 'edited copy kept' grep -qx changed ~/.agents/skills/edited/SKILL.md
ok 'the rules inline the new version in the same run' grep -qx new-ponytail ~/.agents/AGENTS.md
no '  not the old one' grep -qx old-ponytail ~/.agents/AGENTS.md
ok 'clean after the move' check
cp ~/skills.yaml.good skills.yaml
no 'check: skills left skills.yaml' check
run_install
no 'removed' test -e ~/.agents/skills/plain
no '  and its Claude Code link' test -L ~/.claude/skills/plain
ok 'edited copy kept after removal' grep -qx changed ~/.agents/skills/edited/SKILL.md
ok 'a local skill of the same name kept' grep -qx mine ~/.agents/skills/unlisted/SKILL.md
ok 'a skill never listed kept' grep -qx mine ~/.agents/skills/own/SKILL.md
ok 'clean after the removal' check
before=$(snapshot); run_install
ok 'a second run changes nothing' test "$before" = "$(snapshot)"
mkdir ~/.agents/skills/plain && echo 2 >| ~/.agents/skills/plain/SKILL.md
run_install
ok 'the same skill added by hand later stays' test -f ~/.agents/skills/plain/SKILL.md
command rm -rf ~/.agents/skills/plain ~/.claude/skills/plain
skill plain 1
run_install
ok 'added back' grep -qx 1 ~/.agents/skills/plain/SKILL.md
cp ~/skills.yaml.good skills.yaml
purge
no 'uninstall removes it' test -e ~/.agents/skills/plain
ok 'uninstall keeps the edited one' test -f ~/.agents/skills/edited/SKILL.md
ok '  and puts back the one it adopted' test -f ~/.claude/skills/own/SKILL.md
no '    without leaving its copy' test -e ~/.agents/skills/own

step 'MCP servers follow mcp.yaml in every client'
setup servers
cp mcp.yaml ~/mcp.yaml.good
server() {  # server <argument>: list the servers extra (fallback on PATH) and own-server (the user already has it)
  cat ~/mcp.yaml.good - >| mcp.yaml <<YAML
  - name: extra
    server: {name: extra-one, command: extra/run, fallback: echo, args: [$1]}
    script: 'true'
  - name: own
    server: {name: own-server, command: own/run, fallback: echo, args: []}
    script: 'true'
YAML
}
echo '{"mcpServers": {"own-server": {"command": "/bin/cat", "args": ["-u"]}, "other": {"type": "http", "url": "http://x"}}}' >| ~/.claude.json
server one
run_install
ok 'arguments' grep -qx one < <(agent-mcp extra-one)
ok 'clean' check
server two
no 'check: arguments changed' check
run_install
ok 'new arguments' grep -qx two < <(agent-mcp extra-one)
cat >>~/.codex/config.toml <<'TOML'

[mcp_servers.extra-one.tools.read]
approval_mode = "approve"

# my note
[mcp_servers.mine]
command = "/bin/cat"
TOML
sed -i 's/"own-server_\*": "ask"/"own-server_*": "allow"/' ~/.config/opencode/opencode.jsonc
cp ~/mcp.yaml.good mcp.yaml
no 'check: servers left mcp.yaml' check
run_install
ok 'gone from every client; the user keeps their own' /usr/bin/python3 -I - <<'PY'
import json, tomllib
from pathlib import Path
h = Path.home()
load = lambda p: json.loads((h/p).read_text())
listed = {'rea', 'craft-anything', 'example-test'}  # the last from the step above
claude = load('.claude.json')['mcpServers']
assert set(claude) == listed | {'own-server', 'other'}, claude
assert claude['own-server'] == {'command': '/bin/cat', 'args': ['-u']}, claude
assert set(load('.agents/mcp.json')['mcpServers']) == listed
text = (h/'.codex/config.toml').read_text()
codex = tomllib.loads(text)['mcp_servers']
assert set(codex) == listed | {'mine'}, codex
assert '# my note\n' in text
oc = load('.config/opencode/opencode.jsonc')
assert set(oc['mcp']) == listed, oc
assert not any(k.startswith('extra') for k in oc['permission']), oc
assert oc['permission']['own-server_*'] == 'allow', oc
PY
ok 'clean after the removal' check
before=$(snapshot); run_install
ok 'a second run changes nothing' test "$before" = "$(snapshot)"
server three
run_install
ok 'added back with its new arguments' grep -qx three < <(agent-mcp extra-one)
ok 'clean after adding back' check
/usr/bin/python3 -I - <<'PY'
import json
from pathlib import Path
p = Path.home() / '.claude.json'
d = json.loads(p.read_text())
d['mcpServers']['extra-one'] = {'command': '/bin/cat', 'args': []}
p.write_text(json.dumps(d))
PY
cp ~/mcp.yaml.good mcp.yaml
run_install
ok 'an entry the user replaced stays when its name leaves mcp.yaml' grep -q '"extra-one"' ~/.claude.json
purge
no 'uninstall leaves no launcher entry' grep -rq agent-mcp ~/.claude.json ~/.codex/config.toml ~/.config/opencode

step 'a machine set up by dotfiles before the split'
setup moved
mkdir -p ~/.config/dotfiles ~/.local/state/dotfiles ~/.local/share/dotfiles
mv ~/.local/share/agents-dotfiles/skills ~/.local/share/dotfiles/agent-skills
/usr/bin/python3 -I -c 'import yaml; from pathlib import Path
skills = [s for s in yaml.safe_load(open("skills.yaml"))["skills"] if s["name"] == "caveman"]
Path.home().joinpath(".config/dotfiles/skills.yaml").write_text(yaml.safe_dump({"skills": skills}))'
run_install
ok 'catalog moved' test -f ~/.config/agents-dotfiles/skills.yaml
no '  and still leaves the rest out' test -e ~/.agents/skills/grilling
ok 'fetched skills moved' test -d ~/.local/share/agents-dotfiles/skills
mv ~/.local/state/agents-dotfiles/agents.json ~/.local/state/dotfiles/agents.json  # history where dotfiles kept it
command rm -rf ~/.local/state/agents-dotfiles
run_install
ok 'rollback history moved' test -f ~/.local/state/agents-dotfiles/agents.json
no '  none left behind' test -e ~/.local/state/dotfiles/agents.json
ok 'clean after the move' check
purge
no 'its history still undoes the old install' test -e ~/.codex/config.toml
