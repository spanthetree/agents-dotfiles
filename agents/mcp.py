#!/usr/bin/python3 -I
"""mcp.py install|check|remove: run mcp.yaml's package recipes (skip_if, script, uninstall) for its MCP servers.

Each recipe runs in bash from ~/.local/share/agents-dotfiles, where a server's relative command lives. Names installed
here are recorded in ~/.local/state/agents-dotfiles/mcp.json, so remove (and a later install, for an entry taken out
of mcp.yaml) uninstalls only what this script installed."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

SHARE = Path.home() / '.local/share/agents-dotfiles'
STATE = Path(os.getenv('XDG_STATE_HOME', Path.home() / '.local/state')) / 'agents-dotfiles/mcp.json'


def sh(script):
    return script and subprocess.run(['bash', '-c', script], cwd=SHARE).returncode == 0


def main(action):
    entries = {p['name']: p for p in runpy.run_path(str(Path(__file__).with_name('catalog.py')))['packages']}
    mine = json.loads(STATE.read_text()) if STATE.is_file() else {}  # name: its uninstall recipe
    SHARE.mkdir(parents=True, exist_ok=True)
    bad = 0
    gone = mine if action == 'remove' else {n: u for n, u in mine.items() if n not in entries}
    for name, uninstall in list(gone.items()):
        if action == 'check':
            print(f'mcp: {name} left mcp.yaml; install removes it')
            bad = 1
        elif sh(uninstall) or not uninstall:
            print(f'mcp: removed {name}')
            del mine[name]
        else:
            print(f'mcp: {name}: uninstall failed', file=sys.stderr)
            bad = 1
    if action != 'remove':
        for name, p in entries.items():
            if sh(p['skip_if']) if p.get('skip_if') else name in mine:  # no skip_if: installed once is enough
                continue
            if action == 'check':
                print(f'mcp: {name} not installed')
                bad = 1
            elif sh(p.get('script', 'false')):
                print(f'mcp: installed {name}')
                mine[name] = p.get('uninstall', '')
            else:
                print(f'mcp: {name}: install failed', file=sys.stderr)
                bad = 1
    if action != 'check':
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(mine, indent=2) + '\n')
    return bad


if __name__ == '__main__':
    if sys.argv[1:] not in (['install'], ['check'], ['remove']):
        sys.exit(__doc__.splitlines()[0])
    sys.exit(main(sys.argv[1]))
