"""audit.py: do Claude Code, Codex and OpenCode still get the same rules, skills, MCP servers and wiki hooks?

Read-only, and starts no client or server. install.sh --check asks whether the installer has work to do; this asks
whether what is on the machine, whoever put it there, still matches across clients. `drift` exits 1: something is
broken, or one client has it and another doesn't. `note` doesn't: a local choice another machine won't have."""
from pathlib import Path
import runpy
import sys
import tomllib

sys.argv[1:] = ['check']  # configure.py reads its action on load; it only acts when run as a script
C = runpy.run_path(str(Path(__file__).with_name('configure.py')))
HOME, SHARED, CLAUDE, CODEX, OC, BIN = (C[k] for k in ('HOME', 'SHARED', 'CLAUDE', 'CODEX', 'OC', 'BIN'))
CATALOG, read, jsonc = C['CATALOG'], C['read'], C['jsonc']
found = {'drift': [], 'note': []}


def report(level, text):
    found[level].append(text.replace(str(HOME), '~'))


def rules():
    shared = [p for p in (SHARED / 'rules').glob('*') if p.exists()]
    for p in [*(SHARED / 'rules').glob('*'), *(CLAUDE / 'rules').rglob('*.md')]:
        if not p.exists():
            report('drift', f'rules: {p} is a broken link')
        elif p.is_relative_to(CLAUDE) and not any(p.samefile(s) for s in shared):
            report('drift', f'rules: only Claude Code gets {p}; link it in ~/.agents/rules too')
    text = read(SHARED / 'AGENTS.md') or ''
    start, end = C['START'], C['END']
    if start in text and end in text:
        local = (text[:text.index(start)] + text[text.index(end) + len(end):]).strip()
        if local:
            report('note', f'rules: ~/.agents/AGENTS.md has {len(local)} characters outside the managed block, '
                           'on this machine only')


def skills():
    root = SHARED / 'skills'
    shared = {p.parent.name for p in root.glob('*/SKILL.md')}
    for name in sorted(shared):
        link = CLAUDE / 'skills' / name
        if not (link.exists() and link.samefile(root / name)):
            report('drift', f'skills: Claude Code does not use the shared {name}')
    for client in (CLAUDE, CODEX, OC):
        for p in sorted((client / 'skills').glob('*/SKILL.md')):
            name = p.parent.name
            if name not in shared and not name.startswith('.') and name != 'synced':
                report('drift', f'skills: only {p.parent} has {name}; move it to ~/.agents/skills')
    pins = {s['name']: s['revision'] for s in CATALOG['skills']}
    changed = [n for n in sorted(shared & pins.keys())
               if (p := C['CACHE'] / 'skills' / pins[n] / n).is_dir()
               and C['fingerprint'](p) != C['fingerprint'](root / n)]
    if changed:
        report('note', f'skills: not the version skills.yaml pins: {", ".join(changed)}')
    if extra := sorted(shared - pins.keys()):
        report('note', f'skills: not in skills.yaml: {", ".join(extra)}')


def mcp(codex, opencode):
    clients = {
        'Claude Code': jsonc(read(HOME / '.claude.json') or '{}').get('mcpServers', {}),
        'Codex': codex.get('mcp_servers', {}),
        'OpenCode': opencode.get('mcp', {}),
    }
    on = {c: {n: s for n, s in servers.items() if s.get('enabled', True)} for c, servers in clients.items()}
    for name in sorted(set().union(*on.values())):
        have = [c for c in on if name in on[c]]
        # OpenCode puts the arguments in command
        ours = [c for c in have if C['LAUNCH'] in (on[c][name].get('command'), *(on[c][name].get('command') or [])[:1])]
        if ours and name not in CATALOG['servers']:
            report('drift', f'mcp: {name} cannot start in {", ".join(ours)}: agent-mcp only runs servers in mcp.yaml')
        if len(have) < len(on):
            report('drift' if name in CATALOG['servers'] else 'note', f'mcp: {name} is only in {", ".join(have)}')


def hooks(codex):
    if not (BIN / 'agent-wiki').exists():  # project-wiki's: without it no client has wiki hooks
        return
    path = CODEX / 'hooks.json'
    state = codex.get('hooks', {}).get('state', {})
    for event, groups in jsonc(read(path) or '{}').get('hooks', {}).items():
        key = ''.join('_' + c.lower() if c.isupper() else c for c in event).lstrip('_')
        for g, group in enumerate(groups):
            for h, hook in enumerate(group.get('hooks', [])):
                if not hook.get('command', '').startswith((f'{BIN}/agent-wiki ', f'{BIN}/wiki ')):
                    continue
                entry = state.get(f'{path}:{key}:{g}:{h}', {})
                if not entry.get('enabled', True):
                    report('drift', f'hooks: Codex {event} wiki hook is turned off; turn it on with /hooks')
                elif 'trusted_hash' not in entry:
                    report('drift', f'hooks: Codex {event} wiki hook is not trusted yet; review it with /hooks')


codex = tomllib.loads(read(CODEX / 'config.toml') or '')
opencode = jsonc(read(OC / 'opencode.jsonc') or read(OC / 'opencode.json') or '{}')
rules()
skills()
mcp(codex, opencode)
hooks(codex)
for level, lines in found.items():
    for line in lines:
        print(f'{level:6}{line}')
print(f'audit: {len(found["drift"])} drift, {len(found["note"])} notes')
sys.exit(bool(found['drift']))
