# shellcheck shell=bash
# agents/fetch.py against a local stand-in for github.com: one request for a skill's files, and retries.
step 'a skill with many files'
up=/tmp/up/o/r.git
git init -q /tmp/src && cd /tmp/src || exit 1
mkdir -p skills/many/ref other
echo '# many' >skills/many/SKILL.md; echo '# one' >other/one.md
for i in $(seq 20); do echo "file $i" >"skills/many/ref/$i.md"; done
git add . && git -c user.name=t -c user.email=t@example.invalid commit -qm x
rev=$(git rev-parse HEAD)
mkdir -p "$(dirname $up)" && git clone -q --bare . $up
git -C $up config uploadpack.allowFilter true
git -C $up config uploadpack.allowAnySHA1InWant true
git config --global url.file:///tmp/up/.insteadOf https://github.com/

# fetch.py with a catalog of its own beside it
mkdir -p /tmp/f && cp /repo/agents/fetch.py /tmp/f/
cat >/tmp/f/catalog.py <<PY
skills = [{'name': 'many', 'github': 'o/r', 'revision': '$rev', 'path': 'skills/many'},
          {'name': 'one', 'github': 'o/r', 'revision': '$rev', 'path': 'other/one.md'}]
PY
got=~/.local/share/agents-dotfiles/skills/$rev
GIT_TRACE=/tmp/trace /usr/bin/python3 -I /tmp/f/fetch.py
ok 'every file' test "$(find "$got/many" -type f | wc -l)" = 21
ok 'nothing else' test "$(find "$got/one" -type f | wc -l)" = 1
ok 'a single-file skill' grep -q '# one' "$got/one/SKILL.md"
ok 'one request for the files of each skill' test "$(grep -c 'run_command:.*fetch origin.*--stdin' /tmp/trace)" = 2

step 'a server that is away at first'
command rm -rf ~/.local/share/agents-dotfiles/skills
mv $up $up.away; (sleep 1; mv $up.away $up) &
/usr/bin/python3 -I /tmp/f/fetch.py 2>/dev/null
ok 'tried again' test -f "$got/many/SKILL.md"
