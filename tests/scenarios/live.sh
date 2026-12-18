# shellcheck shell=bash
# Real upstream skills and MCP packages, no account or model requests. Not in the default run: tests/run.sh live.
step 'real pinned skills and MCP packages, no sign-in'
./install.sh </dev/null
./install.sh --check
/usr/bin/python3 -I - <<'PY'
import json, signal, subprocess as sp
from pathlib import Path
import yaml

home = Path.home()
skills = yaml.safe_load(Path('skills.yaml').read_text())['skills']
for entry in skills:
    skill = home/'.agents/skills'/entry['name']/'SKILL.md'
    assert skill.is_file() and skill.stat().st_size, skill
print(len(skills), 'skills installed')
for entry in (yaml.safe_load(Path('mcp.yaml').read_text())['linux'] or []):
    name = entry['server']['name']
    signal.alarm(60)
    p = sp.Popen(['agent-mcp', name], stdin=sp.PIPE, stdout=sp.PIPE, text=True)
    try:
        msg = {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2024-11-05',
               'capabilities': {}, 'clientInfo': {'name': 'test', 'version': '1'}}}
        p.stdin.write(json.dumps(msg) + '\n')
        p.stdin.flush()
        r = json.loads(p.stdout.readline())
        assert r['result']['serverInfo']
        print(name, 'initialized', r['result']['serverInfo'])
    finally:
        signal.alarm(0)
        p.stdin.close()
        try:
            p.wait(timeout=2)
        except sp.TimeoutExpired:
            p.kill(); p.wait()
PY
./install.sh </dev/null
./install.sh --check
./install.sh --uninstall </dev/null
no 'skill cache removed' test -e ~/.local/share/agents-dotfiles/skills
no 'shared skills removed' test -n "$(find ~/.agents/skills -name SKILL.md -print -quit 2>/dev/null)"
no 'MCP registry removed' test -e ~/.agents/mcp.json
