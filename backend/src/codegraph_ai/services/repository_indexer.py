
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
        calls = []
        inheritance = []
        instantiations = []

        total_size = 0
        skipped_files = 0
        unvisited_files = 0

        # Traverse directories from top to bottom.
        for current_root, dirs, filenames in os.walk(
            root,
            topdown=True,
            followlinks=False,
        ):
            # Exclude unwanted directories and symbolic links.
            dirs[:] = sorted(
                directory
                for directory in dirs
                if directory not in self.EXCLUDED_DIRS
                and not (Path(current_root) / directory).is_symlink()
            )

            for filename in sorted(filenames):
                if not filename.endswith(".py"):
                    continue

                path = Path(current_root) / filename

                # Do not index symbolic links.
                if path.is_symlink():
                    skipped_files += 1
                    continue

                if len(files) >= self.MAX_FILES:
                    unvisited_files += 1
                    continue

                relative_path = path.relative_to(root)

                files_checkpoint = len(files)
                symbols_checkpoint = len(symbols)
                imports_checkpoint = len(imports)
                calls_checkpoint = len(calls)
                inheritance_checkpoint = len(inheritance)
                instantiations_checkpoint = len(instantiations)
                total_size_checkpoint = total_size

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
                        calls,
                        inheritance,
                        instantiations,
                    )

                except (OSError, ValueError):
                    del files[files_checkpoint:]
                    del symbols[symbols_checkpoint:]
                    del imports[imports_checkpoint:]
                    del calls[calls_checkpoint:]
                    del inheritance[inheritance_checkpoint:]
                    del instantiations[instantiations_checkpoint:]
                    total_size = total_size_checkpoint
                    skipped_files += 1
                    continue
        return {
            "workspace": str(root),
            "summary": {
                "files_indexed": len(files),
                "symbols_found": len(symbols),
                "imports_found": len(imports),
                "calls_found": len(calls),
                "inheritance_found": len(inheritance),
                "instantiations_found": len(instantiations),
                "total_size_bytes": total_size,
                "skipped_files": skipped_files,
                "truncated": unvisited_files > 0,
                "truncation_reason": "max_files" if unvisited_files else None,
                "unvisited_files": unvisited_files,
            },
            "files": files,
            "symbols": symbols,
            "imports": imports,
            "calls": calls,
            "inheritance": inheritance,
            "instantiations": instantiations,
        }

    def _extract_nodes(
        self,
        node,
        source: bytes,
        file_path: str,
        symbols: list,
        imports: list,
        calls: list,
        inheritance: list,
        instantiations: list,
        scope: str = "",
        function_scope: str = "",
    ) -> None:
        current_scope = scope
        current_function = function_scope

        # Extract classes and functions.
        if node.type in {"class_definition", "function_definition"}:
            name_node = node.child_by_field_name("name")

            if name_node is not None:
                name = source[
                    name_node.start_byte:name_node.end_byte
                ].decode("utf-8", errors="replace")

                qualified_name = (
                    f"{scope}.{name}" if scope else name
                )

                symbol_type = (
                    "class"
                    if node.type == "class_definition"
                    else "function"
                )

                symbols.append({
                    "file": file_path,
                    "name": name,
                    "qualified_name": qualified_name,
                    "type": symbol_type,
                    "start_line": node.start_point.row + 1,
                    "end_line": node.end_point.row + 1,
                })

                current_scope = qualified_name

                if symbol_type == "function":
                    current_function = qualified_name

        # Extract class inheritance.
        if node.type == "class_definition":
            name_node = node.child_by_field_name("name")
            superclasses_node = node.child_by_field_name("superclasses")

            if name_node is not None and superclasses_node is not None:
                class_name = source[
                    name_node.start_byte:name_node.end_byte
                ].decode("utf-8", errors="replace")

                qualified_class_name = (
                    f"{scope}.{class_name}" if scope else class_name
                )

                for parent_node in superclasses_node.named_children:
                    parent_name = source[
                        parent_node.start_byte:parent_node.end_byte
                    ].decode("utf-8", errors="replace")

                    inheritance.append({
                        "file": file_path,
                        "child": qualified_class_name,
                        "parent": parent_name,
                        "line": node.start_point.row + 1,
                    })

        # Extract imports.
        if node.type in {
            "import_statement",
            "import_from_statement",
        }:
            imports.append({
                "file": file_path,
                "statement": source[
                    node.start_byte:node.end_byte
                ].decode("utf-8", errors="replace"),
                "start_line": node.start_point.row + 1,
            })

        # Extract function and method calls.
        if node.type == "call" and current_function:
            function_node = node.child_by_field_name("function")

            if function_node is not None:
                callee = source[
                    function_node.start_byte:function_node.end_byte
                ].decode("utf-8", errors="replace")

                calls.append({
                    "file": file_path,
                    "caller": current_function,
                    "callee": callee,
                    "line": node.start_point.row + 1,
                })

        # Extract potential class instantiations.
        if node.type == "call" and current_function:
            function_node = node.child_by_field_name("function")

            if function_node is not None:
                instantiations.append({
                    "file": file_path,
                    "caller": current_function,
                    "class_name": source[
                        function_node.start_byte:function_node.end_byte
                    ].decode("utf-8", errors="replace"),
                    "line": node.start_point.row + 1,
                })

        # Recursively traverse child nodes.
        for child in node.children:
            self._extract_nodes(
                child,
                source,
                file_path,
                symbols,
                imports,
                calls,
                inheritance,
                instantiations,
                current_scope,
                current_function,
            )
