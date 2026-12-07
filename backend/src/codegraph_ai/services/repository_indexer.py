
import os
from pathlib import Path

from tree_sitter import Language, Parser
import tree_sitter_python


class RepositoryIndexer:
    """Read-only Python repository indexer using Tree-sitter."""

    EXCLUDED_DIRS = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "dist",
        "build",
    }

    MAX_FILES = 1500
    MAX_FILE_SIZE = 1_000_000
    MAX_TOTAL_SIZE = 30_000_000

    def __init__(self):
        language = Language(tree_sitter_python.language())
        self.parser = Parser(language)

    def index(self, workspace_path: str) -> dict:
        root = Path(workspace_path).expanduser().resolve()

        if not root.exists() or not root.is_dir():
            raise ValueError("Workspace path must be an existing directory")

        files = []
        symbols = []
        imports = []
        total_size = 0
        skipped_files = 0

        # Traverse directories from top to bottom, pruning excluded folders.
        for current_root, dirs, filenames in os.walk(
            root,
            topdown=True,
            followlinks=False,
        ):
            # Prevent traversal into excluded or symbolic-link directories.
            dirs[:] = [
                directory
                for directory in dirs
                if directory not in self.EXCLUDED_DIRS
                and not (Path(current_root) / directory).is_symlink()
            ]

            for filename in filenames:
                if not filename.endswith(".py"):
                    continue

                path = Path(current_root) / filename

                # Do not index symbolic links.
                if path.is_symlink():
                    skipped_files += 1
                    continue

                if len(files) >= self.MAX_FILES:
                    break

                relative_path = path.relative_to(root)

                try:
                    size = path.stat().st_size

                    if size > self.MAX_FILE_SIZE:
                        skipped_files += 1
                        continue

                    if total_size + size > self.MAX_TOTAL_SIZE:
                        skipped_files += 1
                        continue

                    source = path.read_bytes()
                    tree = self.parser.parse(source)

                    relative_name = relative_path.as_posix()

                    files.append({
                        "path": relative_name,
                        "language": "python",
                        "size_bytes": size,
                        "has_syntax_errors": tree.root_node.has_error,
                    })

                    total_size += size

                    self._extract_nodes(
                        tree.root_node,
                        source,
                        relative_name,
                        symbols,
                        imports,
                    )

                except (OSError, ValueError):
                    skipped_files += 1
                    continue

            # Stop traversal once the file limit is reached.
            if len(files) >= self.MAX_FILES:
                break

        return {
            "workspace": str(root),
            "summary": {
                "files_indexed": len(files),
                "symbols_found": len(symbols),
                "imports_found": len(imports),
                "total_size_bytes": total_size,
                "skipped_files": skipped_files,
            },
            "files": files,
            "symbols": symbols,
            "imports": imports,
        }

    def _extract_nodes(
        self,
        node,
        source: bytes,
        file_path: str,
        symbols: list,
        imports: list,
        scope: str = "",
    ) -> None:
        current_scope = scope

        if node.type in {"class_definition", "function_definition"}:
            name_node = node.child_by_field_name("name")

            if name_node is not None:
                name = source[
                    name_node.start_byte:name_node.end_byte
                ].decode("utf-8", errors="replace")

                qualified_name = (
                    f"{scope}.{name}" if scope else name
                )

                symbols.append({
                    "file": file_path,
                    "name": name,
                    "qualified_name": qualified_name,
                    "type": (
                        "class"
                        if node.type == "class_definition"
                        else "function"
                    ),
                    "start_line": node.start_point.row + 1,
                    "end_line": node.end_point.row + 1,
                })

                current_scope = qualified_name

        if node.type in {"import_statement", "import_from_statement"}:
            imports.append({
                "file": file_path,
                "statement": source[
                    node.start_byte:node.end_byte
                ].decode("utf-8", errors="replace"),
                "start_line": node.start_point.row + 1,
            })

        for child in node.children:
            self._extract_nodes(
                child,
                source,
                file_path,
                symbols,
                imports,
                current_scope,
            )
