#!/usr/bin/env bash
# tests/lint.sh: the quick checks (seconds, no containers): bash and Python syntax, shellcheck, the repo's catalogs.
# CI runs it; run it before committing too.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
fail=0
check() { local what=$1; shift; if out=$("$@" 2>&1); then echo "ok    $what"; else echo "FAIL  $what"; sed 's/^/    /' <<<"$out"; fail=1; fi; }
mapfile -t sh < <(git ls-files -co --exclude-standard | grep -E '\.sh$')
mapfile -t py < <(git ls-files -co --exclude-standard '*.py')

check "bash syntax" bash -c 'for f; do bash -n "$f" || exit 1; done' _ "${sh[@]}"
if command -v shellcheck >/dev/null; then check "shellcheck (warnings)" shellcheck -S warning -x "${sh[@]}"
else echo "skip  shellcheck (not installed)"; fi
check "python syntax" /usr/bin/python3 -I -c 'import ast, sys; [ast.parse(open(f).read(), f) for f in sys.argv[1:]]' "${py[@]}" agents/agent-mcp
check "repo-sweep self-check" /usr/bin/python3 -I skills/repo-sweep/scripts/sweep.py --test
check "start-coordinator self-check" /usr/bin/python3 -I skills/start-coordinator/scripts/sessions.py --test
check "herdr-teleport self-check" /usr/bin/python3 -I skills/herdr-teleport/scripts/teleport.py --test
check "install.sh --help" bash -c './install.sh --help | grep -q -- --uninstall'
# the repo's catalogs, not this machine's ~/.config/agents-dotfiles copies
check "catalogs load" env HOME=/nonexistent /usr/bin/python3 -I agents/catalog.py
check "mcp.yaml recipe syntax" /usr/bin/python3 -I -c 'import subprocess, yaml
for p in yaml.safe_load(open("mcp.yaml"))["linux"] or []:
    for key in ("skip_if", "script", "uninstall"):
        if p.get(key): subprocess.run(["bash", "-n", "-c", p[key]], check=True)'
exit $fail
