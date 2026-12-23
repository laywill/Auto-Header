from ..core import FileHandler, FileSection


class PythonHandler(FileHandler):
    """Handler for Python files with support for shebangs, encoding, and docstrings."""

    # Keep the code body verbatim as a single section once it starts.
    keep_body_verbatim = True

    @property
    def file_extensions(self) -> list[str]:
        return [".py"]

    @property
    def comment_syntax(self) -> dict[str, str]:
        return {"start": "#", "end": ""}

    @property
    def special_patterns(self) -> list[str]:
        return [
            r"^#!.*",  # shebang
            r"^# -\*-.*-\*-$",  # encoding
            r"^from __future__.*",  # future imports
        ]

    def parse_file_content(self, content: str) -> list[FileSection]:
        """Parse Python file content preserving special sections and structure."""
        return self._parse_hash_comment_lines(content)

    def create_output(self, sections: list[FileSection], new_header: str) -> str:
        """Create final output with correct Python file structure."""
        output_parts: list[str] = []

        # Add shebang and special sections first
        special_sections = [s for s in sections if s.is_special]
        if special_sections:
            output_parts.extend(s.content for s in special_sections)
            output_parts.append("")

        # Add the copyright header
        output_parts.append(new_header.rstrip())

        # Add remaining content preserving structure
        content_sections = [s for s in sections if not s.is_special and not s.is_copyright]

        if content_sections:
            output_parts.append("")
            output_parts.extend(s.content for s in content_sections)

        return "\n".join(output_parts) + "\n"
