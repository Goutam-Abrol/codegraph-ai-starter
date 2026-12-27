
import ast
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

    def index(
        self,
        workspace_path: str,
        *,
        include_binding_flow: bool = True,
    ) -> dict:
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
        binding_flow = []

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
                binding_flow_checkpoint = len(binding_flow)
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
                    if include_binding_flow:
                        binding_flow.extend(
                            self._extract_binding_flow(
                                source,
                                relative_name,
                            )
                        )

                except (OSError, ValueError):
                    del files[files_checkpoint:]
                    del symbols[symbols_checkpoint:]
                    del imports[imports_checkpoint:]
                    del calls[calls_checkpoint:]
                    del inheritance[inheritance_checkpoint:]
                    del instantiations[instantiations_checkpoint:]
                    del assignments[assignments_checkpoint:]
                    del binding_flow[binding_flow_checkpoint:]
                    total_size = total_size_checkpoint
                    skipped_files += 1
                    continue
        index_data = {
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
        if include_binding_flow:
            index_data["binding_flow"] = binding_flow
        return index_data

    def _extract_binding_flow(self, source: bytes, file_path: str) -> list:
        try:
            module = ast.parse(source.decode("utf-8"), filename=file_path)
        except (SyntaxError, UnicodeDecodeError):
            return []

        line_offsets = [0]
        for line in source.splitlines(keepends=True):
            line_offsets.append(line_offsets[-1] + len(line))

        def start_byte(node):
            return line_offsets[node.lineno - 1] + node.col_offset

        def target_names(node):
            if isinstance(node, ast.Name):
                return {node.id}
            if isinstance(node, ast.Starred):
                return target_names(node.value)
            if isinstance(node, (ast.Tuple, ast.List)):
                names = set()
                for element in node.elts:
                    names.update(target_names(element))
                return names
            return set()

        def copy_state(state):
            return {name: set(values) for name, values in state.items()}

        def merge_states(states):
            reachable = [state for state in states if state is not None]
            if not reachable:
                return None
            merged = copy_state(reachable[0])
            for state in reachable[1:]:
                for name, values in state.items():
                    merged[name].update(values)
            return merged

        def supports_simple_while(statement):
            if (
                not isinstance(statement.test, ast.Name)
                or statement.orelse
                or not statement.body
            ):
                return False

            test_name = statement.test.id
            final_statement = statement.body[-1]
            if not (
                isinstance(final_statement, ast.Assign)
                and len(final_statement.targets) == 1
                and isinstance(final_statement.targets[0], ast.Name)
                and final_statement.targets[0].id == test_name
                and isinstance(final_statement.value, ast.Constant)
                and final_statement.value.value is False
            ):
                return False

            for body_statement in statement.body:
                if not isinstance(
                    body_statement,
                    (ast.Import, ast.ImportFrom, ast.Assign, ast.Pass),
                ):
                    return False
                if isinstance(body_statement, ast.Assign) and (
                    len(body_statement.targets) != 1
                    or not isinstance(body_statement.targets[0], ast.Name)
                    or not isinstance(
                        body_statement.value,
                        (ast.Constant, ast.Name),
                    )
                ):
                    return False

            return True

        def supports_simple_try(statement):
            if (
                statement.orelse
                or statement.finalbody
                or len(statement.body) != 1
                or len(statement.handlers) != 1
            ):
                return False

            handler = statement.handlers[0]
            if not (
                isinstance(handler.type, ast.Name)
                and handler.type.id == "ImportError"
                and handler.name is None
            ):
                return False

            def is_single_from_import(body):
                return (
                    len(body) == 1
                    and isinstance(body[0], ast.ImportFrom)
                    and len(body[0].names) == 1
                    and body[0].names[0].name != "*"
                )

            return is_single_from_import(
                statement.body
            ) and is_single_from_import(handler.body)

        def supports_simple_match(statement):
            if not isinstance(statement.subject, ast.Name) or not statement.cases:
                return False

            matched_values = set()
            for case in statement.cases:
                if (
                    (
                        case.guard is not None
                        and not (
                            isinstance(case.guard, ast.Constant)
                            and isinstance(case.guard.value, bool)
                        )
                    )
                    or not isinstance(case.pattern, ast.MatchSingleton)
                    or not isinstance(case.pattern.value, bool)
                    or case.pattern.value in matched_values
                ):
                    return False
                matched_values.add(case.pattern.value)

            return True

        binding_flow = []
        unsupported_nodes = (
            ast.For,
            ast.AsyncFor,
            ast.With,
            ast.AsyncWith,
            ast.Global,
            ast.Nonlocal,
            ast.NamedExpr,
            ast.Yield,
            ast.YieldFrom,
        )
        try_star = getattr(ast, "TryStar", None)
        if try_star is not None:
            unsupported_nodes = (*unsupported_nodes, try_star)

        def analyze_function(function, scope):
            local_names = {
                argument.arg
                for argument in (
                    *function.args.posonlyargs,
                    *function.args.args,
                    *function.args.kwonlyargs,
                )
            }
            if function.args.vararg is not None:
                local_names.add(function.args.vararg.arg)
            if function.args.kwarg is not None:
                local_names.add(function.args.kwarg.arg)

            unsupported = False

            def inspect_scope(node):
                nonlocal unsupported
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if node is not function:
                        local_names.add(node.name)
                        return
                elif isinstance(node, ast.ClassDef):
                    local_names.add(node.name)
                    return
                if isinstance(node, unsupported_nodes) or (
                    isinstance(node, ast.While)
                    and not supports_simple_while(node)
                ) or (
                    isinstance(node, ast.Try)
                    and not supports_simple_try(node)
                ) or (
                    isinstance(node, ast.Match)
                    and not supports_simple_match(node)
                ):
                    unsupported = True
                if isinstance(node, ast.Name) and isinstance(
                    node.ctx, (ast.Store, ast.Del)
                ):
                    local_names.add(node.id)
                elif isinstance(node, ast.Import):
                    local_names.update(
                        alias.asname or alias.name.split(".")[0]
                        for alias in node.names
                    )
                elif isinstance(node, ast.ImportFrom):
                    local_names.update(
                        alias.asname or alias.name
                        for alias in node.names
                        if alias.name != "*"
                    )
                for child in ast.iter_child_nodes(node):
                    inspect_scope(child)

            for statement in function.body:
                inspect_scope(statement)
            if unsupported:
                return

            state = {
                name: {("unbound", None, None)}
                for name in local_names
            }

            def record_calls(node, current_state):
                for child in ast.walk(node):
                    if isinstance(child, ast.Call):
                        bindings = {}
                        for name in sorted(local_names):
                            bindings[name] = [
                                {
                                    "kind": kind,
                                    **(
                                        {"start_byte": offset}
                                        if offset is not None
                                        else {}
                                    ),
                                    **(
                                        {"alias_ordinal": alias_ordinal}
                                        if alias_ordinal is not None
                                        else {}
                                    ),
                                }
                                for kind, offset, alias_ordinal in sorted(
                                    current_state[name],
                                    key=lambda value: (
                                        value[0],
                                        -1 if value[1] is None else value[1],
                                        -1 if value[2] is None else value[2],
                                    ),
                                )
                            ]
                        binding_flow.append({
                            "file": file_path,
                            "scope": scope,
                            "call_start_byte": start_byte(child),
                            "local_bindings": bindings,
                        })

            def process_block(statements, current_state):
                current_state = copy_state(current_state)
                for statement in statements:
                    current_state = process_statement(statement, current_state)
                    if current_state is None:
                        break
                return current_state

            def process_if(statement, current_state):
                record_calls(statement.test, current_state)
                if (
                    isinstance(statement.test, ast.Constant)
                    and isinstance(statement.test.value, bool)
                ):
                    if statement.test.value:
                        return process_block(statement.body, current_state)
                    if not statement.orelse:
                        return copy_state(current_state)
                    if (
                        len(statement.orelse) == 1
                        and isinstance(statement.orelse[0], ast.If)
                    ):
                        return process_if(
                            statement.orelse[0],
                            current_state,
                        )
                    return process_block(statement.orelse, current_state)

                branches = [process_block(statement.body, current_state)]
                if statement.orelse:
                    if (
                        len(statement.orelse) == 1
                        and isinstance(statement.orelse[0], ast.If)
                    ):
                        branches.append(
                            process_if(statement.orelse[0], current_state)
                        )
                    else:
                        branches.append(
                            process_block(statement.orelse, current_state)
                        )
                else:
                    branches.append(copy_state(current_state))
                return merge_states(branches)

            def process_statement(statement, current_state):
                if isinstance(statement, ast.If):
                    return process_if(statement, current_state)
                if isinstance(statement, ast.Match):
                    record_calls(statement.subject, current_state)
                    branches = [
                        process_block(case.body, current_state)
                        for case in statement.cases
                        if not (
                            isinstance(case.guard, ast.Constant)
                            and case.guard.value is False
                        )
                    ]
                    branches.append(copy_state(current_state))
                    return merge_states(branches)
                if isinstance(statement, ast.While):
                    body_state = process_block(
                        statement.body,
                        current_state,
                    )
                    return merge_states([current_state, body_state])
                if isinstance(statement, ast.Try):
                    body_state = process_block(
                        statement.body,
                        current_state,
                    )
                    handler_state = process_block(
                        statement.handlers[0].body,
                        current_state,
                    )
                    return merge_states([body_state, handler_state])
                if isinstance(statement, (ast.Import, ast.ImportFrom)):
                    position = start_byte(statement)
                    if isinstance(statement, ast.Import):
                        imported_aliases = [
                            (
                                alias.asname or alias.name.split(".")[0],
                                alias_ordinal,
                            )
                            for alias_ordinal, alias in enumerate(
                                statement.names
                            )
                        ]
                    else:
                        imported_aliases = [
                            (alias.asname or alias.name, alias_ordinal)
                            for alias_ordinal, alias in enumerate(
                                statement.names
                            )
                            if alias.name != "*"
                        ]
                    for name, alias_ordinal in imported_aliases:
                        current_state[name] = {
                            ("import", position, alias_ordinal)
                        }
                    return current_state
                if isinstance(statement, ast.Assign):
                    record_calls(statement, current_state)
                    for target in statement.targets:
                        for name in target_names(target):
                            current_state[name] = {("blocked", None, None)}
                    return current_state
                if isinstance(statement, ast.AnnAssign):
                    record_calls(statement, current_state)
                    if statement.value is not None:
                        for name in target_names(statement.target):
                            current_state[name] = {("blocked", None, None)}
                    return current_state
                if isinstance(statement, ast.AugAssign):
                    record_calls(statement, current_state)
                    for name in target_names(statement.target):
                        current_state[name] = {("blocked", None, None)}
                    return current_state
                if isinstance(statement, ast.Delete):
                    for target in statement.targets:
                        for name in target_names(target):
                            current_state[name] = {("unbound", None, None)}
                    return current_state
                if isinstance(
                    statement,
                    (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
                ):
                    current_state[statement.name] = {
                        ("blocked", None, None)
                    }
                    return current_state
                record_calls(statement, current_state)
                if isinstance(statement, (ast.Return, ast.Raise)):
                    return None
                return current_state

            process_block(function.body, state)

        def visit_definitions(node, scope=""):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                function_scope = f"{scope}.{node.name}" if scope else node.name
                analyze_function(node, function_scope)
                for statement in node.body:
                    visit_definitions(statement, function_scope)
                return
            if isinstance(node, ast.ClassDef):
                class_scope = f"{scope}.{node.name}" if scope else node.name
                for statement in node.body:
                    visit_definitions(statement, class_scope)
                return
            for child in ast.iter_child_nodes(node):
                visit_definitions(child, scope)

        visit_definitions(module)
        return binding_flow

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
                "list_splat_pattern",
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
