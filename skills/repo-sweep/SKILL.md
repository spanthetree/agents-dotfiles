---
name: repo-sweep
description: Survey every git repo and worktree on this machine for uncommitted changes, unpushed commits, stashes, checkouts behind their remote and worktrees that can go. Use for "what is not committed across my repos", "check all my projects", "clean up old worktrees" or "is everything pushed". Reports first and changes nothing until the user approves. Not for the state of a single repo.
---

# Repo sweep

## 1. Collect

```sh
python3 -I ~/.agents/skills/repo-sweep/scripts/sweep.py --fetch
```

Without `--fetch` it works offline and "behind" may be out of date. `--json` gives every field. It covers the folders in
`$GHQ_ROOT` (`~/Software` when unset), `~/dotfiles` and `/tmp/agent.*`; name other folders as arguments to replace those. It leaves out
`.claude/worktrees/` noise and never changes files, branches or commits. It does not see other machines.

## 2. Judge

For each checkout with changes, read the diff (`git -C <path> diff`, and the untracked files' names) and find out whose work it is: the branch name, `git log`,
and the project wiki's handoff where the `wiki` command exists. Then sort into:

- **Finished:** complete, just not committed or pushed.
- **In progress:** a session or handoff still owns it. `IN USE` means a process is running in that folder. Leave it alone.
  On a main checkout it is often only the idle Remote Control server (`claude`), so judge by the changes there.
- **Leftover:** already on the default branch in another form, generated or obsolete. Say how you know. A squash merge leaves commits that
  look unpushed: compare the content with the default branch, and on GitHub also
  check the PR with `gh pr list --state all --head <branch>`.
- **Unclear:** ask.

`removable` in the output is a candidate: clean, nothing unpushed, no process in it. An idle session can still own it, so check
its age and any handoff before suggesting removal.

## 3. Report

First line: how many need attention. Then a table, most at risk first (work that exists only on this machine), with repo, state and suggested action.
Count the clean ones in one line. Don't show file contents that may hold secrets, and warn about untracked `.env` or key files.

End with one question that names the exact actions, so that one answer can approve them.

## 4. Act, only on what the user approved

- Commit per repo, with that repo's rules (branch, changelog, checks). Stage files by name, never `git add -A`. If a repo's docs say
  that merging or tagging publishes a release, a push to a branch is the limit.
- Leave a project wiki to its own `wiki handoff`, which commits it.
- Remove a worktree with `git worktree remove <path>`, without `--force`: if git refuses, something is still there. Delete its branch with `git branch -d`, not `-D`.
- Never stash, reset, clean or discard. Deleting unpushed work needs a yes that names it.

If the user asked at the start to commit and push everything, that covers finished work. Deletions, in-progress and unclear work still need an answer.

Run the script again at the end and report what is left.
