"""Unit tests for AutoHeader file/directory processing and the CLI entry point."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from auto_header.errors import ConfigurationError, ErrorLevel, FileOperationError
from auto_header.main import AutoHeader, main

HEADER = "Copyright Example Ltd, UK 2025"


def write(path: Path, text: str) -> Path:
    path.write_bytes(text.encode("utf-8"))
    return path


def read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


@pytest.fixture
def tool() -> AutoHeader:
    return AutoHeader(HEADER, backup_files=False)


def test_empty_header_is_rejected() -> None:
    with pytest.raises(ConfigurationError):
        AutoHeader("   ")


def test_handlers_registered_for_supported_extensions(tool: AutoHeader) -> None:
    assert set(tool.handlers) >= {".py", ".sh", ".ps1", ".tf", ".yml", ".yaml"}


def test_should_ignore() -> None:
    tool = AutoHeader(HEADER, ignore_patterns=["*.txt", "build/*"])
    assert tool.should_ignore("notes.txt")
    assert tool.should_ignore("build/x.py")
    assert not tool.should_ignore("src/x.py")


def test_ignored_file_is_untouched(tmp_path: Path) -> None:
    tool = AutoHeader(HEADER, ignore_patterns=["*skip.py"], backup_files=False)
    path = write(tmp_path / "skip.py", "x = 1\n")
    assert tool.process_file(str(path)) is False
    assert read(path) == "x = 1\n"


def test_unknown_extension_is_untouched(tool: AutoHeader, tmp_path: Path) -> None:
    path = write(tmp_path / "notes.txt", "hello\n")
    assert tool.process_file(str(path)) is False
    assert read(path) == "hello\n"


def test_adds_header(tool: AutoHeader, tmp_path: Path) -> None:
    path = write(tmp_path / "a.sh", "echo hi\n")
    assert tool.process_file(str(path)) is True
    assert read(path) == f"# {HEADER}\n\necho hi\n"


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_line_endings_are_preserved(tool: AutoHeader, tmp_path: Path, newline: str) -> None:
    """Regression test for #25: never translate line endings, on any OS."""
    path = write(tmp_path / "a.sh", f"#!/bin/bash{newline}echo hi{newline}")
    tool.process_file(str(path))
    expected = f"#!/bin/bash{newline}{newline}# {HEADER}{newline}{newline}echo hi{newline}"
    assert read(path) == expected


def test_crlf_file_with_matching_header_is_untouched(tool: AutoHeader, tmp_path: Path) -> None:
    content = f"# {HEADER}\r\n\r\necho hi\r\n"
    path = write(tmp_path / "a.sh", content)
    assert tool.process_file(str(path)) is False
    assert read(path) == content


def test_mixed_line_endings_become_crlf(tool: AutoHeader, tmp_path: Path) -> None:
    path = write(tmp_path / "a.sh", "echo a\r\necho b\n")
    tool.process_file(str(path))
    assert read(path) == f"# {HEADER}\r\n\r\necho a\r\necho b\r\n"


def test_backup_is_written_when_enabled(tmp_path: Path) -> None:
    path = write(tmp_path / "a.sh", "echo hi\n")
    AutoHeader(HEADER).process_file(str(path))
    assert read(tmp_path / "a.sh.bak") == "echo hi\n"


def test_backup_failure_is_fatal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr("shutil.copy2", fail)
    path = write(tmp_path / "a.sh", "echo hi\n")
    tool = AutoHeader(HEADER)
    with pytest.raises(FileOperationError, match="disk full"):
        tool.process_file(str(path))
    assert tool.errors[0]["code"] == "E003"


def test_invalid_header_is_recorded_not_raised(tmp_path: Path) -> None:
    tool = AutoHeader("Not a header", backup_files=False)
    path = write(tmp_path / "a.sh", "echo hi\n")
    assert tool.process_file(str(path)) is False
    assert read(path) == "echo hi\n"
    assert tool.errors[0]["code"] == "E001"
    assert tool.errors[0]["file"] == str(path)


def test_unexpected_error_is_recorded(tool: AutoHeader, tmp_path: Path) -> None:
    path = write(tmp_path / "a.sh", "")
    path.write_bytes(b"\xff\xfe not utf-8")
    assert tool.process_file(str(path)) is False
    assert tool.errors[0]["context"]["error_type"] == "UnicodeDecodeError"


def test_current_file_is_reset_after_processing(tool: AutoHeader, tmp_path: Path) -> None:
    path = write(tmp_path / "a.sh", "echo hi\n")
    tool.process_file(str(path))
    assert tool.handlers[".sh"].current_file is None


def test_error_report(tmp_path: Path) -> None:
    tool = AutoHeader("Not a header", backup_files=False)
    tool.process_file(str(write(tmp_path / "a.sh", "echo hi\n")))
    report = tool.get_error_report()
    assert report["total_errors"] == 1
    assert report["by_level"][ErrorLevel.ERROR.value] == 1
    assert report["by_level"][ErrorLevel.FATAL.value] == 0


def test_process_directory(tool: AutoHeader, tmp_path: Path) -> None:
    write(tmp_path / "a.sh", "echo hi\n")
    (tmp_path / "sub").mkdir()
    write(tmp_path / "sub" / "b.py", "x = 1\n")
    write(tmp_path / "sub" / "c.txt", "text\n")
    assert tool.process_directory(str(tmp_path)) == {"processed": 3, "modified": 2, "skipped": 1}


def test_main_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    path = write(tmp_path / "a.sh", "echo hi\n")
    monkeypatch.setattr(
        sys, "argv", ["auto-header", "--directory", str(tmp_path), "--header", HEADER]
    )
    main()
    assert read(path).startswith(f"# {HEADER}\n")
    assert "Files modified: 1" in capsys.readouterr().out
