"""Install, check or undo the per-user parts of the agent setup. Static files are install.sh's LINKS."""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sys
import tempfile
import tomllib

HOME = Path.home()
SOURCE = Path(__file__).parent
CATALOG = runpy.run_path(str(SOURCE / 'catalog.py'))
CACHE = HOME / '.local/share/agents-dotfiles'  # fetched skills, and MCP packages' relative commands
SHARED = HOME / '.agents'
OC = HOME / '.config/opencode'
CODEX = HOME / '.codex'
CLAUDE = HOME / '.claude'
BIN = HOME / '.local/bin'
STATE = Path(os.getenv('XDG_STATE_HOME', HOME / '.local/state')) / 'agents-dotfiles/agents.json'
LAUNCH = str(BIN / 'agent-mcp')
action = sys.argv[1]
os.umask(0o077)
changes = []
START, END = '<!-- dotfiles:agents -->', '<!-- /dotfiles:agents -->'  # kept from dotfiles: rollback history names them

def read(path):
    return path.read_text() if path.is_file() else None


def atomic(path, text):
    if text is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as f:
        f.write(text)
    os.replace(f.name, path)


def jsonc(text):
    # Mask comments, keeping strings (including URLs) intact.
    def clean(m):
        return m[0] if m[0].startswith('"') else ''
    strings = r'"(?:[^"\\]|\\.)*"'
    text = re.sub(strings + r'|//[^\n]*|/\*.*?\*/', clean, text, flags=re.S)
    return json.loads(re.sub(strings + r'|,(?=\s*[}\]])', clean, text))


def update(path, before, after):
    if before != after:
        if path.is_symlink():
            raise ValueError(f'{path} is a custom link. Merge its settings at the source.')
        changes.append((path, before, after))


def encode(data, original):
    # Keep JSONC comments as a header when a structural change requires reformatting.
    tokens = re.findall(r'"(?:[^"\\]|\\.)*"|//[^\n]*|/\*.*?\*/', original or '', flags=re.S)
    comments = ''.join(t + '\n' for t in tokens if t.startswith('/'))
    return comments + json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def merge(path, edit):
    before = read(path)
    data = jsonc(before) if before is not None else {}
    new = copy.deepcopy(data)
    edit(new)
    if new != data:
        update(path, before, encode(new, before))


def reverse(current, old, new):
    """Undo only our JSON changes, retaining subsequent settings and sign-ins."""
    if current == new:
        return old
    if isinstance(current, dict) and isinstance(new, dict) and isinstance(old, (dict, type(None))):
        for k, v in new.items():
            if k not in current or (old and k in old and old[k] == v):
                continue
            if (not old or k not in old) and current[k] == v:
                del current[k]
            else:
                current[k] = reverse(current[k], (old or {}).get(k), v)
        return current
    if isinstance(current, list) and isinstance(new, list):
        for entry in new:
            if entry not in (old or []) and entry in current:
                current.remove(entry)
        return current
    return current


def rollback(path, history):
    original = current = read(path)
    if path.is_symlink():
        raise ValueError(f'Unexpected symlink: {path}')
    for before, after in reversed(history):
        if current == before or current is None:
            continue
        if current == after:
            current = before
        elif path.suffix in ('.json', '.jsonc'):
            data = reverse(jsonc(current), jsonc(before or '{}'), jsonc(after))
            if not data and before is None:
                current = None
            elif data != jsonc(current):
                current = encode(data, current)
        elif path == CODEX / 'config.toml':
            # Remove our intact sections even when the user appended new projects later.
            for section in re.split(r'(?=^\[mcp_servers\.)', after, flags=re.M):
                if not section.startswith('[mcp_servers.') or section in (before or ''):
                    continue
                if section in current:
                    current = current.replace(section, '', 1)
            for line in after.splitlines(keepends=True):
                if line.startswith(('approval_policy = ', 'project_doc_fallback_filenames = ')) and line not in (before or ''):
                    current = current.replace(line, '', 1)
            tomllib.loads(current)
            if LAUNCH in current and LAUNCH not in (before or ''):
                raise ValueError(f'Review edited MCP entries in {path} before uninstalling')
        else:
            # Undo only the marked block, never a prefix that includes local instructions.
            block = after[after.index(START):after.index(END) + len(END)]
            if block in current:
                if before and START in before:
                    previous = before[before.index(START):before.index(END) + len(END)]
                    current = current.replace(block, previous, 1)
                else:
                    addition = ('\n\n' if before else '') + block + '\n'
                    current = current.replace(addition if addition in current else block, '', 1)
            elif START in current:
                raise ValueError(f'Review edited managed section in {path} before uninstalling')
    update(path, original, current)


