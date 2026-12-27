
import ast

from codegraph_ai.services.import_resolver import ImportResolver


class CodeGraphBuilder:
    """Build an in-memory code graph from repository index data."""

    def build(self, index_data: dict) -> dict:
        nodes = []
        relationships = []

        node_ids = set()
        relationship_by_id = {}
        file_nodes = {}
        symbol_nodes = {}
        symbols_by_name = {}
        classes_by_name = {}
        source_location_relationship_types = {
            "CALLS",
            "IMPORTS",
            "INHERITS",
            "INSTANTIATES",
        }

        def location_from(properties):
            location = {}
            file_path = properties.get("file")
            line = properties.get("line")

            if file_path is not None and file_path != "":
                location["file"] = file_path

            if line is not None:
                location["line"] = line

            if "span" in properties:
                location["span"] = properties["span"]

            return location

        def add_node(node_id: str, node_type: str, **properties):
            if node_id not in node_ids:
                nodes.append({
                    "id": node_id,
                    "type": node_type,
                    **properties,
                })
                node_ids.add(node_id)

        def add_relationship(
            source: str,
            target: str,
            rel_type: str,
            **properties,
        ):
            relationship_id = (source, target, rel_type)

            if relationship_id in relationship_by_id:
                if rel_type in source_location_relationship_types:
                    relationship = relationship_by_id[relationship_id]
                    location = location_from(properties)

                    if location:
                        relationship["locations"].append(location)

                return

            relationship = {
                "source": source,
                "target": target,
                "type": rel_type,
                **properties,
            }

            if rel_type in source_location_relationship_types:
                relationship["locations"] = []
                location = location_from(properties)

                if location:
                    relationship["locations"].append(location)

            relationships.append(relationship)
            relationship_by_id[relationship_id] = relationship

        # 1. Create file nodes.
        for file in index_data.get("files", []):
            file_path = file["path"]
            file_id = f"file:{file_path}"

            file_nodes[file_path] = file_id

            add_node(
                file_id,
                "File",
                path=file_path,
                language=file.get("language", "unknown"),
                size_bytes=file.get("size_bytes", 0),
            )

        # 2. Create class and function nodes.
        for symbol in index_data.get("symbols", []):
            file_path = symbol["file"]
            file_id = file_nodes.get(file_path)

            if not file_id:
                continue

            qualified_name = symbol["qualified_name"]
            symbol_id = f"symbol:{file_path}:{qualified_name}"
            symbol_type = symbol["type"]

            add_node(
                symbol_id,
                symbol_type.capitalize(),
                name=symbol["name"],
                qualified_name=qualified_name,
                file=file_path,
                start_line=symbol.get("start_line"),
                end_line=symbol.get("end_line"),
                **({"span": symbol["span"]} if "span" in symbol else {}),
            )

            add_relationship(file_id, symbol_id, "CONTAINS")

            symbol_nodes[(file_path, qualified_name)] = symbol_id

            if symbol_type == "function":
                symbols_by_name.setdefault(
                    symbol["name"], []
                ).append({
                    "file": file_path,
                    "qualified_name": qualified_name,
                    "id": symbol_id,
                })

            elif symbol_type == "class":
                classes_by_name.setdefault(
                    symbol["name"], []
                ).append({
                    "file": file_path,
                    "qualified_name": qualified_name,
                    "id": symbol_id,
                })

        # 3. Link methods to their containing classes.
        symbol_ids = {
            node["id"]: node
            for node in nodes
            if node["type"] in {"Class", "Function"}
        }

        for symbol in index_data.get("symbols", []):
            if symbol["type"] != "function":
                continue

            qualified_name = symbol["qualified_name"]

            if "." not in qualified_name:
                continue

            parent_name = qualified_name.rsplit(".", 1)[0]
            parent_id = f"symbol:{symbol['file']}:{parent_name}"
            child_id = f"symbol:{symbol['file']}:{qualified_name}"

            if (
                parent_id in symbol_ids
                and symbol_ids[parent_id]["type"] == "Class"
            ):
                add_relationship(parent_id, child_id, "DEFINES")

        # 4. Resolve Python imports between indexed files.
        import_resolver = ImportResolver(list(file_nodes.keys()))

        import_bindings_by_file = {}
        module_binding_events_by_file = {}
        module_function_definition_events_by_file = {}
        unresolved_module_import_events_by_file = {}
        function_binding_events_by_scope = {}
        module_binding_sequence = 0

        for imported in index_data.get("imports", []):
            source_file = imported["file"]
            source_id = file_nodes.get(source_file)

            if not source_id:
                continue

            statement = imported["statement"].strip()

            # Create IMPORTS relationships.
            target_files = import_resolver.resolve(
                source_file,
                statement,
            )

            for target_file in target_files:
                target_id = file_nodes.get(target_file)

                if target_id:
                    add_relationship(
                        source_id,
                        target_id,
                        "IMPORTS",
                        file=imported.get("file"),
                        line=imported.get("start_line"),
                        **({"span": imported["span"]} if "span" in imported else {}),
                    )

            # Store imported names and aliases.
            bindings = import_resolver.resolve_import_bindings(
                source_file,
                statement,
            )

            try:
                import_tree = ast.parse(statement)
            except SyntaxError:
                import_tree = None

            resolved_aliases = {
                (binding["local_name"], binding["alias_ordinal"])
                for binding in bindings
            }
            alias_count = 0
            if import_tree is not None:
                for import_node in import_tree.body:
                    if isinstance(import_node, ast.Import):
                        aliases = [
                            (
                                alias,
                                alias.asname or alias.name.split(".")[0],
                            )
                            for alias in import_node.names
                        ]
                    elif isinstance(import_node, ast.ImportFrom):
                        aliases = [
                            (alias, alias.asname or alias.name)
                            for alias in import_node.names
                            if alias.name != "*"
                        ]
                    else:
                        continue

                    alias_count += len(import_node.names)
                    for alias_ordinal, (_, local_name) in enumerate(aliases):
                        if (local_name, alias_ordinal) in resolved_aliases:
                            continue

                        unresolved_event = {
                            "kind": "unresolved_import",
                            "name": local_name,
                            "alias_ordinal": alias_ordinal,
                            "start_byte": imported.get(
                                "span", {}
                            ).get("start_byte"),
                            "sequence": (
                                module_binding_sequence + alias_ordinal
                            ),
                        }
                        binding_scope = imported.get("scope")
                        if binding_scope:
                            function_binding_events_by_scope.setdefault(
                                (source_file, binding_scope), []
                            ).append(unresolved_event)
                        else:
                            unresolved_module_import_events_by_file.setdefault(
                                source_file, []
                            ).append(unresolved_event)

            import_bindings_by_file.setdefault(
                source_file, []
            ).extend(bindings)

            binding_scope = imported.get("scope")
            if binding_scope:
                span = imported.get("span", {})
                for binding in bindings:
                    function_binding_events_by_scope.setdefault(
                        (source_file, binding_scope), []
                    ).append({
                        "kind": "import",
                        "binding": binding,
                        "start_byte": span.get("start_byte"),
                        "sequence": (
                            module_binding_sequence
                            + binding["alias_ordinal"]
                        ),
                    })
            else:
                span = imported.get("span", {})
                for binding in bindings:
                    module_binding_events_by_file.setdefault(
                        source_file, []
                    ).append({
                        "kind": "import",
                        "binding": binding,
                        "start_byte": span.get("start_byte"),
                        "sequence": (
                            module_binding_sequence
                            + binding["alias_ordinal"]
                        ),
                    })
            module_binding_sequence += alias_count

        for assignment in index_data.get("assignments", []):
            source_file = assignment.get("file")
            if not source_file:
                continue

            span = assignment.get("span", {})
            binding_scope = assignment.get("scope")
            if binding_scope:
                function_binding_events_by_scope.setdefault(
                    (source_file, binding_scope), []
                ).append({
                    "kind": "assignment",
                    "name": assignment["name"],
                    "start_byte": span.get("start_byte"),
                    "sequence": module_binding_sequence,
                })
            else:
                module_binding_events_by_file.setdefault(
                    source_file, []
                ).append({
                    "kind": "assignment",
                    "name": assignment["name"],
                    "start_byte": span.get("start_byte"),
                    "sequence": module_binding_sequence,
                })
            module_binding_sequence += 1

        binding_flow_by_call = {
            (
                flow["file"],
                flow["scope"],
                flow["call_start_byte"],
            ): flow.get("local_bindings", {})
            for flow in index_data.get("binding_flow", [])
        }

        for symbol in index_data.get("symbols", []):
            if (
                symbol.get("type") != "function"
                or symbol.get("qualified_name") != symbol.get("name")
            ):
                continue

            source_file = symbol.get("file")
            if not source_file:
                continue

            span = symbol.get("span", {})
            module_function_definition_events_by_file.setdefault(
                source_file, []
            ).append({
                "kind": "function_definition",
                "name": symbol["name"],
                "start_byte": span.get("start_byte"),
                "sequence": module_binding_sequence,
            })
            module_binding_sequence += 1

        # Helper: find an unambiguous function in a specific file.
        def find_function_target(
            target_file,
            function_name,
            top_level_only=False,
        ):
            candidates = [
                candidate
                for candidate in symbols_by_name.get(function_name, [])
                if (
                    candidate["file"] == target_file
                    and (
                        not top_level_only
                        or candidate["qualified_name"] == function_name
                    )
                )
            ]

            if len(candidates) == 1:
                return candidates[0]["id"]

            return None

        # Helper: find an unambiguous class in a specific file.
        def find_class_target(target_file, class_name):
            candidates = [
                candidate
                for candidate in classes_by_name.get(class_name, [])
                if candidate["file"] == target_file
            ]

            if len(candidates) == 1:
                return candidates[0]["id"]

            # Also support explicitly qualified class names.
            qualified_candidates = [
                candidate
                for candidate in classes_by_name.get(
                    class_name.rsplit(".", 1)[-1], []
                )
                if (
                    candidate["file"] == target_file
                    and candidate["qualified_name"] == class_name
                )
            ]

            if len(qualified_candidates) == 1:
                return qualified_candidates[0]["id"]

            return None

        def resolve_module_export(target_file, imported_name):
            module_events = [
                *module_binding_events_by_file.get(target_file, []),
                *module_function_definition_events_by_file.get(
                    target_file, []
                ),
                *unresolved_module_import_events_by_file.get(
                    target_file, []
                ),
            ]
            ordered_module_events = sorted(
                module_events,
                key=lambda event: (
                    event["start_byte"] is not None,
                    event["start_byte"] if event["start_byte"] is not None else 0,
                    event["sequence"],
                ),
            )

            for event in reversed(ordered_module_events):
                if (
                    event["kind"] in {"assignment", "unresolved_import"}
                    and event["name"] == imported_name
                ):
                    return None

                if (
                    event["kind"] == "function_definition"
                    and event["name"] == imported_name
                ):
                    return find_function_target(
                        target_file,
                        imported_name,
                        top_level_only=True,
                    )

                if event["kind"] != "import":
                    continue

                reexport_binding = event["binding"]
                if reexport_binding["local_name"] != imported_name:
                    continue

                reexported_name = reexport_binding["imported_name"]
                if reexported_name != imported_name:
                    return None

                return find_function_target(
                    reexport_binding["target_file"],
                    reexported_name,
                )

            return find_function_target(target_file, imported_name)

        # Helper: resolve calls using imported names and aliases.
        def resolve_imported_call(
            caller_file,
            caller_name,
            callee_name,
            call_start_byte=None,
            local_binding_state=None,
        ):
            def resolve_binding(binding):
                local_name = binding["local_name"]
                target_file = binding["target_file"]
                imported_name = binding["imported_name"]

                if imported_name:
                    if callee_name != local_name:
                        return False, None

                    return True, resolve_module_export(
                        target_file,
                        imported_name,
                    )

                prefix = local_name + "."
                if not callee_name.startswith(prefix):
                    return False, None

                remaining_name = callee_name[len(prefix):]
                function_name = remaining_name.rsplit(".", 1)[-1]
                return True, find_function_target(
                    target_file,
                    function_name,
                )

            def event_matches_call(event):
                if event["kind"] in {"assignment", "unresolved_import"}:
                    return (
                        callee_name == event["name"]
                        or callee_name.startswith(event["name"] + ".")
                    )

                if event["kind"] == "import":
                    matched, _ = resolve_binding(event["binding"])
                    return matched

                return False

            if local_binding_state is not None:
                matching_local_name = next(
                    (
                        name
                        for name in sorted(
                            local_binding_state,
                            key=len,
                            reverse=True,
                        )
                        if (
                            callee_name == name
                            or callee_name.startswith(name + ".")
                        )
                    ),
                    None,
                )
                if matching_local_name is not None:
                    target_ids = set()
                    for binding_state in local_binding_state[
                        matching_local_name
                    ]:
                        if binding_state["kind"] != "import":
                            continue
                        import_start_byte = binding_state.get("start_byte")
                        alias_ordinal = binding_state.get("alias_ordinal")
                        for event in function_binding_events_by_scope.get(
                            (caller_file, caller_name), []
                        ):
                            if (
                                event["kind"] != "import"
                                or event["start_byte"] != import_start_byte
                                or event["binding"]["local_name"]
                                != matching_local_name
                                or (
                                    alias_ordinal is not None
                                    and event["binding"].get("alias_ordinal")
                                    != alias_ordinal
                                )
                            ):
                                continue
                            matched, target_id = resolve_binding(
                                event["binding"]
                            )
                            if matched and target_id:
                                target_ids.add(target_id)
                    return True, sorted(target_ids)

            local_events = function_binding_events_by_scope.get(
                (caller_file, caller_name), []
            )
            ordered_local_events = sorted(
                local_events,
                key=lambda event: (
                    event["start_byte"] is not None,
                    event["start_byte"] if event["start_byte"] is not None else 0,
                    event["sequence"],
                ),
            )
            matching_local_events = [
                event
                for event in ordered_local_events
                if event_matches_call(event)
            ]

            if call_start_byte is None:
                applicable_local_events = matching_local_events
            else:
                if any(
                    not isinstance(event["start_byte"], int)
                    for event in matching_local_events
                ):
                    return True, []

                applicable_local_events = [
                    event
                    for event in matching_local_events
                    if event["start_byte"] <= call_start_byte
                ]

                if not applicable_local_events and matching_local_events:
                    return True, []

            for event in reversed(applicable_local_events):
                if event["kind"] in {"assignment", "unresolved_import"}:
                    return True, []

                matched, target_id = resolve_binding(event["binding"])
                if matched:
                    return True, [target_id] if target_id else []

            module_events = [
                *module_binding_events_by_file.get(caller_file, []),
                *unresolved_module_import_events_by_file.get(
                    caller_file, []
                ),
            ]
            ordered_module_events = sorted(
                module_events,
                key=lambda event: (
                    event["start_byte"] is not None,
                    event["start_byte"] if event["start_byte"] is not None else 0,
                    event["sequence"],
                ),
            )
            for event in reversed(ordered_module_events):
                if (
                    event["kind"] in {"assignment", "unresolved_import"}
                    and (
                        callee_name == event["name"]
                        or callee_name.startswith(event["name"] + ".")
                    )
                ):
                    return True, []

                if event["kind"] == "import":
                    matched, target_id = resolve_binding(event["binding"])
                    if matched:
                        return True, [target_id] if target_id else []

            return False, []

        # Helper: resolve a parent class using imports and aliases.
        def resolve_inheritance_parent(source_file, parent_name):
            parent_name = parent_name.strip()

            if not parent_name:
                return None

            # First, resolve a parent defined in the same file.
            same_file_target = find_class_target(
                source_file,
                parent_name,
            )

            if same_file_target:
                return same_file_target

            # Then, resolve imported classes and module aliases.
            bindings = import_bindings_by_file.get(
                source_file, []
            )

            for binding in bindings:
                local_name = binding["local_name"]
                target_file = binding["target_file"]
                imported_name = binding["imported_name"]

                # Example:
                # from models import Account
                # class SavingsAccount(Account):
                #
                # Also supports:
                # from models import Account as Base
                # class SavingsAccount(Base):
                if imported_name:
                    if parent_name == local_name:
                        target_id = find_class_target(
                            target_file,
                            imported_name,
                        )

                        if target_id:
                            return target_id

                    # Example:
                    # from package import models
                    # class SavingsAccount(models.Account):
                    if parent_name.startswith(local_name + "."):
                        remaining_name = parent_name[
                            len(local_name) + 1:
                        ]

                        target_id = find_class_target(
                            target_file,
                            remaining_name,
                        )

                        if target_id:
                            return target_id

                # Example:
                # import models as m
                # class SavingsAccount(m.Account):
                else:
                    prefix = local_name + "."

                    if parent_name.startswith(prefix):
                        remaining_name = parent_name[len(prefix):]

                        target_id = find_class_target(
                            target_file,
                            remaining_name,
                        )

                        if target_id:
                            return target_id

            return None

        # Helper: resolve an instantiated class using imports and aliases.
        def resolve_instantiated_class(source_file, class_name):
            class_name = class_name.strip()

            if not class_name:
                return None

            # First, resolve a class defined in the same file.
            same_file_target = find_class_target(
                source_file,
                class_name,
            )

            if same_file_target:
                return same_file_target

            # Then, resolve imported classes and module aliases.
            bindings = import_bindings_by_file.get(
                source_file,
                [],
            )

            for binding in bindings:
                local_name = binding["local_name"]
                target_file = binding["target_file"]
                imported_name = binding["imported_name"]

                # Example:
                # from models import Account as Base
                # Base()
                if imported_name:
                    if class_name == local_name:
                        target_id = find_class_target(
                            target_file,
                            imported_name,
                        )

                        if target_id:
                            return target_id

                    # Example:
                    # from package import models
                    # models.Account()
                    if class_name.startswith(local_name + "."):
                        remaining_name = class_name[
                            len(local_name) + 1:
                        ]

                        target_id = find_class_target(
                            target_file,
                            remaining_name,
                        )

                        if target_id:
                            return target_id

                # Example:
                # import models as m
                # m.Account()
                else:
                    prefix = local_name + "."

                    if class_name.startswith(prefix):
                        remaining_name = class_name[len(prefix):]

                        target_id = find_class_target(
                            target_file,
                            remaining_name,
                        )

                        if target_id:
                            return target_id

            return None

        # 5. Resolve function calls.
        for call in index_data.get("calls", []):
            caller_file = call.get("file")
            caller_name = call.get("caller")
            callee_name = call.get("callee", "").strip()

            if not caller_file or not caller_name or not callee_name:
                continue

            caller_id = symbol_nodes.get(
                (caller_file, caller_name)
            )

            if not caller_id:
                continue

            target_ids = []

            # Handle self.method() calls.
            if callee_name.startswith("self."):
                if "." in caller_name:
                    caller_class = caller_name.rsplit(".", 1)[0]
                    method_name = callee_name.split(".", 1)[1]

                    target_qualified_name = (
                        f"{caller_class}.{method_name}"
                    )

                    target_id = symbol_nodes.get(
                        (caller_file, target_qualified_name)
                    )
                    if target_id:
                        target_ids = [target_id]

            else:
                # First resolve imported functions and aliases.
                call_span = call.get("span")
                call_start_byte = (
                    call_span.get("start_byte")
                    if isinstance(call_span, dict)
                    else None
                )
                if not isinstance(call_start_byte, int):
                    call_start_byte = None

                local_binding_state = binding_flow_by_call.get(
                    (
                        caller_file,
                        caller_name,
                        call_start_byte,
                    )
                )
                binding_handled, target_ids = resolve_imported_call(
                    caller_file,
                    caller_name,
                    callee_name,
                    call_start_byte,
                    local_binding_state,
                )

                # Then resolve same-file function calls.
                if (
                    not binding_handled
                    and not target_ids
                    and "." not in callee_name
                ):
                    target_id = find_function_target(
                        caller_file,
                        callee_name,
                        top_level_only="." not in caller_name,
                    )
                    if target_id:
                        target_ids = [target_id]

            for target_id in target_ids:
                add_relationship(
                    caller_id,
                    target_id,
                    "CALLS",
                    file=call.get("file"),
                    line=call.get("line"),
                    **({"span": call["span"]} if "span" in call else {}),
                )

        # 6. Resolve class inheritance.
        for inheritance in index_data.get("inheritance", []):
            source_file = inheritance.get("file")
            child_name = inheritance.get("child")
            parent_name = inheritance.get("parent")

            if not source_file or not child_name or not parent_name:
                continue

            child_id = symbol_nodes.get(
                (source_file, child_name)
            )

            if not child_id:
                continue

            # Only Class nodes can participate in inheritance.
            child_node = symbol_ids.get(child_id)

            if not child_node or child_node["type"] != "Class":
                continue

            parent_id = resolve_inheritance_parent(
                source_file,
                parent_name,
            )

            if not parent_id:
                continue

            add_relationship(
                child_id,
                parent_id,
                "INHERITS",
                file=inheritance.get("file"),
                line=inheritance.get("line"),
                **({"span": inheritance["span"]} if "span" in inheritance else {}),
            )

        # 7. Resolve class instantiations.
        for instantiation in index_data.get("instantiations", []):
            source_file = instantiation.get("file")
            caller_name = instantiation.get("caller")
            class_name = instantiation.get("class_name")

            if not source_file or not caller_name or not class_name:
                continue

            caller_id = symbol_nodes.get(
                (source_file, caller_name)
            )

            if not caller_id:
                continue

            # Only create a relationship when the target
            # matches an actual indexed class.
            class_id = resolve_instantiated_class(
                source_file,
                class_name,
            )

            if not class_id:
                continue

            add_relationship(
                caller_id,
                class_id,
                "INSTANTIATES",
                file=instantiation.get("file"),
                line=instantiation.get("line"),
                **({"span": instantiation["span"]} if "span" in instantiation else {}),
            )

        # Sort occurrence metadata once after all semantic edges are built.
        for relationship in relationships:
            if relationship["type"] not in source_location_relationship_types:
                continue

            locations = relationship["locations"]

            def location_sort_key(location):
                span = location.get("span")
                span = span if isinstance(span, dict) else {}
                start_byte = span.get("start_byte")
                end_byte = span.get("end_byte")

                return (
                    "file" not in location,
                    location.get("file", ""),
                    "line" not in location,
                    location.get("line", 0),
                    start_byte is None,
                    start_byte if start_byte is not None else 0,
                    end_byte is None,
                    end_byte if end_byte is not None else 0,
                    "span" not in location,
                )

            locations.sort(key=location_sort_key)

            first_location = locations[0] if locations else {}
            relationship["file"] = first_location.get("file")
            relationship["line"] = first_location.get("line")
            if "span" in first_location:
                relationship["span"] = first_location["span"]
            else:
                relationship.pop("span", None)

        # 8. Return graph.
        return {
            "schema_version": 1,
            "summary": {
                "nodes": len(nodes),
                "relationships": len(relationships),
                "files": sum(n["type"] == "File" for n in nodes),
                "classes": sum(n["type"] == "Class" for n in nodes),
                "functions": sum(n["type"] == "Function" for n in nodes),
                "inherits_relationships": sum(
                    r["type"] == "INHERITS" for r in relationships
                ),
                "instantiates_relationships": sum(
                    r["type"] == "INSTANTIATES" for r in relationships
                ),
            },
            "nodes": nodes,
            "relationships": relationships,
        }
