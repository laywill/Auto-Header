from ..core import FileHandler, FileSection


class YAMLHandler(FileHandler):
    """Handler for YAML files with support for document markers and comments."""

    @property
    def file_extensions(self) -> list[str]:
        return [".yml", ".yaml"]

    @property
    def comment_syntax(self) -> dict[str, str]:
        return {"start": "#", "end": ""}

    @property
    def special_patterns(self) -> list[str]:
        return [
            r"^---\s*$",  # YAML document marker
            r"^%YAML.*$",  # YAML version
            r"^%TAG.*$",  # YAML tag directives
        ]

    def parse_file_content(self, content: str) -> list[FileSection]:
        """Parse YAML file content preserving document markers and special sections."""
        return self._parse_hash_comment_lines(content)

    def create_output(self, sections: list[FileSection], new_header: str) -> str:
        """Create final output with correct YAML file structure."""
        output_parts: list[str] = []

        # Handle document start marker separately
        doc_start = next(
            (s.content for s in sections if s.is_special and s.content.strip() == "---"),
            None,
        )

        # Add document start if it exists
        if doc_start:
            output_parts.append(doc_start)
            output_parts.append("")
            output_parts.append(new_header.rstrip())
        else:
            output_parts.append(new_header.rstrip())

        # Add remaining content
        content = [
            s.content
            for s in sections
            if not s.is_copyright and not (s.is_special and s.content.strip() == "---")
        ]

        if content:
            output_parts.append("")
            output_parts.extend(filter(None, content))

        return "\n".join(output_parts) + "\n"