def skill_rules(name):
    """A skill's SKILL.md without its frontmatter: a local copy first, then the fetched package."""
    packages = [s['package'] for s in CATALOG['skills'] if s['name'] == name]
    shared = SHARED / 'skills' / name
    local = [] if shared in drops else [copies.get(shared, shared) / 'SKILL.md']  # as this run will leave it
    for p in [*local, *(p / 'SKILL.md' for p in packages)]:
        if p.is_file():
            return re.sub(r'\A---\n.*?\n---\n', '', p.read_text(), flags=re.S).strip()
    return f'The {name} skill is not installed on this machine. Report it.' if packages else None  # None: skipped


# Inlined, not "load the skill": harnesses skip that, and Claude can't invoke i-have-adhd (disable-model-invocation).
STYLE = [('i-have-adhd', 'Always on, from the first reply'),
         ('ponytail', 'On from the moment a coding task begins (writing, fixing, reviewing, choosing dependencies)')]


PRECEDENCE = ('If two rules in this file conflict, follow the later one. '
              "Text outside this managed block is this machine's own and wins over the block.")


def instructions():
    shared = SHARED / 'AGENTS.md'
    start, end = START, END
    style = [f'## {when}: {name}\n\n{text}' for name, when in STYLE if (text := skill_rules(name))]
    shared_rules, own_rules = ([text for layer, text in CATALOG['rules'] if (layer == 'shared') == ours]
                               for ours in (True, False))
    block = '\n\n'.join([start + '\n' + PRECEDENCE, *shared_rules, *style, *own_rules]) + '\n' + end
    for path in [shared, CODEX / 'AGENTS.md', OC / 'AGENTS.md', CLAUDE / 'CLAUDE.md']:
        if path != shared and path.is_symlink() and path.resolve() == shared:
            continue
        before = read(path)
        text = before or ''
        if path != shared and before is None:
            link(path, shared)
            continue
        if path == CLAUDE / 'CLAUDE.md' and '@~/.agents/AGENTS.md' in text.splitlines():
            continue
        if start in text:
            if text.count(start) != 1 or text.count(end) != 1 or text.index(end) < text.index(start):
                raise ValueError(f'Invalid managed section in {path}')
            new = text[:text.index(start)] + block + text[text.index(end) + len(end):]
        else:
            new = text + ('\n\n' if text else '') + block + '\n'
        update(path, before, new)


def link(path, target):
    if path.is_symlink() and path.resolve() == target.resolve():
        return
    if path.is_symlink() or path.exists():
        raise ValueError(f'Conflicting link: {path}')
    links[path] = target


def adopted(name):
    """Was this skill copied from the user's own, which is kept in agent-originals for --uninstall?"""
    return any((originals / (d / 'skills' / name).relative_to(HOME)).exists() for d in (CLAUDE, CODEX, OC))


def fetched(path):
    """Is this installed skill a package this installer fetched, unedited?"""
    if (not path.is_dir() or path.is_symlink() or adopted(path.name)
            or any(p.is_symlink() for p in path.rglob('*'))):
        return False
    packages = [p for p in (CACHE / 'skills').glob(f'*/{path.name}') if p.is_dir()]
    return fingerprint(path) in [state['copies'].get(str(path)), *map(fingerprint, packages)]


def left_catalog(sources):
    """Skills taken out of skills.yaml: remove the unedited copy, leave one that is the user's own."""
    known = {p.name for p in (CACHE / 'skills').glob('*/*') if p.is_dir()} | {Path(p).name for p in state['copies']}
    for name in sorted(known - {s['name'] for s in CATALOG['skills']}):
        if adopted(name):
            continue
        shared = SHARED / 'skills' / name
        clients = [d / 'skills' / name for d in (CLAUDE, CODEX, OC)]
        own = any(p.resolve() != shared.resolve() for p in sources.get(name, []))
        if fetched(shared) and not own:
            drops[shared] = [p for p in clients if p.is_symlink() and p.resolve() == shared.resolve()]
            sources.pop(name, None)
        elif shared.exists():
            kept.append(shared)
        state['copies'].pop(str(shared), None)


