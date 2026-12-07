from codegraph_ai.services.graph_builder import CodeGraphBuilder


def test_empty_graph():
    builder = CodeGraphBuilder()

    graph = builder.build({
        "workspace": "/tmp/project",
        "files": [],
        "symbols": [],
        "imports": [],
    })

    assert graph["nodes"] == []
    assert graph["relationships"] == []
    assert graph["summary"]["nodes"] == 0
    assert graph["summary"]["relationships"] == 0

def test_graph_node_and_relationship_creation():
    builder = CodeGraphBuilder()

    index_data = {
        "workspace": "/tmp/project",
        "files": [
            {
                "path": "main.py",
                "language": "python",
                "size_bytes": 100,
            }
        ],
        "symbols": [
            {
                "name": "hello",
                "qualified_name": "hello",
                "type": "function",
                "file": "main.py",
                "start_line": 1,
                "end_line": 2,
            }
        ],
        "imports": [],
    }

    graph = builder.build(index_data)

    assert graph["summary"]["nodes"] == 2
    assert graph["summary"]["files"] == 1
    assert graph["summary"]["functions"] == 1
    assert graph["summary"]["relationships"] == 1

    assert graph["relationships"][0]["type"] == "CONTAINS"

def test_duplicate_relationships_are_prevented():
    builder = CodeGraphBuilder()

    index_data = {
        "workspace": "/tmp/project",
        "files": [
            {
                "path": "main.py",
                "language": "python",
                "size_bytes": 100,
            }
        ],
        "symbols": [
            {
                "name": "hello",
                "qualified_name": "hello",
                "type": "function",
                "file": "main.py",
                "start_line": 1,
                "end_line": 2,
            }
        ],
        "imports": [],
    }

    graph = builder.build(index_data)

    relationships = graph["relationships"]

    assert len(relationships) == len({
        (r["source"], r["target"], r["type"])
        for r in relationships
    })
def test_class_method_relationship():
    builder = CodeGraphBuilder()

    index_data = {
        "workspace": "/tmp/project",
        "files": [
            {
                "path": "main.py",
                "language": "python",
                "size_bytes": 100,
            }
        ],
        "symbols": [
            {
                "name": "User",
                "qualified_name": "User",
                "type": "class",
                "file": "main.py",
                "start_line": 1,
                "end_line": 5,
            },
            {
                "name": "get_name",
                "qualified_name": "User.get_name",
                "type": "function",
                "file": "main.py",
                "start_line": 2,
                "end_line": 3,
            },
        ],
        "imports": [],
    }

    graph = builder.build(index_data)

    defines = [
        r for r in graph["relationships"]
        if r["type"] == "DEFINES"
    ]

    assert len(defines) == 1
    assert defines[0]["source"].endswith(":User")
    assert defines[0]["target"].endswith(":User.get_name")

def test_import_relationship():
    builder = CodeGraphBuilder()

    index_data = {
        "workspace": "/tmp/project",
        "files": [
            {
                "path": "main.py",
                "language": "python",
                "size_bytes": 100,
            },
            {
                "path": "utils.py",
                "language": "python",
                "size_bytes": 50,
            },
        ],
        "symbols": [],
        "imports": [
            {
                "file": "main.py",
                "statement": "import utils",
            }
        ],
    }

    graph = builder.build(index_data)

    imports = [
        r for r in graph["relationships"]
        if r["type"] == "IMPORTS"
    ]

    assert len(imports) == 1
    assert imports[0]["source"] == "file:main.py"
    assert imports[0]["target"] == "file:utils.py"