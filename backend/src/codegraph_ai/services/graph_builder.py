
from codegraph_ai.services.import_resolver import ImportResolver


class CodeGraphBuilder:
    """Build an in-memory code graph from repository index data."""

    def build(self, index_data: dict) -> dict:
        nodes = []
        relationships = []

        node_ids = set()
        relationship_ids = set()
        file_nodes = {}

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

        # 1. Create file nodes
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

        # 2. Create class and function nodes
        for symbol in index_data.get("symbols", []):
            file_path = symbol["file"]
            file_id = file_nodes.get(file_path)

            if not file_id:
                continue

            symbol_name = symbol["qualified_name"]
            symbol_id = f"symbol:{file_path}:{symbol_name}"

            add_node(
                symbol_id,
                symbol["type"].capitalize(),
                name=symbol["name"],
                qualified_name=symbol_name,
                file=file_path,
                start_line=symbol.get("start_line"),
                end_line=symbol.get("end_line"),
            )

            add_relationship(file_id, symbol_id, "CONTAINS")

        # 3. Link methods to their containing classes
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

        # 4. Resolve Python imports between indexed files
        import_resolver = ImportResolver(list(file_nodes.keys()))

        for imported in index_data.get("imports", []):
            source_file = imported["file"]
            source_id = file_nodes.get(source_file)

            if not source_id:
                continue

            statement = imported["statement"].strip()

            target_files = import_resolver.resolve(
                source_file,
                statement,
            )

            for target_file in target_files:
                target_id = file_nodes.get(target_file)

                if target_id:
                    add_relationship(source_id, target_id, "IMPORTS")

        return {
            "summary": {
                "nodes": len(nodes),
                "relationships": len(relationships),
                "files": sum(n["type"] == "File" for n in nodes),
                "classes": sum(n["type"] == "Class" for n in nodes),
                "functions": sum(n["type"] == "Function" for n in nodes),
            },
            "nodes": nodes,
            "relationships": relationships,
        }