def skills():
    sources = {}
    for directory in [SHARED, CLAUDE, CODEX, OC]:
        for f in (directory / 'skills').glob('*/SKILL.md'):
            if not f.parent.name.startswith('.') and f.parent.name != 'synced':
                sources.setdefault(f.parent.name, []).append(f.parent)
    left_catalog(sources)
    packages = {skill['package'] for skill in CATALOG['skills']}  # copied from, never replaced by a link
    for skill in CATALOG['skills']:
        name, package = skill['name'], skill['package']
        if (package / 'SKILL.md').is_file():
            sources.setdefault(name, [package])
            shared = SHARED / 'skills' / name
            if fetched(shared) and fingerprint(shared) != fingerprint(package):
                copies[shared] = package  # the pin moved
        elif (CACHE / 'skills/fetched').is_file() and name not in sources:
            raise ValueError(f'Missing skill package: {name}. Re-run install.sh.')
    for name, paths in sources.items():
        shared = SHARED / 'skills' / name
        source = paths[0]
        if shared.is_symlink() and shared.resolve().is_relative_to(CLAUDE):
            raise ValueError(f'External provider-owned skill: {shared}. Move the source to shared storage.')
        for p in paths[1:]:
            if p.resolve() != source.resolve() and fingerprint(p) != fingerprint(source):
                raise ValueError(f'Skill conflict: {source} and {p}. Reconcile the two copies first.')
        if source != shared:
            if shared.is_symlink() or shared.exists():
                raise ValueError(f'Occupied skill path: {shared}')
            copies[shared] = source
        for p in set(paths + [CLAUDE / 'skills' / name]):
            if p == shared or p in packages or p.is_relative_to(CACHE):
                continue
            if p.is_symlink() and p.resolve() == shared.resolve():
                continue
            if p.is_symlink():
                raise ValueError(f'External skill link: {p}. Keep its source under ~/.agents/skills first.')
            links[p] = shared


def fingerprint(root):
    digest = hashlib.sha256()
    for p in sorted(root.rglob('*')):
        if p.is_symlink():
            raise ValueError(f'Cannot migrate nested symlink {p}')
        if p.is_file() and '__pycache__' not in p.parts:  # running a skill's script is not an edit
            digest.update(str(p.relative_to(root)).encode() + b'\0' + hashlib.sha256(p.read_bytes()).digest())
    return digest.hexdigest()


def providers():
    native = HOME / '.claude.json'
    registry = SHARED / 'mcp.json'
    raw = jsonc(read(native) or '{}').get('mcpServers', {})
    entries = jsonc(read(registry) or '{}').get('mcpServers', {})
    known = state.setdefault('servers', {})  # definitions taken from mcp.yaml; others are the user's
    wrapped = {n for n, s in raw.items() if s.get('command') == LAUNCH}
    gone, back = sorted((wrapped | known.keys()) - CATALOG['servers'].keys()), {}
    for name in gone:
        definition, ours = entries.pop(name, None), known.pop(name, None)
        if name in wrapped and definition and definition != ours and not definition['command'].startswith(f'{CACHE}/'):
            back[name] = definition  # the user's own server, from before mcp.yaml listed it
    enabled = {}
    for name, spec in CATALOG['servers'].items():
        wrapper = {'command': LAUNCH, 'args': [name]}
        source = raw.get(name)
        if source == wrapper:
            source = None
        if source and source.get('type') == 'stdio':
            source = {k: v for k, v in source.items() if k != 'type'}
        program = CACHE / spec['command']
        fallback = shutil.which(spec['fallback']) if spec.get('fallback') else None
        command = str(program) if program.is_file() else fallback
        listed = command and {
            'command': command, 'args': [str(CACHE / arg) if arg.startswith('./') else arg for arg in spec['args']]}
        definition = entries.get(name) or source
        if listed and (not definition or definition == known.get(name)):
            definition = listed
        if definition and definition == listed:
            known[name] = listed
        if not definition:
            continue
        if source and definition != source:
            raise ValueError(f'Conflicting {name} definitions in {native} and {registry}')
        if (set(definition) != {'command', 'args'} or not isinstance(definition['args'], list)
                or not all(isinstance(x, str) for x in definition['args'])
                or not os.path.isabs(definition['command']) or definition['command'] == LAUNCH
                or not os.access(definition['command'], os.X_OK)):
            raise ValueError(f'{name}: expected an executable absolute stdio command with args and no secrets')
        entries[name] = definition
        enabled[name] = wrapper
    if enabled or gone:
        merge(registry, lambda d: d.update(mcpServers=entries))
        merge(native, lambda d: d.update(
            mcpServers={n: s for n, s in raw.items() if n not in gone or n not in wrapped} | back | enabled))
    return enabled


