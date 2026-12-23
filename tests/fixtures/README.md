# Golden-file fixtures

Each `<language>/<name>.<ext>` is an input file and `<language>/expected/<name>.<ext>` is the
exact output Auto-Header must produce for it, using the header
`Copyright Example Ltd, UK 2025`. `examples/input` → `examples/reference_output` follows the same
rules. The cases are run by [`tests/test_golden.py`](../test_golden.py), which also checks that
running the tool on an expected output changes nothing (idempotency).

These files are test data: pre-commit and MegaLinter deliberately skip them, and
`.gitattributes` keeps them LF on every platform. Edit them by hand and review the diff.

## Placement contract

1. **Preamble stays first.** Lines that have to stay at the very top keep their place and order:
   - a shebang (`#!…`) on the first line, in any language
   - Python: an encoding cookie (`# -*- coding: … -*-`) straight after it
   - PowerShell: leading `#Requires` and `using` lines
   - YAML: leading `%YAML`/`%TAG` directives and the first `---` document marker
2. **Then the header**, in the language's comment style (`#` for Python, Bash and YAML;
   `/* … */` for Terraform; `<# … #>` for PowerShell). There's one blank line between the
   preamble and the header, except directly after YAML's `---`.
3. **Then one blank line, then the rest of the file verbatim**, with any blank lines that led the
   body dropped.
4. **An existing header is replaced, not duplicated.** An existing header is the first comment
   block after the preamble whose text starts with `Copyright` (case-insensitive). The whole block
   goes, along with the blank lines after it. Other leading comments, such as a PSScriptInfo
   block or a comment that merely mentions copyright (`python/invalid_header.py`), are kept, and
   the header goes above them.
5. **Nothing else moves.** Bash `set` lines, Python `from __future__` imports and docstrings,
   PowerShell help blocks and `param()` all stay where they are, after the header. Comments may
   legally come before every one of them.
6. **Line endings and the final newline are preserved.**

Year handling (keeping or extending an existing year) is not part of this contract yet; see #16.
