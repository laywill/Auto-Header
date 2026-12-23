import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from .errors import ValidationError


@dataclass
class FileSection:
    """Represents a section of file content with metadata."""

    content: str
    is_special: bool = False
    is_copyright: bool = False
    is_comment_block: bool = False


class FileHandler(ABC):
    """Base class for language-specific file handlers."""

    def __init__(self, header_text: str):
        self.header_text = header_text
        # Path of the file being processed, set by the caller for error context.
        self.current_file: Optional[str] = None
        self._compile_patterns()

    @property
    @abstractmethod
    def file_extensions(self) -> list[str]:
        """List of file extensions this handler supports."""
        pass

    @property
    @abstractmethod
    def comment_syntax(self) -> dict[str, str]:
        """Comment syntax for this language."""
        pass

    @property
    def special_patterns(self) -> list[str]:
        """Regex patterns for special lines (e.g., shebangs)."""
        return []

    def _compile_patterns(self) -> None:
        """Compile regex patterns for performance."""
        self.compiled_patterns = [re.compile(pattern) for pattern in self.special_patterns]

    def format_header(self) -> str:
        """Validate the header text and format it with appropriate comment markers."""
        try:
            self.validate_header_content(self.header_text)
        except ValidationError as e:
            e.file = self.current_file  # Add file context if available
            raise

        start, end = self.comment_syntax["start"], self.comment_syntax["end"]
        header_lines = self.header_text.splitlines()

        if end:  # Multi-line comment style
            if len(header_lines) == 1:
                return f"{start} {header_lines[0]} {end}\n"
            else:
                formatted_lines = [f"{start}"]
                formatted_lines.extend(f" * {line}" for line in header_lines)
                formatted_lines.append(f" {end}")
                return "\n".join(formatted_lines) + "\n"
        else:  # Single-line comment style
            return "\n".join(f"{start} {line}" for line in header_lines) + "\n"

    # When True, `_parse_hash_comment_lines` keeps everything from the first
    # body line onwards as one section; otherwise body lines are kept one by one.
    keep_body_verbatim = False

    def is_extra_special_line(self, stripped: str) -> bool:
        """Hook for handlers with special lines not expressible as `special_patterns`."""
        return False

    def _parse_hash_comment_lines(self, content: str) -> list[FileSection]:
        """Shared parser for languages whose comments start with '#'.

        Splits content into special lines (shebangs, directives), comment blocks
        (flagged when they look like a copyright header) and body content.
        """
        lines = content.splitlines()
        sections: list[FileSection] = []

        i = 0
        while i < len(lines):
            line = lines[i].rstrip()
            stripped = line.strip()

            if self.is_special_line(line) or self.is_extra_special_line(stripped):
                sections.append(FileSection(line, is_special=True))
            elif stripped.startswith("#"):
                section, i = self._parse_comment_block(lines, i)
                sections.append(section)
            elif self.keep_body_verbatim:
                sections.append(FileSection("\n".join(lines[i:])))
                break
            else:
                # Content and empty lines are preserved line by line
                sections.append(FileSection(line))

            i += 1

        return sections

    def _parse_comment_block(
        self, lines: list[str], start: int, prefix: str = "#"
    ) -> tuple[FileSection, int]:
        """Collect the run of consecutive comment lines beginning at ``start``.

        Returns the comment section and the index of the last line consumed.
        """
        end = start
        while end + 1 < len(lines) and lines[end + 1].strip().startswith(prefix):
            end += 1
        text = "\n".join([lines[start].rstrip(), *lines[start + 1 : end + 1]])
        is_copyright = self.is_copyright_text(text)
        section = FileSection(text, is_comment_block=True, is_copyright=is_copyright)
        return section, end

    def is_special_line(self, line: str) -> bool:
        """Check if a line matches any special patterns."""
        return any(pattern.match(line.strip()) for pattern in self.compiled_patterns)

    def is_copyright_text(self, text: str) -> bool:
        """Check if text contains copyright or license information."""
        normalized = re.sub(r"\s+", " ", text.lower())
        target = re.sub(r"\s+", " ", self.header_text.lower())
        if re.sub(r"\d{4}", "0000", normalized) == re.sub(r"\d{4}", "0000", target):
            return True
        return any(word in normalized for word in ["copyright", "license", "licence"])

    @abstractmethod
    def parse_file_content(self, content: str) -> list[FileSection]:
        """Parse file content into sections."""
        pass

    @abstractmethod
    def create_output(self, sections: list[FileSection], new_header: str) -> str:
        """Create final output from sections and new header."""
        pass

    def validate_header_content(self, header: str) -> None:
        """Validate header content meets requirements."""
        if len(header) > 2000:
            raise ValidationError(
                "Header exceeds maximum length of 2000 characters",
                context={"length": len(header)},
            )

        if not any(word in header.lower() for word in ["copyright", "license", "licence"]):
            raise ValidationError("Header must contain copyright or license information")

        # Check for code-like syntax
        code_patterns = [
            r"def\s+\w+\s*\(",  # Python function
            r"function\s+\w+\s*{",  # JavaScript/PowerShell function
            r"resource\s+\"[\w_]+\"",  # Terraform resource
            r"^\s*import\s+",  # Import statements
        ]

        for pattern in code_patterns:
            if re.search(pattern, header):
                raise ValidationError(
                    "Header contains code-like syntax", context={"pattern": pattern}
                )