def without_server(text, name):
    """config.toml without [mcp_servers.<name>] and its subtables; comments stay."""
    kept_lines, inside = [], False
    for line in text.splitlines(keepends=True):
        if line.startswith('['):
            inside = bool(re.match(rf'\[mcp_servers\.(?:{re.escape(name)}|"{re.escape(name)}")[.\]]', line))
            if inside and kept_lines and kept_lines[-1] == '\n':
                kept_lines.pop()
        if not inside or line.startswith('#'):
            kept_lines.append(line)
    new = ''.join(kept_lines)
    want = tomllib.loads(text)
    del want['mcp_servers'][name]
    if (tomllib.loads(new) | {'mcp_servers': tomllib.loads(new).get('mcp_servers', {})}) != want:
        raise ValueError(f'Could not take {name} out of {CODEX / "config.toml"}. Remove its section by hand.')
    return new


def adapters(servers):
    conf = CODEX / 'config.toml'
    before = read(conf)
    text = before or ''
    data = tomllib.loads(text)
    for name, entry in data.get('mcp_servers', {}).items():
        if entry.get('command') == LAUNCH and name not in CATALOG['servers']:
            text = without_server(text, name)
    prefix = ''
    for k, default in [('approval_policy', 'on-request'), ('project_doc_fallback_filenames', ['CLAUDE.md'])]:
        if k not in data:
            prefix += f'{k} = {json.dumps(default)}\n'
    for name, entry in servers.items():
        current = data.get('mcp_servers', {}).get(name)
        if current is not None:
            if any(current.get(k) != v for k, v in entry.items()):
                raise ValueError(f'Custom {name} in {conf}. Resolve conflict before migration.')
            continue
        text += f'\n[mcp_servers.{name}]\ncommand = {json.dumps(LAUNCH)}\nargs = ["{name}"]\ndefault_tools_approval_mode = "prompt"\n'
    tomllib.loads(prefix + text)
    update(conf, before, prefix + text)

    def hooks(d):
        # agent-wiki codex records the session's item; project-wiki's wiki hook reads it for the rest
        want = {'SessionStart': (str(BIN / 'agent-wiki') + ' codex', 5)}
        if (BIN / 'wiki').exists():
            want |= {e: (f'{BIN / "wiki"} hook {n}', 30)
                     for e, n in [('UserPromptSubmit', 'prompt'), ('Stop', 'stop'), ('SessionEnd', 'session-end')]}
        for event, (cmd, timeout) in want.items():
            group = d.setdefault('hooks', {}).setdefault(event, [])
            if not any(h.get('command') == cmd for g in group for h in g.get('hooks', [])):
                group.append({'hooks': [{'type': 'command', 'command': cmd, 'timeout': timeout}]})
    if (BIN / 'agent-wiki').exists():  # project-wiki's: without it, Codex gets no wiki hook
        merge(CODEX / 'hooks.json', hooks)

    def opencode(d):
        if not d:
            d['disabled_providers'] = ['anthropic']
        perms = d.setdefault('permission', {})
        for name in [n for n, s in d.get('mcp', {}).items()
                     if s.get('command') == [LAUNCH, n] and n not in CATALOG['servers']]:
            del d['mcp'][name]
            for k in {name + '_*', name.replace('-', '_') + '_*'}:
                if isinstance(perms, dict) and perms.get(k) == 'ask':  # a permission the user changed stays
                    del perms[k]
        if isinstance(perms, dict):
            for k in ['bash', 'external_directory']:
                perms.setdefault(k, 'ask')
            for name in servers:
                perms.setdefault(name + '_*', 'ask')
                perms.setdefault(name.replace('-', '_') + '_*', 'ask')
        for name in servers:
            mcp = d.setdefault('mcp', {})
            cmd = [LAUNCH, name]
            if name in mcp and mcp[name].get('command') != cmd:
                raise ValueError(f'Custom OpenCode {name} entry. Resolve conflict before migration.')
            mcp.setdefault(name, {'type': 'local', 'command': cmd})
    path = OC / 'opencode.jsonc'
    merge(path if path.exists() or not (OC / 'opencode.json').exists() else OC / 'opencode.json', opencode)

    def claude(d):
        d.setdefault('remoteControlAtStartup', True)  # setdefault: a local `false` stays
        d.setdefault('cleanupPeriodDays', 3650)  # Claude Code deletes transcripts after 30 days; Codex keeps its own
        # plugins.yaml: declare each plugin's marketplace and enable it; setdefault keeps a local `false`
        for plugin in CATALOG['claude_plugins']:
            d.setdefault('extraKnownMarketplaces', {}).setdefault(
                plugin['name'].split('@')[1], {'source': {'source': 'github', 'repo': plugin['github']}})
            d.setdefault('enabledPlugins', {}).setdefault(plugin['name'], True)
    merge(CLAUDE / 'settings.json', claude)


