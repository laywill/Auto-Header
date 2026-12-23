# Golden-file fixtures

Each `<language>/<name>.<ext>` is an input file and `<language>/expected/<name>.<ext>` is the
exact output Auto-Header must produce for it, using the header
`Copyright Example Ltd, UK 2025`. `examples/input` → `examples/reference_output` follows the same
rules. The cases are run by [`tests/test_golden.py`](../test_golden.py), which also checks that
running the tool on an expected output changes nothing (idempotency).

These files are test data: pre-commit and MegaLinter deliberately skip them, and
`.gitattributes` keeps them LF on every platform. Edit them by hand and review the diff.

## Placement contract

1. **Preamble stays first.** Lines that must open the file keep their place and order. The
   preamble only exists at the very start of the file: a comment or a blank line ends it.
   - a shebang (`#!…`) on line 1, in any language (`bash/shebang.sh`, `python/shebang.py`)
   - Python: an encoding cookie (`# -*- coding: … -*-`) on line 1, or on line 2 after a shebang,
     as PEP 263 requires (`python/encoding_cookie.py`)
   - PowerShell: leading `#Requires` and `using` lines (`powershell/with_requires.ps1`)
   - YAML: leading `%YAML`/`%TAG` directives and the first `---` document marker
     (`yaml/directives.yaml`, `yaml/with_marker.yaml`). If a comment comes before the `---`,
     there is no preamble: the header goes at the top and the `---` stays in the body
     (`yaml/header_before_marker.yaml`).
2. **Then the header**, in the language's comment style (`#` for Python, Bash and YAML;
   `/* … */` for Terraform; `<# … #>` for PowerShell). There's one blank line between the
   preamble and the header, except directly after YAML's `---`.
3. **Then one blank line, then the rest of the file verbatim**, with any blank lines that led the
   body dropped.
4. **An existing header is replaced, not duplicated.** An existing header is the first comment
   block after the preamble whose text starts with `Copyright` (case-insensitive).
   - The **whole block** is replaced, along with the blank lines after it. That includes any extra
     lines such as `Licensed under Apache 2.0` (`bash/with_header.sh`). The configured header is
     the single source of truth, so put licence text in it if you want it kept.
   - Other leading comments are kept, and the header goes above them. Examples are a PSScriptInfo
     block, or a comment that merely mentions copyright (`python/invalid_header.py`).
5. **Nothing else moves.** Bash `set` lines, Python `from __future__` imports and docstrings,
   PowerShell help blocks and `param()` all stay where they are, after the header. Comments may
   legally come before every one of them.
6. **Line endings are preserved**: a file containing CRLF stays CRLF, anything else is LF (#25).
   **The final newline is preserved too**: a file without one doesn't gain one
   (`bash/no_final_newline.sh`).
7. **An empty file** gets just the header and a newline (`python/empty.py`).

Year handling (keeping or extending an existing year) and configurable header detection are not
part of this contract yet; see #16.
