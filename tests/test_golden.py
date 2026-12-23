"""Golden-file tests: every handler against hand-written expected output.

Each case is an input file plus the exact output Auto-Header must produce. The
placement contract the expected files encode is documented in
tests/fixtures/README.md.

Besides matching the expected output, every case must be idempotent: running
the tool on its own output must change nothing.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

import pytest

from auto_header.main import AutoHeader

REPO = Path(__file__).resolve().parent.parent
FIXTURES = REPO / "tests" / "fixtures"
EXAMPLES = REPO / "examples"
HEADER = "Copyright Example Ltd, UK 2025"

# Cases that fail today, grouped by the issue that will fix them, then by test.
# The xfail markers are strict: once a fix lands its cases XPASS, which fails the
# run until the entry is deleted, so this list can only shrink.
KNOWN_FAILURES: dict[str, dict[str, list[str]]] = {
    "https://github.com/laywill/Auto-Header/issues/9 (Python handler)": {
        "output": [
            "fixtures/python/future_imports.py",
            "fixtures/python/with_header.py",
        ],
        "idempotent": [
            "examples/test.py",
            "fixtures/python/encoding_cookie.py",
            "fixtures/python/shebang.py",
        ],
        "rerun": [
            "examples/test.py",
            "fixtures/python/encoding_cookie.py",
            "fixtures/python/future_imports.py",
            "fixtures/python/shebang.py",
        ],
    },
    "https://github.com/laywill/Auto-Header/issues/10 (Bash handler)": {
        "output": [
            "examples/test.sh",
            "fixtures/bash/no_final_newline.sh",
            "fixtures/bash/with_settings.sh",
        ],
    },
    "https://github.com/laywill/Auto-Header/issues/11 (YAML handler)": {
        "output": [
            "examples/test.yml",
            "fixtures/yaml/directives.yaml",
            "fixtures/yaml/header_before_marker.yaml",
            "fixtures/yaml/multi_doc.yaml",
            "fixtures/yaml/simple.yaml",
            "fixtures/yaml/with_marker.yaml",
        ],
    },
    "https://github.com/laywill/Auto-Header/issues/12 (Terraform handler)": {
        "output": [
            "examples/test.tf",
            "fixtures/terraform/simple.tf",
            "fixtures/terraform/with_header.tf",
            "fixtures/terraform/with_resources.tf",
        ],
        "idempotent": [
            "examples/test.tf",
            "fixtures/terraform/simple.tf",
            "fixtures/terraform/with_header.tf",
            "fixtures/terraform/with_resources.tf",
        ],
        "rerun": [
            "examples/test.tf",
            "fixtures/terraform/simple.tf",
            "fixtures/terraform/with_header.tf",
            "fixtures/terraform/with_resources.tf",
        ],
    },
    "https://github.com/laywill/Auto-Header/issues/13 (PowerShell handler)": {
        "output": [
            "examples/test.ps1",
            "fixtures/powershell/simple.ps1",
            "fixtures/powershell/with_help.ps1",
            "fixtures/powershell/with_requires.ps1",
        ],
        "idempotent": [
            "examples/test.ps1",
            "fixtures/powershell/simple.ps1",
            "fixtures/powershell/with_help.ps1",
            "fixtures/powershell/with_requires.ps1",
        ],
        "rerun": [
            "examples/test.ps1",
            "fixtures/powershell/simple.ps1",
            "fixtures/powershell/with_help.ps1",
            "fixtures/powershell/with_requires.ps1",
        ],
    },
    # Header detection: core.is_copyright_text treats any comment mentioning
    # copyright/licence as the header; the contract only replaces blocks that
    # start with "Copyright". Detection rules are part of #16.
    "https://github.com/laywill/Auto-Header/issues/16 (header detection)": {
        "output": [
            "fixtures/python/invalid_header.py",
        ],
    },
}

TESTS = ("output", "idempotent", "rerun")


@dataclass(frozen=True)
class Case:
    name: str
    source: Path
    expected: Path


def _cases() -> list[Case]:
    cases = [
        Case(f"examples/{src.name}", src, EXAMPLES / "reference_output" / src.name)
        for src in sorted((EXAMPLES / "input").iterdir())
    ]
    for src in sorted(FIXTURES.glob("*/*.*")):
        rel = src.relative_to(FIXTURES).as_posix()
        cases.append(Case(f"fixtures/{rel}", src, src.parent / "expected" / src.name))
    return cases


def _params(test: str) -> list:
    params = []
    for case in _cases():
        marks = []
        for reason, tests in KNOWN_FAILURES.items():
            if case.name in tests.get(test, []):
                # raises=AssertionError: a known case failing some *other* way
                # (crash, recorded tool error) is reported as a real failure.
                marks.append(pytest.mark.xfail(reason=reason, strict=True, raises=AssertionError))
        params.append(pytest.param(case, id=case.name, marks=marks))
    return params


def _read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


@pytest.fixture
def tool() -> AutoHeader:
    return AutoHeader(HEADER, backup_files=False)


def _process(tool: AutoHeader, path: Path) -> bool:
    changed = tool.process_file(str(path))
    if tool.errors:  # pytest.fail is not an AssertionError, so never xfailed
        pytest.fail(f"tool recorded errors: {tool.errors}")
    return changed


def _run(tool: AutoHeader, src: Path, tmp_path: Path) -> Path:
    work = tmp_path / src.name
    shutil.copyfile(src, work)
    _process(tool, work)
    return work


def test_every_input_has_expected_output() -> None:
    missing = [c.name for c in _cases() if not c.expected.is_file()]
    assert not missing, f"no expected output for: {missing}"


def test_known_failures_reference_real_cases() -> None:
    names = {c.name for c in _cases()}
    for reason, tests in KNOWN_FAILURES.items():
        assert set(tests) <= set(TESTS), f"{reason}: unknown test key in {sorted(tests)}"
        for test, cases in tests.items():
            unknown = sorted(set(cases) - names)
            assert not unknown, f"{reason}/{test}: no such case {unknown}"
            assert len(cases) == len(set(cases)), f"{reason}/{test}: duplicate entries"


@pytest.mark.parametrize("case", _params("output"))
def test_output(case: Case, tool: AutoHeader, tmp_path: Path) -> None:
    """First run produces exactly the expected output."""
    work = _run(tool, case.source, tmp_path)
    assert _read(work) == _read(case.expected)


@pytest.mark.parametrize("case", _params("idempotent"))
def test_idempotent(case: Case, tool: AutoHeader, tmp_path: Path) -> None:
    """Running on already-correct output reports no change and changes nothing."""
    work = tmp_path / case.source.name
    shutil.copyfile(case.expected, work)
    changed = _process(tool, work)
    assert _read(work) == _read(case.expected)
    assert changed is False


@pytest.mark.parametrize("case", _params("rerun"))
def test_second_run_is_noop(case: Case, tool: AutoHeader, tmp_path: Path) -> None:
    """Running twice on the input gives the same result as running once."""
    work = _run(tool, case.source, tmp_path)
    first = _read(work)
    _process(tool, work)
    assert _read(work) == first
