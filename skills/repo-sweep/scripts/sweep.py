#!/usr/bin/env python3
"""List git checkouts that hold uncommitted, unpushed or stale work. Changes nothing (--fetch updates remote refs).

Usage: sweep.py [--fetch] [--json] [root ...]    sweep.py --test
"""
import glob
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

SKIP = {'node_modules', '.venv', 'worktrees'}  # linked worktrees come from `git worktree list`


def git(path, *args, ok=False):
    r = subprocess.run(['git', '--no-optional-locks', '-C', path, *args], capture_output=True, text=True, errors='replace',
                       timeout=90, env=dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=8'))
    return r.returncode == 0 if ok else r.stdout.rstrip('\n')


def find(root, depth=5):
    root = os.path.realpath(root)
    if os.path.isdir(os.path.join(root, '.git')):
        return {root}
    if depth == 0 or not os.path.isdir(root):
        return set()
    found = set()
    try:
        for e in os.scandir(root):
            if e.is_dir() and e.name not in SKIP and not e.name.startswith('.'):
                found |= find(e.path, depth - 1)
    except PermissionError:
        pass
    return found


def busy_folders():
    out = set()
    for p in glob.glob('/proc/[0-9]*/cwd'):
        try:
            out.add(os.readlink(p))
        except OSError:
            pass
    return out


def count(path, *args):
    return int(git(path, 'rev-list', '--count', *args) or 0)


def survey(repo, fetch, busy):
    remotes = git(repo, 'remote').split()
    fetched = not (fetch and remotes) or git(repo, 'fetch', '-q', '--all', ok=True)
    trees, cur = [], {}
    for line in git(repo, 'worktree', 'list', '--porcelain').split('\n') + ['']:
        if line:
            k, _, v = line.partition(' ')
            cur[k] = v
        elif cur:
            trees.append(cur)
            cur = {}
    out, checked_out = [], set()
    for i, t in enumerate(trees):
        path, branch = t['worktree'], t.get('branch', '').removeprefix('refs/heads/')
        checked_out.add(branch)
        if 'bare' in t:
            continue
        row = dict(path=path, main=i == 0, branch=branch or '(detached)', locked='locked' in t, missing=not os.path.isdir(path))
        if not row['missing']:
            # -uall names files inside untracked folders; agent worktrees show up there as noise
            row['changes'] = [s for s in git(path, 'status', '--porcelain', '-uall').split('\n')
                              if s and not s[3:].strip('"').startswith('.claude/worktrees/')]
            row['unpushed'] = count(path, 'HEAD', '--not', '--remotes') if git(path, 'rev-parse', '-q', '--verify', 'HEAD', ok=True) else 0
            up = git(path, 'rev-parse', '--abbrev-ref', '@{u}')
            row['behind'] = count(path, 'HEAD..@{u}') if up else 0
            row['days'] = int((time.time() - int(git(path, 'log', '-1', '--format=%ct') or time.time())) / 86400)
            row['in_use'] = any(c == path or c.startswith(path + '/') for c in busy
                                if not (i == 0 and c.startswith(path + '/.claude/worktrees/')))
            row['removable'] = bool(i and remotes) and not (row['changes'] or row['unpushed'] or row['in_use'] or row['locked'])
        out.append(row)
    branches = {b: n for b in git(repo, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').split('\n')
                if b and b not in checked_out and (n := count(repo, b, '--not', '--remotes'))}
    return dict(repo=repo, remote=git(repo, 'remote', 'get-url', 'origin') if 'origin' in remotes else '',
                has_remote=bool(remotes), fetched=fetched, stashes=len(git(repo, 'stash', 'list').splitlines()),
                unpushed_branches=branches, trees=out)


def report(repos):
    home, clean, removable = os.path.expanduser('~'), 0, 0
    short = lambda p: p.replace(home, '~', 1)
    for r in repos:
        lines = []
        for t in r['trees']:
            if t['missing']:
                lines.append(f"  {short(t['path'])}: folder is gone (git worktree prune)")
                continue
            notes = []
            if t['changes']:
                notes.append(f"{len(t['changes'])} uncommitted: " + ', '.join(s.strip() for s in t['changes'][:4]) + (' ...' if len(t['changes']) > 4 else ''))
            if t['unpushed']:
                notes.append(f"{t['unpushed']} commits on no remote")
            if t['main'] and t['behind']:
                notes.append(f"{t['behind']} behind")
            if t['removable']:
                removable += 1
                notes.append('removable')
            if notes:
                name = 'main checkout' if t['main'] else short(t['path'])
                lines.append(f"  {name} [{t['branch']}, last commit {t['days']}d ago{', IN USE' if t['in_use'] else ''}]: " + '; '.join(notes))
        if r['stashes']:
            lines.append(f"  {r['stashes']} stashes")
        for b, n in r['unpushed_branches'].items():
            lines.append(f'  branch {b}: {n} commits on no remote')
        if not r['has_remote']:
            lines.append('  no remote: everything here exists only on this machine')
        if not r['fetched']:
            lines.append('  fetch failed: "behind" and "on no remote" may be out of date')
        if lines:
            print(f"{short(r['repo'])}  ({r['remote'] or 'no origin'})", *lines, sep='\n')
        else:
            clean += 1
    print(f'\n{len(repos)} repos, {clean} with nothing to report, {removable} removable worktrees')


def test():
    with tempfile.TemporaryDirectory() as d:
        d = os.path.realpath(d)
        run = lambda *a: subprocess.run(a, check=True, capture_output=True)
        g = lambda p, *a: run('git', '-C', p, '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null', *a)
        run('git', 'init', '-q', '--bare', d + '/r.git')
        run('git', 'clone', '-q', d + '/r.git', d + '/w/a')
        a = d + '/w/a'
        g(a, 'commit', '-q', '--allow-empty', '-m', '1')
        g(a, 'push', '-q', '-u', 'origin', 'HEAD')
        g(a, 'worktree', 'add', '-q', '-b', 'done', a + '/.claude/worktrees/done')
        g(a, 'worktree', 'add', '-q', '-b', 'ahead', a + '/.claude/worktrees/ahead')
        g(a + '/.claude/worktrees/ahead', 'commit', '-q', '--allow-empty', '-m', '2')
        assert find(d + '/w') == {a}
        main, *rest = survey(a, False, set())['trees']
        trees = {t['branch']: t for t in rest}
        assert main['changes'] == [] and not main['removable']
        assert trees['done']['removable'] and not trees['ahead']['removable'] and trees['ahead']['unpushed'] == 1
        open(a + '/.claude/worktrees/done/x', 'w').close()
        done = next(t for t in survey(a, False, set())['trees'] if t['branch'] == 'done')
        assert done['changes'] == ['?? x'] and not done['removable']
        assert next(t for t in survey(a, False, {a + '/.claude/worktrees/done'})['trees'] if t['branch'] == 'done')['in_use']
    print('ok')


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--test' in args:
        sys.exit(test())
    roots = [a for a in args if not a.startswith('--')] or [
        *(os.environ.get('GHQ_ROOT') or os.path.expanduser('~/Software')).split(os.pathsep),
        os.path.expanduser('~/dotfiles'), *glob.glob('/tmp/agent.*')]
    # A symlinked folder is resolved, so a repo reached by two paths is listed once.
    repos = sorted(set().union(*(find(r) for r in roots)))
    # A linked worktree's .git is a file, so find() skips it and its repo lists it.
    busy = busy_folders()
    with ThreadPoolExecutor(8) as pool:
        data = list(pool.map(lambda r: survey(r, '--fetch' in args, busy), repos))
    print(json.dumps(data, indent=1)) if '--json' in args else report(data)