def prune():
    """Drop fetched packages skills.yaml no longer pins, so a skill added by hand later is never taken for ours."""
    pins = {s['package'] for s in CATALOG['skills']}
    for p in (CACHE / 'skills').glob('*/*'):
        if p.is_dir() and p not in pins:
            shutil.rmtree(p)
            if not any(p.parent.iterdir()):
                p.parent.rmdir()


def migrate(before):
    """Once, on a machine set up before layers: keep what it has. True if anything was, or (with dry) would be, moved.

    A catalog in ~/.config/agents-dotfiles replaced the repo's, so what it left out becomes its `skip` list. A skill
    the repo stopped listing moves to that folder's skills/, instead of being removed as one that left the catalog."""
    marker, dry = STATE.parent / 'layers', action == 'migration'
    if marker.exists():
        return False
    before, moved, own, skipped = before or STATE.exists(), [], CATALOG['local'], set()
    for filename, key in [('skills.yaml', 'skills'), ('mcp.yaml', 'linux'), ('plugins.yaml', 'claude')]:
        path = own / filename
        if not before or not path.is_file():
            continue
        doc = CATALOG['read'](path)
        names = {e['name'] for e in doc.get(key) or []}
        absent = [e['name'] for e in CATALOG['read'](CATALOG['root'] / filename).get(key) or [] if e['name'] not in names]
        if 'skip' in doc or not absent:
            continue
        text = path.read_text()
        text += ('\n' if text and not text.endswith('\n') else '') + (
            '# Added when this file began to add to the shared list instead of replacing it.\nskip:\n'
            + ''.join(f'  - {name}\n' for name in absent))
        try:
            new = CATALOG['yaml'].safe_load(text)
        except CATALOG['yaml'].YAMLError:
            new = None
        if new != doc | {'skip': absent}:
            raise ValueError(f'{path} now adds to the shared list. Add this to it, then re-run: skip: {absent}')
        moved.append(f'{path}: skip {", ".join(absent)}, so this machine still goes without')
        skipped |= set(absent) if key == 'skills' else set()
        if not dry:
            atomic(path.resolve(), text)  # it may be a link
    listed = {s['name'] for s in CATALOG['skills']} - skipped
    for name in sorted({p.name for p in (CACHE / 'skills').glob('*/*') if p.is_dir()} - listed) if before else []:
        shared, dest = SHARED / 'skills' / name, own / 'skills' / name
        if not fetched(shared) or dest.exists():
            continue
        moved.append(f'{shared}: no longer in the shared list, kept in {dest}')
        if not dry:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(shared, dest)
            state['copies'][str(shared)] = fingerprint(shared)
    for line in moved:
        print('agents: would move' if dry else 'agents: moved', line)
    if not dry:
        if moved and STATE.exists():
            atomic(STATE, json.dumps(state, indent=2) + '\n')
        atomic(marker, '')
    return before


