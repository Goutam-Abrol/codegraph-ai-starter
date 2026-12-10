
from codegraph_ai.services.import_resolver import ImportResolver


class CodeGraphBuilder:
    """Build an in-memory code graph from repository index data."""

    def build(self, index_data: dict) -> dict:
        nodes = []
        relationships = []

        node_ids = set()
        relationship_ids = set()
        file_nodes = {}
        symbol_nodes = {}
        symbols_by_name = {}
        classes_by_name = {}

        def add_node(node_id: str, node_type: str, **properties):
            if node_id not in node_ids:
                nodes.append({
                    "id": node_id,
                    "type": node_type,
                    **properties,
                })
                node_ids.add(node_id)

        def add_relationship(source: str, target: str, rel_type: str):
            relationship_id = (source, target, rel_type)

            if relationship_id not in relationship_ids:
                relationships.append({
                    "source": source,
                    "target": target,
                    "type": rel_type,
                })
                relationship_ids.add(relationship_id)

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
                    )

            # Store imported names and aliases.
            bindings = import_resolver.resolve_import_bindings(
                source_file,
                statement,
            )

            import_bindings_by_file.setdefault(
                source_file, []
            ).extend(bindings)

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

        # Helper: resolve calls using imported names and aliases.
        def resolve_imported_call(caller_file, callee_name):
            bindings = import_bindings_by_file.get(
                caller_file, []
            )

            for binding in bindings:
                local_name = binding["local_name"]
                target_file = binding["target_file"]
                imported_name = binding["imported_name"]

                # Example:
                # from utils import helper as h
                # h()
                if imported_name:
                    if callee_name == local_name:
                        target_id = find_function_target(
                            target_file,
                            imported_name,
                        )

                        if target_id:
                            return target_id

                # Example:
                # import utils as u
                # u.helper()
                #
                # Also supports:
                # from package import utils
                # utils.helper()
                else:
                    prefix = local_name + "."

                    if callee_name.startswith(prefix):
                        remaining_name = callee_name[len(prefix):]
                        function_name = remaining_name.rsplit(".", 1)[-1]

                        target_id = find_function_target(
                            target_file,
                            function_name,
                        )

                        if target_id:
                            return target_id

            return None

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

            target_id = None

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

            else:
                # First resolve imported functions and aliases.
                target_id = resolve_imported_call(
                    caller_file,
                    callee_name,
                )

                # Then resolve same-file function calls.
                if not target_id and "." not in callee_name:
                    target_id = find_function_target(
                        caller_file,
                        callee_name,
                        top_level_only="." not in caller_name,
                    )

            if target_id:
                add_relationship(
                    caller_id,
                    target_id,
                    "CALLS",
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
            )

        # 8. Return graph.
        return {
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
