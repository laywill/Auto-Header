"""Unit tests for the error hierarchy."""

from __future__ import annotations

import pytest

from auto_header.errors import (
    AutoHeaderError,
    ConfigurationError,
    ErrorLevel,
    FileOperationError,
    ParseError,
    ValidationError,
)


@pytest.mark.parametrize(
    ("cls", "level", "code"),
    [
        (ValidationError, ErrorLevel.ERROR, "E001"),
        (ParseError, ErrorLevel.ERROR, "E002"),
        (FileOperationError, ErrorLevel.FATAL, "E003"),
        (ConfigurationError, ErrorLevel.FATAL, "E004"),
    ],
)
def test_subclass_level_and_code(cls: type[AutoHeaderError], level: ErrorLevel, code: str) -> None:
    err = cls("boom")  # type: ignore[call-arg]
    assert isinstance(err, AutoHeaderError)
    assert (err.level, err.code, str(err)) == (level, code, "boom")


def test_to_dict() -> None:
    err = ValidationError("bad header", file="a.py", line=3, context={"k": "v"})
    assert err.to_dict() == {
        "level": "ERROR",
        "code": "E001",
        "message": "bad header",
        "file": "a.py",
        "line": 3,
        "context": {"k": "v"},
    }


def test_context_defaults_to_empty_dict() -> None:
    assert ParseError("x").context == {}
