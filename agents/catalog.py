"""Read the rules, skill sources, MCP servers and agent plugins from up to three layers, without user settings.

Later layers win, by name: this repo, then `agents/` in the repo ~/.config/agents-dotfiles/layer names (a private wiki,
say), then ~/.config/agents-dotfiles itself. Run as a script, it prints what the later layers change."""
from pathlib import Path
import re

import yaml


root = Path(__file__).resolve().parents[1]
packages_dir = Path.home() / '.local/share/agents-dotfiles/skills'  # fetch.py's: <revision>/<name>
local = Path.home() / '.config/agents-dotfiles'
notes = []


def shown(path):
    return str(path).replace(str(Path.home()), '~', 1)


def checked_names(entries, filename, pattern=r'[a-z0-9][a-z0-9_-]*'):
    found = set()
    for entry in entries:
        name = entry['name']
        if not re.fullmatch(pattern, name) or name in found:
            raise ValueError(f'{filename}: invalid or duplicate name {name}')
        found.add(name)


def relative(path):
    return path and not path.startswith(('/', '-')) and '..' not in Path(path).parts


def find_layers():
    found = [('shared', root)]
    pointer = local / 'layer'
    if pointer.is_file():
        repo = Path(pointer.read_text().strip() or '/nonexistent').expanduser()
        if not repo.is_dir():  # stop: going on without it would remove everything it lists
            raise SystemExit(f'{shown(pointer)} names {shown(repo)}, which is not there. Clone it again, or delete '
                             f'{shown(pointer)} to go without it. Nothing was changed.')
        found.append(('wiki', repo / 'agents'))
    return [*found, ('machine', local)]


layers = find_layers()


def read(path):
    if not path.is_file():
        return {}
    try:
        return yaml.safe_load(path.read_text()) or {}
    except yaml.YAMLError as e:  # one line naming the file, not a parser traceback
        mark = getattr(e, 'problem_mark', None)
        where = f': line {mark.line + 1}, column {mark.column + 1}' if mark else ''
        raise SystemExit(f'{shown(path)}{where}: {getattr(e, "problem", None) or e}') from None


def put(found, layer, what, name, entry):
    """Add an entry, or drop the name when entry is None. A replaced entry moves to its new layer's place."""
    old = found.pop(name, None)
    if entry is not None:
        found[name] = (layer, entry)
    if layer != 'shared':
        did = ('skipped' if entry is None else 'replaced') if old else 'skipped, but no earlier layer has it' \
            if entry is None else 'added'
        notes.append(f'{what} {name}: {did} by {layer}' + (f' (was {old[0]})' if old else ''))


def merged(filename, key, pattern=r'[a-z0-9][a-z0-9_-]*'):
    found = {}
    for layer, folder in layers:
        doc = read(folder / filename)
        entries, skip = doc.get(key) or [], doc.get('skip') or []
        if not isinstance(skip, list):
            raise SystemExit(f'{shown(folder / filename)}: skip must be a list of names')
        if key == 'skills':  # a folder in skills/ needs no entry; with one, the entry's pin is used
            listed = {e['name'] for e in entries}
            entries = entries + [{'name': p.parent.name, 'package': p.parent}
                                 for p in sorted((folder / 'skills').glob('*/SKILL.md')) if p.parent.name not in listed]
        checked_names(entries, shown(folder / filename), pattern)
        for name in skip:
            put(found, layer, filename, name, None)
        for entry in entries:
            put(found, layer, filename, entry['name'], entry)
    return [entry for _, entry in found.values()]


def merged_rules():
    """rules/<name>.md in each layer: the same name replaces, and an empty file drops the rule."""
    found = {}
    for layer, folder in layers:
        for path in sorted((folder / 'rules').glob('*.md')):
            put(found, layer, 'rule', path.stem, path.read_text().strip() or None)
    return list(found.values())  # (layer, text)


rules = merged_rules()
skills = merged('skills.yaml', 'skills')
for skill in skills:
    if 'package' in skill:
        continue
    if not (re.fullmatch(r'[\w.-]+/[\w.-]+', skill['github'])
            and re.fullmatch('[0-9a-f]{40}', skill['revision']) and relative(skill['path'])):
        raise ValueError(f"skills.yaml: invalid source for {skill['name']}")
    skill['package'] = packages_dir / skill['revision'] / skill['name']

packages = merged('mcp.yaml', 'linux')
checked_names([p['server'] for p in packages], 'mcp.yaml')
servers = {p['server']['name']: p['server'] for p in packages}
for name, server in servers.items():
    if not (relative(server['command']) and isinstance(server['args'], list)
            and all(isinstance(v, str) and (not v.startswith('./') or relative(v)) for v in server['args'])):
        raise ValueError(f'mcp.yaml: invalid command or arguments for {name}')

claude_plugins = merged('plugins.yaml', 'claude', r'[a-z0-9][\w-]*@[a-z0-9][\w-]*')
for plugin in claude_plugins:
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', plugin['github']):
        raise ValueError(f"plugins.yaml: invalid claude plugin {plugin['name']}")

if __name__ == '__main__':
    for note in notes:
        print(note)
