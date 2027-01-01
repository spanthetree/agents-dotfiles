# Development

## Checks

- `tests/lint.sh`: bash and Python syntax, shellcheck, the repo's catalogs and `mcp.yaml`'s recipe syntax. Seconds;
  run it before every commit.
- `tests/run.sh [-i image] [-j n] [-v] [scenario]`: each scenario in fresh `ubuntu:24.04` and `ubuntu:26.04` containers (needs
  docker). `agents` runs offline fixtures: fresh installs, existing settings and credentials, conflicts, rollback,
  catalog changes, recipes and the move from dotfiles' layout. `fetch` downloads
  skills from a local stand-in for GitHub: one request each, and retries. `live` (not in the default run) downloads the real
  skills and MCP packages, starts each server without calling tools, and uninstalls. None needs an account. `-j`
  sets how many run at once (default: half the processors).
- CI (`.github/workflows/checks.yml`) runs on every pull request and on `main`: lint, every scenario on both images, and gitleaks
  over the whole history.

## Releasing

Semver: a new feature is minor, a fix is patch, a change that needs manual steps on existing machines is major.

1. Add a `## [X.Y.Z] - date` section to `CHANGELOG.md`, and its compare link at the bottom.
2. Commit, then `git tag -a vX.Y.Z -m vX.Y.Z && git push && git push --tags`.
3. `gh release create vX.Y.Z --title vX.Y.Z --notes-file <the section> --verify-tag --latest`.
