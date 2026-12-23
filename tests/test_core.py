"""Unit tests for FileSection and the FileHandler base class."""

from __future__ import annotations

import pytest

from auto_header.core import FileHandler, FileSection
from auto_header.errors import ValidationError

HEADER = "Copyright Example Ltd, UK 2025"


class LineCommentHandler(FileHandler):
    """Minimal concrete handler using '#' line comments."""

    @property
    def file_extensions(self) -> list[str]:
        return [".x"]

    @property
    def comment_syntax(self) -> dict[str, str]:
        return {"start": "#", "end": ""}

    @property
    def special_patterns(self) -> list[str]:
        return [r"^#!.*"]

    def parse_file_content(self, content: str) -> list[FileSection]:
        return self._parse_hash_comment_lines(content)

    def create_output(self, sections: list[FileSection], new_header: str) -> str:
        return new_header


class BlockCommentHandler(LineCommentHandler):
    @property
    def comment_syntax(self) -> dict[str, str]:
        return {"start": "/*", "end": "*/"}


class VerbatimBodyHandler(LineCommentHandler):
    keep_body_verbatim = True


class ExtraSpecialHandler(LineCommentHandler):
    def is_extra_special_line(self, stripped: str) -> bool:
        return stripped.startswith("set ")


def test_file_section_defaults() -> None:
    section = FileSection("x")
    assert (section.is_special, section.is_copyright, section.is_comment_block) == (
        False,
        False,
        False,
    )


def test_current_file_defaults_to_none() -> None:
    assert LineCommentHandler(HEADER).current_file is None


class TestFormatHeader:
    def test_line_comment_single_line(self) -> None:
        assert LineCommentHandler(HEADER).format_header() == f"# {HEADER}\n"

    def test_line_comment_multi_line(self) -> None:
        handler = LineCommentHandler(f"{HEADER}\nAll rights reserved.")
        assert handler.format_header() == f"# {HEADER}\n# All rights reserved.\n"

    def test_block_comment_single_line(self) -> None:
        assert BlockCommentHandler(HEADER).format_header() == f"/* {HEADER} */\n"

    def test_block_comment_multi_line(self) -> None:
        handler = BlockCommentHandler(f"{HEADER}\nAll rights reserved.")
        assert handler.format_header() == f"/*\n * {HEADER}\n * All rights reserved.\n */\n"

    def test_invalid_header_raises_with_file_context(self) -> None:
        handler = LineCommentHandler("Just some text")
        handler.current_file = "some/file.x"
        with pytest.raises(ValidationError) as excinfo:
            handler.format_header()
        assert excinfo.value.file == "some/file.x"


class TestValidateHeaderContent:
    @pytest.mark.parametrize(
        "header",
        [
            HEADER,
            "Licensed under the Apache License 2.0",
            "Licence: MIT",
        ],
    )
    def test_accepts(self, header: str) -> None:
        LineCommentHandler(HEADER).validate_header_content(header)

    @pytest.mark.parametrize(
        ("header", "message"),
        [
            ("Copyright " + "x" * 2000, "maximum length"),
            ("Hello world", "copyright or license"),
            ("Copyright 2025\ndef foo():", "code-like"),
            ("Copyright 2025 function bar {", "code-like"),
            ('Copyright 2025 resource "aws_vpc"', "code-like"),
            ("Copyright 2025\nimport os", "code-like"),
        ],
    )
    def test_rejects(self, header: str, message: str) -> None:
        with pytest.raises(ValidationError, match=message):
            LineCommentHandler(HEADER).validate_header_content(header)


class TestIsCopyrightText:
    # Only the cases the placement contract agrees with are pinned here. Today the
    # function also matches any text mentioning licence/license, which the contract
    # does not want; header detection rules are being reworked in #16.
    @pytest.mark.parametrize(
        "text",
        [
            "# Copyright Example Ltd, UK 2025",
            "# copyright example ltd, uk 1999",  # same text, different year and case
        ],
    )
    def test_true(self, text: str) -> None:
        assert LineCommentHandler(HEADER).is_copyright_text(text)

    def test_false(self) -> None:
        assert not LineCommentHandler(HEADER).is_copyright_text("# Just a comment")


def test_is_special_line() -> None:
    handler = LineCommentHandler(HEADER)
    assert handler.is_special_line("#!/bin/sh")
    assert handler.is_special_line("  #!/bin/sh  ")
    assert not handler.is_special_line("# comment")


class TestParseCommentBlock:
    def test_collects_consecutive_comment_lines(self) -> None:
        lines = ["# a  ", "  # b", "code", "# c"]
        section, end = LineCommentHandler(HEADER)._parse_comment_block(lines, 0)
        assert end == 1
        assert section.content == "# a\n  # b"  # first line rstripped, rest verbatim
        assert section.is_comment_block
        assert not section.is_copyright

    def test_flags_copyright(self) -> None:
        section, end = LineCommentHandler(HEADER)._parse_comment_block([f"# {HEADER}"], 0)
        assert end == 0
        assert section.is_copyright


class TestParseHashCommentLines:
    def test_splits_specials_comments_and_body_lines(self) -> None:
        content = f"#!/bin/sh\n# {HEADER}\n# more\n\necho hi\n"
        sections = LineCommentHandler(HEADER).parse_file_content(content)
        assert [(s.content, s.is_special, s.is_copyright) for s in sections] == [
            ("#!/bin/sh", True, False),
            (f"# {HEADER}\n# more", False, True),
            ("", False, False),
            ("echo hi", False, False),
        ]

    def test_keep_body_verbatim(self) -> None:
        content = "#!/usr/bin/env python\nx = 1\n\n# not a header\ny = 2  \n"
        sections = VerbatimBodyHandler(HEADER).parse_file_content(content)
        assert [s.content for s in sections] == [
            "#!/usr/bin/env python",
            "x = 1\n\n# not a header\ny = 2  ",
        ]

    def test_extra_special_hook(self) -> None:
        sections = ExtraSpecialHandler(HEADER).parse_file_content("set -e\necho hi\n")
        assert [(s.content, s.is_special) for s in sections] == [
            ("set -e", True),
            ("echo hi", False),
        ]

    def test_empty_content(self) -> None:
        assert LineCommentHandler(HEADER).parse_file_content("") == []
