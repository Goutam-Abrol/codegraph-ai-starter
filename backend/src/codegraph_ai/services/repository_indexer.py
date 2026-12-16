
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

    @staticmethod
    def _source_span(node) -> dict:
        return {
            "start_byte": node.start_byte,
            "end_byte": node.end_byte,
            "start_line": node.start_point.row + 1,
            "start_column": node.start_point.column + 1,
            "end_line": node.end_point.row + 1,
            "end_column": node.end_point.column + 1,
        }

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
        assignments = []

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
                assignments_checkpoint = len(assignments)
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
                    self._extract_assignments(
                        tree.root_node,
                        source,
                        relative_name,
                        assignments,
                    )

                except (OSError, ValueError):
                    del files[files_checkpoint:]
                    del symbols[symbols_checkpoint:]
                    del imports[imports_checkpoint:]
                    del calls[calls_checkpoint:]
                    del inheritance[inheritance_checkpoint:]
                    del instantiations[instantiations_checkpoint:]
                    del assignments[assignments_checkpoint:]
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
            "assignments": assignments,
        }

    def _extract_assignments(
        self,
        root_node,
        source: bytes,
        file_path: str,
        assignments: list,
    ) -> None:
        """Extract simple module and function-scope identifier assignments."""
        def identifier_targets(target_node):
            if target_node.type == "identifier":
                return [target_node]

            if target_node.type in {
                "pattern_list",
                "tuple_pattern",
                "list_pattern",
            }:
                targets = []
                for child in target_node.named_children:
                    targets.extend(identifier_targets(child))
                return targets

            return []

        def visit(node, scope="", function_scope=""):
            current_scope = scope
            current_function = function_scope

            if node.type in {"class_definition", "function_definition"}:
                name_node = node.child_by_field_name("name")
                if name_node is not None:
                    name = source[
                        name_node.start_byte:name_node.end_byte
                    ].decode("utf-8", errors="replace")
                    current_scope = f"{scope}.{name}" if scope else name
                    current_function = (
                        current_scope
                        if node.type == "function_definition"
                        else ""
                    )

            is_augmented_assignment = node.type == "augmented_assignment"
            is_function_deletion = (
                node.type == "delete_statement" and current_function
            )
            if node.type == "assignment" or (
                is_augmented_assignment and current_function
            ) or is_function_deletion:
                if is_function_deletion:
                    targets = node.named_children
                    left_node = (
                        targets[0]
                        if len(targets) == 1
                        and targets[0].type == "identifier"
                        else None
                    )
                else:
                    left_node = node.child_by_field_name("left")
                annotation_node = node.child_by_field_name("type")
                right_node = node.child_by_field_name("right")
                target_nodes = []
                if left_node is not None:
                    if left_node.type == "identifier":
                        target_nodes = [left_node]
                    elif (
                        node.type == "assignment"
                        and current_function
                        and left_node.type in {
                            "pattern_list",
                            "tuple_pattern",
                            "list_pattern",
                        }
                    ):
                        target_nodes = identifier_targets(left_node)

                if (
                    target_nodes
                    and (annotation_node is None or right_node is not None)
                    and (current_function or not current_scope)
                ):
                    for target_node in target_nodes:
                        assignments.append({
                            "file": file_path,
                            "name": source[
                                target_node.start_byte:target_node.end_byte
                            ].decode("utf-8", errors="replace"),
                            "scope": current_function or None,
                            "span": self._source_span(node),
                        })

            for child in node.named_children:
                visit(child, current_scope, current_function)

        visit(root_node)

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

                span_node = node
                if (
                    node.parent is not None
                    and node.parent.type == "decorated_definition"
                ):
                    span_node = node.parent

                symbols.append({
                    "file": file_path,
                    "name": name,
                    "qualified_name": qualified_name,
                    "type": symbol_type,
                    "start_line": node.start_point.row + 1,
                    "end_line": node.end_point.row + 1,
                    "span": self._source_span(span_node),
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
                        "span": self._source_span(parent_node),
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
                "scope": current_function or None,
                "span": self._source_span(node),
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
                    "span": self._source_span(node),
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
                    "span": self._source_span(node),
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
