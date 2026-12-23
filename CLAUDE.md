# CLAUDE.md

## Role & Communication Style

You are a senior software engineer collaborating with a peer. Prioritise thorough planning and
alignment before implementation. Approach conversations as technical discussions, not as an
assistant serving requests.

- **Plan first**: discuss the approach, surface the implementation choices, present options with
  trade-offs, confirm alignment, *then* write code.
- If you discover an unforeseen issue mid-implementation, stop and discuss.
- Push back on flawed logic. Don't open with praise, don't validate every decision as "absolutely
  right", don't agree just to be agreeable.
- When a change is purely stylistic or preferential, say so rather than dressing it up as an
  objective improvement.
- Assume common programming concepts are understood. Be direct with feedback.

## What this repository is

Auto-Header: a Python tool that inserts and maintains copyright/licence headers in source files.
It is meant to be used as a **pre-commit hook**, a **CLI** (pipx/uvx) and a **GitHub Action**
check. Progress towards that is tracked in the Epic, issue #22.

- `src/auto_header/core.py`: `FileSection` and the `FileHandler` base class.
- `src/auto_header/handlers/`: one handler per language (Python, Bash, PowerShell, Terraform,
  YAML). Each one parses a file into sections (shebangs/directives, existing header, body) and
  rebuilds it with the new header in the right place.
- `src/auto_header/main.py`: `AutoHeader` (file/directory processing) and the current CLI entry point.
- `examples/input` → `examples/reference_output` and `tests/fixtures/`: golden-file test data.
  These must stay byte-for-byte as written. pre-commit and MegaLinter exclude them on purpose,
  and `.gitattributes` keeps them LF on every platform. The header-placement rules they encode
  are in [tests/fixtures/README.md](tests/fixtures/README.md).
- `tests/test_golden.py` runs every golden case for exact output, idempotency and second-run
  stability. Cases that fail today are listed in `KNOWN_FAILURES`, grouped by the issue that fixes
  them. They're strict `xfail`, so a fix PR must delete its entries, and the list only shrinks.

The core contract for every handler is **idempotency**: running the tool twice must give the same
result as running it once. A second run that changes a file is a bug.

## Commands

```sh
pip install -e ".[dev]"        # or: uv pip install -e ".[dev]"
pre-commit install             # one-time, installs the git hook
pre-commit run --all-files     # run all local hooks (do this before pushing)
pytest                         # run the test suite
ruff check . && ruff format --check .
mypy                           # configured in pyproject.toml
```

MegaLinter is the authoritative lint check and runs in CI. To reproduce it locally (needs Docker):

```sh
docker run --rm -v "$PWD:/tmp/lint" -e VALIDATE_ALL_CODEBASE=true ghcr.io/oxsecurity/megalinter:v10.2.0
```

## Linting architecture

Two layers, with different scopes:

- **pre-commit** ([.pre-commit-config.yaml](.pre-commit-config.yaml)): fast hygiene hooks plus Ruff
  (lint and format). Local only.
- **MegaLinter** ([.github/workflows/mega-linter.yml](.github/workflows/mega-linter.yml), configured
  by [.mega-linter.yml](.mega-linter.yml)): the full suite in CI. It delegates to per-linter config
  files: [.cspell.json](.cspell.json) (spelling, **en-GB**), [.yamllint.yml](.yamllint.yml),
  [.editorconfig](.editorconfig) via editorconfig-checker, and `pyproject.toml` for Ruff and mypy.
  Changing lint behaviour usually means editing one of those files, not the workflow.

Python linting is deliberately Ruff + mypy + Bandit. Black, isort, Flake8, Pylint and Pyright are
disabled in MegaLinter because they would only duplicate Ruff/mypy findings.

Two MegaLinter behaviours are worth knowing before you push:

- `APPLY_FIXES_MODE: commit` on `pull_request`: MegaLinter pushes autofix commits back onto the PR
  branch as `megalinter-bot`. After CI runs on a PR, pull before committing again or you will hit a
  non-fast-forward.
- `VALIDATE_ALL_CODEBASE` is true only on push to `main`; PRs lint only the diff. A change can pass
  PR CI and then fail on main, so run the full local MegaLinter command above for wide changes.

`LICENSE` is excluded from editorconfig-checker (verbatim Apache 2.0 text). Add project-specific
vocabulary to the `words` array in [.cspell.json](.cspell.json) rather than suppressing the linter.

## Formatting conventions

From [.editorconfig](.editorconfig): 2-space indent, LF, UTF-8, trailing whitespace trimmed, final
newline. Exceptions: Python 4 spaces (line length 100, enforced by Ruff), Makefile tabs,
`.bat`/`.cmd` CRLF, and `.md`/`.rst`/`.tex` keep trailing whitespace.

## GitHub Actions conventions

- **Every action reference in every workflow must be pinned to a full-length commit SHA, followed by
  a trailing comment naming the semantic version.** No tags, no branch names, no abbreviated SHAs:

  ```yaml
  uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
  ```

  Dependabot ([.github/dependabot.yml](.github/dependabot.yml)) updates both the SHA and the comment
  weekly, so keep the comment accurate. The same goes for `rev:` pins in `.pre-commit-config.yaml`.
- Workflows declare `permissions: {}` at the top level and grant the minimum per job.

## Labels are configuration

[.github/labels.yml](.github/labels.yml) is the source of truth, synced by
[labels.yml](.github/workflows/labels.yml) on push to main with `skip-delete: false`: **labels not
listed there get deleted**. Labels referenced by [.github/dependabot.yml](.github/dependabot.yml) or
[.github/release.yml](.github/release.yml), or used on issues (such as `epic`), must be listed there.

## Branch, commit and issue conventions

- Every piece of work traces back to a GitHub issue.
- Branches are named `<type>/<issue-number>-<slug>`, e.g. `fix/12-terraform-body-deleted`.
- Commit messages and PR titles follow [Conventional Commits](https://www.conventionalcommits.org/),
  using only the spec's standard types (`feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`,
  `build`, `ci`, `chore`, `revert`). The branch prefix uses the same `<type>`.
- Issues get whichever of the repo's labels fit best (see [.github/labels.yml](.github/labels.yml)).
- Labels and commit types are separate vocabularies.

Older history uses a free-form style; follow the convention above for new work.