def install():
    skills()  # first: the rules inline two skills as this run leaves them
    instructions()
    servers = providers()
    adapters(servers)
    for path, before, after in changes:
        print('agents: configure', path)
    for path in [*copies, *links]:
        print('agents: share', path)
    for path in drops:
        print('agents: remove', path, '(no longer listed)')
    if action == 'plan':
        return 0
    if action == 'check':
        for name, target in state['links'].items():
            path = Path(name)
            if not path.is_symlink() or path.resolve() != Path(target).resolve() or not path.exists():
                print('agents: missing or changed link', path)
                return 1
        return int(bool(changes or links or copies or drops))
    for path in kept:
        print('agents: kept your own or edited skill', path, '(no longer listed)')
    if changes or links or copies or drops or state != json.loads(read(STATE) or '{}'):
        for path in links:
            if path.exists() and (originals / path.relative_to(HOME)).exists():
                raise ValueError(f'Existing backup for {path}. Resolve before migration.')
        for path, before, after in changes:
            if read(path) != before:
                raise ValueError(f'{path} changed during migration. Retry with clients stopped.')
            state['files'].setdefault(str(path), []).append([before, after])
        for path, source in copies.items():
            if str(path) in state['copies'] or not path.exists():  # --uninstall keeps one that was there before
                state['copies'][str(path)] = fingerprint(source)
        for path, target in links.items():
            state['links'][str(path)] = str(target)
        for path in [p for gone in drops.values() for p in gone]:
            state['links'].pop(str(path), None)
        atomic(STATE, json.dumps(state, indent=2) + '\n')
        for path, source in copies.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=path.parent) as d:
                folder = Path(d) / path.name
                shutil.copytree(source, folder)
                if path.exists():
                    path.rename(Path(d) / 'old')
                folder.rename(path)
        for path, before, after in changes:
            if read(path) != before:
                raise ValueError(f'{path} changed during migration. Retry with clients stopped.')
            atomic(path, after)
        for path, target in links.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                backup = originals / path.relative_to(HOME)
                backup.parent.mkdir(parents=True, exist_ok=True)
                if backup.exists():
                    raise ValueError(f'Backup already exists for {path}')
                path.rename(backup)
            path.symlink_to(os.path.relpath(target, path.parent))
        for path, gone in drops.items():
            for p in gone:
                p.unlink()
            shutil.rmtree(path)
        print('agents: private rollback data in', STATE)
    prune()
    print(f'agents: {len(servers)} MCP adapters. Review the wiki hooks with /hooks in Codex.')
    return 0


def remove():
    if not STATE.exists():
        return
    for name, history in state['files'].items():
        rollback(Path(name), history)
    for path, before, after in changes:
        atomic(path, after)
    for name, target in state['links'].items():
        path = Path(name)
        backup = originals / path.relative_to(HOME)
        if path.is_symlink() and path.resolve() == Path(target).resolve():
            path.unlink()
        if backup.exists() and not os.path.lexists(path):
            backup.rename(path)
    for name, digest in state['copies'].items():
        path = Path(name)
        if path.is_dir() and not path.is_symlink() and fingerprint(path) == digest:
            shutil.rmtree(path)
            for client in [d / 'skills' / path.name for d in (CLAUDE, CODEX, OC)]:
                if client.is_symlink() and client.resolve() == path.resolve():  # made before links were recorded
                    client.unlink()
        elif path.exists():
            print('agents: kept edited skill', path)
    STATE.unlink()
    print('agents: restored pre-install configuration')


if __name__ == '__main__':
    links, copies, drops, kept = {}, {}, {}, []  # drops: skill that left skills.yaml -> its client links
    originals = STATE.parent / 'agent-originals'
    try:
        state = json.loads(read(STATE) or '{"files": {}, "copies": {}, "links": {}}')
        if action == 'remove':
            remove()
        elif action == 'migrate':
            migrate('before' in sys.argv[2:])
        elif action == 'migration':  # what migrate would do; exit 1 if this machine still has to
            sys.exit(migrate(False))
        elif action in ('install', 'check', 'plan'):
            sys.exit(install())
        else:
            sys.exit('expected install, plan, check, migrate, migration or remove')
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        sys.exit(f'agents: {exc}')
