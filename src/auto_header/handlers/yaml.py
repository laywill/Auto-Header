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
        lines = content.splitlines()
        sections: list[FileSection] = []
        processed_indices: set[int] = set()

        i = 0
        while i < len(lines):
            if i in processed_indices:
                i += 1
                continue

            line = lines[i].rstrip()
            stripped = line.strip()

            # Handle document markers and directives
            if self.is_special_line(line):
                sections.append(FileSection(line, is_special=True))
                processed_indices.add(i)

            # Handle copyright comments
            elif stripped.startswith("#"):
                section, i = self._parse_comment_block(lines, i)
                sections.append(section)
                processed_indices.add(i)

            # Handle remaining content
            else:
                # Content and empty lines are preserved line by line
                sections.append(FileSection(line))
                processed_indices.add(i)

            i += 1

        return sections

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
