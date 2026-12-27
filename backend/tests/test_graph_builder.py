
from codegraph_ai.services.graph_builder import CodeGraphBuilder
from codegraph_ai.services.repository_indexer import RepositoryIndexer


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


def test_symbol_node_copies_indexed_span_and_omits_legacy_missing_span(tmp_path):
    source = "@mark\ndef greet():\n    pass\n"
    (tmp_path / "main.py").write_text(source, encoding="utf-8")

    index_data = RepositoryIndexer().index(str(tmp_path))
    index_data["files"].append({
        "path": "legacy.py",
        "language": "python",
        "size_bytes": 10,
    })
    index_data["symbols"].append({
        "name": "legacy",
        "qualified_name": "legacy",
        "type": "function",
        "file": "legacy.py",
        "start_line": 1,
        "end_line": 2,
    })

    graph = CodeGraphBuilder().build(index_data)

    assert [node["id"] for node in graph["nodes"]] == [
        "file:main.py",
        "file:legacy.py",
        "symbol:main.py:greet",
        "symbol:legacy.py:legacy",
    ]

    indexed_symbol = next(
        node
        for node in graph["nodes"]
        if node["id"] == "symbol:main.py:greet"
    )
    legacy_symbol = next(
        node
        for node in graph["nodes"]
        if node["id"] == "symbol:legacy.py:legacy"
    )

    assert indexed_symbol["span"] == {
        "start_byte": 0,
        "end_byte": 27,
        "start_line": 1,
        "start_column": 1,
        "end_line": 3,
        "end_column": 9,
    }
    assert "span" not in legacy_symbol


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


def test_import_relationship_preserves_source_location():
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
                "start_line": 3,
            }
        ],
    }

    graph = builder.build(index_data)

    imports = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "IMPORTS"
    ]

    assert imports == [
        {
            "source": "file:main.py",
            "target": "file:utils.py",
            "type": "IMPORTS",
            "file": "main.py",
            "line": 3,
            "locations": [{"file": "main.py", "line": 3}],
        }
    ]


def test_function_call_relationship():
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
                "name": "helper",
                "qualified_name": "helper",
                "type": "function",
                "file": "main.py",
                "start_line": 1,
                "end_line": 2,
            },
            {
                "name": "main",
                "qualified_name": "main",
                "type": "function",
                "file": "main.py",
                "start_line": 4,
                "end_line": 5,
            },
        ],
        "imports": [],
        "calls": [
            {
                "file": "main.py",
                "caller": "main",
                "callee": "helper",
                "line": 5,
            }
        ],
    }

    graph = builder.build(index_data)

    calls = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    ]

    assert len(calls) == 1
    assert calls[0]["source"] == "symbol:main.py:main"
    assert calls[0]["target"] == "symbol:main.py:helper"


def test_call_relationship_preserves_source_location():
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
                "name": "helper",
                "qualified_name": "helper",
                "type": "function",
                "file": "main.py",
                "start_line": 1,
                "end_line": 2,
            },
            {
                "name": "main",
                "qualified_name": "main",
                "type": "function",
                "file": "main.py",
                "start_line": 4,
                "end_line": 5,
            },
        ],
        "imports": [],
        "calls": [
            {
                "file": "main.py",
                "caller": "main",
                "callee": "helper",
                "line": 5,
            }
        ],
    }

    graph = builder.build(index_data)

    calls = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    ]

    assert calls == [
        {
            "source": "symbol:main.py:main",
            "target": "symbol:main.py:helper",
            "type": "CALLS",
            "file": "main.py",
            "line": 5,
            "locations": [{"file": "main.py", "line": 5}],
        }
    ]


def test_top_level_call_does_not_resolve_to_class_method(tmp_path):
    source = """
class Worker:
    def reset(self):
        pass

def run():
    reset()
"""

    (tmp_path / "main.py").write_text(source, encoding="utf-8")

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    calls = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    ]

    assert calls == []


def test_self_method_calls_resolve_within_correct_class(tmp_path):
    source = """
class PaymentService:
    def save(self):
        self.save()

class UserService:
    def save(self):
        self.save()
"""

    (tmp_path / "main.py").write_text(source, encoding="utf-8")

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    calls = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    ]

    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

    call_pairs = {
        (
            nodes[rel["source"]]["qualified_name"],
            nodes[rel["target"]]["qualified_name"],
        )
        for rel in calls
    }

    assert call_pairs == {
        ("PaymentService.save", "PaymentService.save"),
        ("UserService.save", "UserService.save"),
    }


def test_cross_file_function_call_relationship(tmp_path):
    utils_source = """
def helper():
    pass
"""

    main_source = """
from utils import helper

def main():
    helper()
"""

    (tmp_path / "utils.py").write_text(
        utils_source, encoding="utf-8"
    )
    (tmp_path / "main.py").write_text(
        main_source, encoding="utf-8"
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

    call_relationships = [
        rel
        for rel in graph["relationships"]
        if rel["type"] == "CALLS"
    ]

    assert len(call_relationships) == 1

    relationship = call_relationships[0]

    assert nodes[relationship["source"]]["qualified_name"] == "main"
    assert nodes[relationship["target"]]["qualified_name"] == "helper"
    assert nodes[relationship["target"]]["file"] == "utils.py"


def test_cross_file_function_call_with_import_alias(tmp_path):
    utils_source = """
def helper():
    pass
"""

    main_source = """
from utils import helper as h

def main():
    h()
"""

    (tmp_path / "utils.py").write_text(
        utils_source, encoding="utf-8"
    )
    (tmp_path / "main.py").write_text(
        main_source, encoding="utf-8"
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

    calls = [
        rel for rel in graph["relationships"]
        if rel["type"] == "CALLS"
    ]

    assert len(calls) == 1

    assert nodes[calls[0]["source"]]["qualified_name"] == "main"
    assert nodes[calls[0]["target"]]["qualified_name"] == "helper"
    assert nodes[calls[0]["target"]]["file"] == "utils.py"


def test_cross_file_function_call_with_module_alias(tmp_path):
    utils_source = """
def helper():
    pass
"""

    main_source = """
import utils as u

def main():
    u.helper()
"""

    (tmp_path / "utils.py").write_text(
        utils_source, encoding="utf-8"
    )
    (tmp_path / "main.py").write_text(
        main_source, encoding="utf-8"
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

    calls = [
        rel for rel in graph["relationships"]
        if rel["type"] == "CALLS"
    ]

    assert len(calls) == 1
    assert nodes[calls[0]["source"]]["qualified_name"] == "main"
    assert nodes[calls[0]["target"]]["qualified_name"] == "helper"
    assert nodes[calls[0]["target"]]["file"] == "utils.py"


def test_calls_resolve_through_one_module_level_reexport(tmp_path):
    (tmp_path / "impl.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "facade.py").write_text(
        "from impl import target\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from facade import target\n"
        "\n"
        "def main():\n"
        "    target()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == {
        ("symbol:main.py:main", "symbol:impl.py:target"),
    }


def test_unresolved_ambiguous_facade_import_does_not_fall_back_to_local_function(
    tmp_path,
):
    (tmp_path / "impl.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "impl.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "facade.py").write_text(
        "def target():\n"
        "    pass\n"
        "\n"
        "from impl import target\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from facade import target\n"
        "\n"
        "def main():\n"
        "    target()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == set()


def test_facade_function_definition_after_unresolved_import_resolves_call(
    tmp_path,
):
    (tmp_path / "impl.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "impl.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "facade.py").write_text(
        "from impl import target\n"
        "\n"
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from facade import target\n"
        "\n"
        "def main():\n"
        "    target()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == {
        ("symbol:main.py:main", "symbol:facade.py:target"),
    }


def test_function_local_import_bindings_resolve_within_their_scope(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def first_target():\n    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "beta.py").write_text(
        "def second_target():\n    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def call_alpha():\n"
        "    from alpha import first_target as run\n"
        "    run()\n"
        "\n"
        "def call_beta():\n"
        "    from beta import second_target as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == {
        (
            "symbol:main.py:call_alpha",
            "symbol:alpha.py:first_target",
        ),
        (
            "symbol:main.py:call_beta",
            "symbol:beta.py:second_target",
        ),
    }


def test_module_level_import_rebinding_uses_latest_binding(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def first_target():\n    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "beta.py").write_text(
        "def second_target():\n    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from alpha import first_target as run\n"
        "from beta import second_target as run\n"
        "\n"
        "def main():\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == {
        (
            "symbol:main.py:main",
            "symbol:beta.py:second_target",
        ),
    }


def test_function_local_assignment_shadows_import_alias(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def first_target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def main():\n"
        "    from alpha import first_target as run\n"
        "    run = None\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == set()


def test_function_local_bindings_are_resolved_at_call_sites(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def run():\n"
        "    pass\n"
        "\n"
        "def assignment_after_call():\n"
        "    from alpha import target as run\n"
        "    run()\n"
        "    run = None\n"
        "    run()\n"
        "\n"
        "def import_after_call():\n"
        "    run()\n"
        "    from alpha import target as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_edges = sorted(
        (
            relationship["source"],
            relationship["target"],
            tuple(location["line"] for location in relationship["locations"]),
        )
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    )

    assert call_edges == [
        (
            "symbol:main.py:assignment_after_call",
            "symbol:alpha.py:target",
            (6,),
        ),
        (
            "symbol:main.py:import_after_call",
            "symbol:alpha.py:target",
            (13,),
        ),
    ]


def test_conditional_function_local_imports_keep_all_feasible_targets(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "beta.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def caller(flag):\n"
        "    if flag:\n"
        "        from alpha import target as run\n"
        "    else:\n"
        "        from beta import target as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_edges = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_edges == {
        ("symbol:main.py:caller", "symbol:alpha.py:target"),
        ("symbol:main.py:caller", "symbol:beta.py:target"),
    }


def test_literal_boolean_conditions_exclude_infeasible_import_targets(tmp_path):
    for module in ("alpha", "beta"):
        (tmp_path / f"{module}.py").write_text(
            "def target():\n"
            "    pass\n",
            encoding="utf-8",
        )
    (tmp_path / "main.py").write_text(
        "def always_true():\n"
        "    if True:\n"
        "        from alpha import target as run\n"
        "    else:\n"
        "        from beta import target as run\n"
        "    run()\n"
        "\n"
        "def always_false():\n"
        "    if False:\n"
        "        from alpha import target as run\n"
        "    else:\n"
        "        from beta import target as run\n"
        "    run()\n"
        "\n"
        "def false_without_else():\n"
        "    from alpha import target as run\n"
        "    if False:\n"
        "        from beta import target as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_edges = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_edges == {
        ("symbol:main.py:always_true", "symbol:alpha.py:target"),
        ("symbol:main.py:always_false", "symbol:beta.py:target"),
        ("symbol:main.py:false_without_else", "symbol:alpha.py:target"),
    }


def test_while_loop_preserves_zero_iteration_import_binding(tmp_path):
    for module in ("alpha", "beta"):
        (tmp_path / f"{module}.py").write_text(
            "def target():\n"
            "    pass\n",
            encoding="utf-8",
        )
    (tmp_path / "main.py").write_text(
        "def caller(flag):\n"
        "    from alpha import target as run\n"
        "    while flag:\n"
        "        from beta import target as run\n"
        "        flag = False\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_edges = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_edges == {
        ("symbol:main.py:caller", "symbol:alpha.py:target"),
        ("symbol:main.py:caller", "symbol:beta.py:target"),
    }


def test_try_except_function_local_imports_keep_all_feasible_targets(tmp_path):
    for module in ("alpha", "beta"):
        (tmp_path / f"{module}.py").write_text(
            "def target():\n"
            "    pass\n",
            encoding="utf-8",
        )
    (tmp_path / "main.py").write_text(
        "def caller():\n"
        "    try:\n"
        "        from beta import target as run\n"
        "    except ImportError:\n"
        "        from alpha import target as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_edges = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_edges == {
        ("symbol:main.py:caller", "symbol:alpha.py:target"),
        ("symbol:main.py:caller", "symbol:beta.py:target"),
    }


def test_boolean_match_function_local_imports_keep_all_feasible_targets(
    tmp_path,
):
    for module in ("alpha", "beta", "gamma"):
        (tmp_path / f"{module}.py").write_text(
            "def target():\n"
            "    pass\n",
            encoding="utf-8",
        )
    (tmp_path / "main.py").write_text(
        "def caller(flag):\n"
        "    from gamma import target as run\n"
        "    match flag:\n"
        "        case True:\n"
        "            from alpha import target as run\n"
        "        case False:\n"
        "            from beta import target as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_edges = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_edges == {
        ("symbol:main.py:caller", "symbol:alpha.py:target"),
        ("symbol:main.py:caller", "symbol:beta.py:target"),
        ("symbol:main.py:caller", "symbol:gamma.py:target"),
    }


def test_boolean_match_constant_guards_keep_only_feasible_targets(tmp_path):
    for module in ("alpha", "beta", "gamma"):
        (tmp_path / f"{module}.py").write_text(
            "def target():\n"
            "    pass\n",
            encoding="utf-8",
        )
    (tmp_path / "main.py").write_text(
        "def caller(flag):\n"
        "    from gamma import target as run\n"
        "    match flag:\n"
        "        case True if True:\n"
        "            from alpha import target as run\n"
        "        case False if False:\n"
        "            from beta import target as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_edges = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_edges == {
        ("symbol:main.py:caller", "symbol:alpha.py:target"),
        ("symbol:main.py:caller", "symbol:gamma.py:target"),
    }


def test_conditional_function_local_import_merges_prior_binding(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "beta.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def caller(flag):\n"
        "    from alpha import target as run\n"
        "    if flag:\n"
        "        from beta import target as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_edges = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_edges == {
        ("symbol:main.py:caller", "symbol:alpha.py:target"),
        ("symbol:main.py:caller", "symbol:beta.py:target"),
    }


def test_conditional_assignment_blocks_only_its_branch_binding(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "beta.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def caller(flag):\n"
        "    if flag:\n"
        "        from alpha import target as run\n"
        "    else:\n"
        "        from beta import target as run\n"
        "        run = None\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_edges = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_edges == {
        ("symbol:main.py:caller", "symbol:alpha.py:target"),
    }


def test_sequential_function_local_imports_keep_latest_binding(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "beta.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def caller():\n"
        "    from alpha import target as run\n"
        "    from beta import target as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_edges = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_edges == {
        ("symbol:main.py:caller", "symbol:beta.py:target"),
    }


def test_function_local_duplicate_import_alias_uses_last_binding_in_statement(
    tmp_path,
):
    (tmp_path / "alpha.py").write_text(
        "def first():\n"
        "    pass\n"
        "\n"
        "def second():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def caller():\n"
        "    from alpha import first as run, second as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == {
        ("symbol:main.py:caller", "symbol:alpha.py:second"),
    }


def test_unresolved_function_local_import_blocks_module_import_alias(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from alpha import target as run\n"
        "\n"
        "def caller():\n"
        "    run()\n"
        "    from missing import target as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_relationships = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    ]

    assert call_relationships == []


def test_unresolved_function_local_plain_import_blocks_module_import_alias(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from alpha import target as run\n"
        "\n"
        "def caller():\n"
        "    run()\n"
        "    import missing as run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_relationships = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    ]

    assert call_relationships == []


def test_unresolved_module_imports_block_earlier_import_aliases(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from alpha import target as from_run\n"
        "from missing import target as from_run\n"
        "from alpha import target as plain_run\n"
        "import missing as plain_run\n"
        "\n"
        "def caller():\n"
        "    from_run()\n"
        "    plain_run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_relationships = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    ]

    assert call_relationships == []


def test_unresolved_later_plain_import_alias_blocks_earlier_resolved_alias(
    tmp_path,
):
    (tmp_path / "alpha.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "import alpha as run, missing as run\n"
        "\n"
        "def caller():\n"
        "    run()\n"
        "    run.target()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_relationships = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    ]

    assert call_relationships == []


def test_function_local_augmented_assignment_shadows_import_alias(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def first_target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def main():\n"
        "    from alpha import first_target as run\n"
        "    run += 1\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == set()


def test_module_level_assignment_shadows_import_alias(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def first_target():\n    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from alpha import first_target as run\n"
        "run = None\n"
        "\n"
        "def main():\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    calls = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    ]

    assert calls == []


def test_module_level_annotation_without_value_does_not_shadow_import_alias(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def first_target():\n    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from alpha import first_target as run\n"
        "run: object\n"
        "\n"
        "def main():\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == {
        (
            "symbol:main.py:main",
            "symbol:alpha.py:first_target",
        ),
    }


# --------------------------------------------------
# INHERITANCE TESTS
# --------------------------------------------------


def test_same_file_class_inheritance(tmp_path):
    source = """
class Account:
    pass

class SavingsAccount(Account):
    pass
"""

    (tmp_path / "models.py").write_text(
        source, encoding="utf-8"
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

    inheritance = [
        rel for rel in graph["relationships"]
        if rel["type"] == "INHERITS"
    ]

    assert len(inheritance) == 1

    relationship = inheritance[0]

    assert nodes[relationship["source"]]["name"] == "SavingsAccount"
    assert nodes[relationship["target"]]["name"] == "Account"
    assert graph["summary"]["inherits_relationships"] == 1


def test_inheritance_relationship_preserves_source_location(tmp_path):
    source = "class Base:\n    pass\n\nclass Derived(Base):\n    pass\n"
    (tmp_path / "models.py").write_text(source, encoding="utf-8")

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    inheritance = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "INHERITS"
    ]

    assert inheritance == [
        {
            "source": "symbol:models.py:Derived",
            "target": "symbol:models.py:Base",
            "type": "INHERITS",
            "file": "models.py",
            "line": 4,
            "span": {
                "start_byte": 36,
                "end_byte": 40,
                "start_line": 4,
                "start_column": 15,
                "end_line": 4,
                "end_column": 19,
            },
            "locations": [{
                "file": "models.py",
                "line": 4,
                "span": {
                    "start_byte": 36,
                    "end_byte": 40,
                    "start_line": 4,
                    "start_column": 15,
                    "end_line": 4,
                    "end_column": 19,
                },
            }],
        }
    ]


def test_multiple_class_inheritance(tmp_path):
    source = """
class Account:
    pass

class Auditable:
    pass

class PremiumAccount(Account, Auditable):
    pass
"""

    (tmp_path / "models.py").write_text(
        source, encoding="utf-8"
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

    inheritance = [
        rel for rel in graph["relationships"]
        if rel["type"] == "INHERITS"
    ]

    assert len(inheritance) == 2

    inheritance_pairs = {
        (
            nodes[rel["source"]]["name"],
            nodes[rel["target"]]["name"],
        )
        for rel in inheritance
    }

    assert inheritance_pairs == {
        ("PremiumAccount", "Account"),
        ("PremiumAccount", "Auditable"),
    }

    assert graph["summary"]["inherits_relationships"] == 2


def test_cross_file_class_inheritance(tmp_path):
    models_source = """
class Account:
    pass
"""

    services_source = """
from models import Account

class SavingsAccount(Account):
    pass
"""

    (tmp_path / "models.py").write_text(
        models_source, encoding="utf-8"
    )
    (tmp_path / "services.py").write_text(
        services_source, encoding="utf-8"
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

    inheritance = [
        rel for rel in graph["relationships"]
        if rel["type"] == "INHERITS"
    ]

    assert len(inheritance) == 1

    relationship = inheritance[0]

    assert nodes[relationship["source"]]["name"] == "SavingsAccount"
    assert nodes[relationship["source"]]["file"] == "services.py"

    assert nodes[relationship["target"]]["name"] == "Account"
    assert nodes[relationship["target"]]["file"] == "models.py"


def test_cross_file_class_inheritance_with_import_alias(tmp_path):
    models_source = """
class Account:
    pass
"""

    services_source = """
from models import Account as Base

class SavingsAccount(Base):
    pass
"""

    (tmp_path / "models.py").write_text(
        models_source, encoding="utf-8"
    )
    (tmp_path / "services.py").write_text(
        services_source, encoding="utf-8"
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

    inheritance = [
        rel for rel in graph["relationships"]
        if rel["type"] == "INHERITS"
    ]

    assert len(inheritance) == 1

    relationship = inheritance[0]

    assert nodes[relationship["source"]]["name"] == "SavingsAccount"
    assert nodes[relationship["target"]]["name"] == "Account"
    assert nodes[relationship["target"]]["file"] == "models.py"


# --------------------------------------------------
# INSTANTIATION TESTS
# --------------------------------------------------


def test_instantiation_relationship_preserves_source_location(tmp_path):
    source = "class Widget:\n    pass\n\ndef build():\n    return Widget()\n"
    (tmp_path / "main.py").write_text(source, encoding="utf-8")

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    instantiations = [
        relationship
        for relationship in graph["relationships"]
        if relationship["type"] == "INSTANTIATES"
    ]

    assert instantiations == [
        {
            "source": "symbol:main.py:build",
            "target": "symbol:main.py:Widget",
            "type": "INSTANTIATES",
            "file": "main.py",
            "line": 5,
            "span": {
                "start_byte": 48,
                "end_byte": 56,
                "start_line": 5,
                "start_column": 12,
                "end_line": 5,
                "end_column": 20,
            },
            "locations": [{
                "file": "main.py",
                "line": 5,
                "span": {
                    "start_byte": 48,
                    "end_byte": 56,
                    "start_line": 5,
                    "start_column": 12,
                    "end_line": 5,
                    "end_column": 20,
                },
            }],
        }
    ]


def test_same_file_class_instantiation(tmp_path):
    source = """
class Account:
    pass

def create_account():
    return Account()
"""

    (tmp_path / "models.py").write_text(source, encoding="utf-8")

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {node["id"]: node for node in graph["nodes"]}

    instantiations = [
        rel for rel in graph["relationships"]
        if rel["type"] == "INSTANTIATES"
    ]

    assert len(instantiations) == 1

    relationship = instantiations[0]

    assert nodes[relationship["source"]]["qualified_name"] == "create_account"
    assert nodes[relationship["target"]]["name"] == "Account"
    assert graph["summary"]["instantiates_relationships"] == 1


def test_cross_file_class_instantiation(tmp_path):
    models_source = """
class Account:
    pass
"""

    services_source = """
from models import Account

def create_account():
    return Account()
"""

    (tmp_path / "models.py").write_text(models_source, encoding="utf-8")
    (tmp_path / "services.py").write_text(services_source, encoding="utf-8")

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {node["id"]: node for node in graph["nodes"]}

    instantiations = [
        rel for rel in graph["relationships"]
        if rel["type"] == "INSTANTIATES"
    ]

    assert len(instantiations) == 1

    relationship = instantiations[0]

    assert nodes[relationship["source"]]["qualified_name"] == "create_account"
    assert nodes[relationship["target"]]["name"] == "Account"
    assert nodes[relationship["target"]]["file"] == "models.py"


def test_class_instantiation_with_import_alias(tmp_path):
    models_source = """
class Account:
    pass
"""

    services_source = """
from models import Account as Savings

def create_account():
    return Savings()
"""

    (tmp_path / "models.py").write_text(models_source, encoding="utf-8")
    (tmp_path / "services.py").write_text(services_source, encoding="utf-8")

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {node["id"]: node for node in graph["nodes"]}

    instantiations = [
        rel for rel in graph["relationships"]
        if rel["type"] == "INSTANTIATES"
    ]

    assert len(instantiations) == 1

    relationship = instantiations[0]

    assert nodes[relationship["target"]]["name"] == "Account"
    assert nodes[relationship["target"]]["file"] == "models.py"


def test_class_instantiation_with_module_alias(tmp_path):
    models_source = """
class Account:
    pass
"""

    services_source = """
import models as m

def create_account():
    return m.Account()
"""

    (tmp_path / "models.py").write_text(models_source, encoding="utf-8")
    (tmp_path / "services.py").write_text(services_source, encoding="utf-8")

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    nodes = {node["id"]: node for node in graph["nodes"]}

    instantiations = [
        rel for rel in graph["relationships"]
        if rel["type"] == "INSTANTIATES"
    ]

    assert len(instantiations) == 1

    relationship = instantiations[0]

    assert nodes[relationship["target"]]["name"] == "Account"
    assert nodes[relationship["target"]]["file"] == "models.py"


def test_unresolved_class_instantiation_does_not_create_relationship(tmp_path):
    source = """
def create_account():
    return UnknownAccount()
"""

    (tmp_path / "services.py").write_text(source, encoding="utf-8")

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    instantiations = [
        rel for rel in graph["relationships"]
        if rel["type"] == "INSTANTIATES"
    ]

    assert instantiations == []
    assert graph["summary"]["instantiates_relationships"] == 0


def test_source_relationships_aggregate_sorted_locations_without_deduplicating():
    def span(start_byte=None, end_byte=None, *, line=2):
        result = {
            "start_line": line,
            "start_column": 1,
            "end_line": line,
            "end_column": 2,
        }
        if start_byte is not None:
            result["start_byte"] = start_byte
        if end_byte is not None:
            result["end_byte"] = end_byte
        return result

    def occurrence_spans(line):
        return [
            span(20, 30, line=line),
            span(10, 25, line=line),
            span(10, 25, line=line),
            span(10, 20, line=line),
            span(30, line=line),
            span(end_byte=5, line=line),
            None,
        ]

    def located_records(base, line, later_line, line_field="line"):
        records = [
            {**base, line_field: line, "span": item_span}
            if item_span is not None
            else {**base, line_field: line}
            for item_span in occurrence_spans(line)
        ]
        records.append({
            **base,
            line_field: later_line,
            "span": span(1, 2, line=later_line),
        })
        records.append(base.copy())
        return records

    graph = CodeGraphBuilder().build({
        "workspace": "/tmp/project",
        "files": [
            {"path": "main.py", "language": "python", "size_bytes": 100},
            {"path": "utils.py", "language": "python", "size_bytes": 100},
            {"path": "models.py", "language": "python", "size_bytes": 100},
        ],
        "symbols": [
            {"name": "main", "qualified_name": "main", "type": "function", "file": "main.py", "start_line": 1, "end_line": 20},
            {"name": "build", "qualified_name": "build", "type": "function", "file": "main.py", "start_line": 1, "end_line": 20},
            {"name": "helper", "qualified_name": "helper", "type": "function", "file": "main.py", "start_line": 1, "end_line": 2},
            {"name": "Widget", "qualified_name": "Widget", "type": "class", "file": "main.py", "start_line": 1, "end_line": 2},
            {"name": "Base", "qualified_name": "Base", "type": "class", "file": "models.py", "start_line": 1, "end_line": 2},
            {"name": "Derived", "qualified_name": "Derived", "type": "class", "file": "models.py", "start_line": 4, "end_line": 5},
        ],
        "imports": located_records(
            {"file": "main.py", "statement": "import utils"},
            2,
            10,
            line_field="start_line",
        ),
        "calls": located_records(
            {"file": "main.py", "caller": "main", "callee": "helper"},
            2,
            14,
        ),
        "inheritance": located_records(
            {"file": "models.py", "child": "Derived", "parent": "Base"},
            4,
            6,
        ),
        "instantiations": located_records(
            {"file": "main.py", "caller": "build", "class_name": "Widget"},
            2,
            8,
        ),
    })

    by_type = {
        relationship_type: [
            relationship
            for relationship in graph["relationships"]
            if relationship["type"] == relationship_type
        ]
        for relationship_type in {
            "CALLS", "IMPORTS", "INHERITS", "INSTANTIATES"
        }
    }

    expected_same_line_spans = [
        span(10, 20),
        span(10, 25),
        span(10, 25),
        span(20, 30),
        span(30),
        span(end_byte=5),
        None,
    ]

    def expected_locations(file_path, line, later_line):
        locations = []
        for item_span in expected_same_line_spans:
            location = {"file": file_path, "line": line}
            if item_span is not None:
                expected_span = item_span.copy()
                expected_span["start_line"] = line
                expected_span["end_line"] = line
                location["span"] = expected_span
            locations.append(location)
        locations.extend([
            {
                "file": file_path,
                "line": later_line,
                "span": span(1, 2, line=later_line),
            },
            {"file": file_path},
        ])
        return locations

    expected_call_locations = expected_locations("main.py", 2, 14)
    expected_import_locations = expected_locations("main.py", 2, 10)
    expected_instantiation_locations = expected_locations("main.py", 2, 8)
    for relationship_type, expected_by_type in (
        ("CALLS", expected_call_locations),
        ("IMPORTS", expected_import_locations),
        ("INSTANTIATES", expected_instantiation_locations),
    ):
        assert len(by_type[relationship_type]) == 1
        assert by_type[relationship_type][0]["locations"] == expected_by_type
        assert by_type[relationship_type][0]["file"] == "main.py"
        assert by_type[relationship_type][0]["line"] == 2
        assert by_type[relationship_type][0]["span"] == expected_by_type[0]["span"]

    assert len(by_type["INHERITS"]) == 1
    assert by_type["INHERITS"][0]["locations"] == expected_locations(
        "models.py", 4, 6
    )
    assert by_type["INHERITS"][0]["file"] == "models.py"
    assert by_type["INHERITS"][0]["line"] == 4
    assert by_type["INHERITS"][0]["span"] == expected_locations(
        "models.py", 4, 6
    )[0]["span"]

    no_span_first_graph = CodeGraphBuilder().build({
        "workspace": "/tmp/project",
        "files": [
            {"path": "main.py", "language": "python", "size_bytes": 100},
        ],
        "symbols": [
            {"name": "helper", "qualified_name": "helper", "type": "function", "file": "main.py", "start_line": 1, "end_line": 2},
            {"name": "main", "qualified_name": "main", "type": "function", "file": "main.py", "start_line": 4, "end_line": 5},
        ],
        "imports": [],
        "calls": [
            {"file": "main.py", "caller": "main", "callee": "helper", "line": 2, "span": span(5, 10)},
            {"file": "main.py", "caller": "main", "callee": "helper", "line": 1},
        ],
    })
    no_span_first_call = next(
        relationship
        for relationship in no_span_first_graph["relationships"]
        if relationship["type"] == "CALLS"
    )
    assert no_span_first_call["locations"] == [
        {"file": "main.py", "line": 1},
        {"file": "main.py", "line": 2, "span": span(5, 10)},
    ]
    assert no_span_first_call["file"] == "main.py"
    assert no_span_first_call["line"] == 1
    assert "span" not in no_span_first_call

    keys = [
        (relationship["source"], relationship["target"], relationship["type"])
        for relationship in graph["relationships"]
    ]
    assert len(keys) == len(set(keys))
    assert keys == [
        ("file:main.py", "symbol:main.py:main", "CONTAINS"),
        ("file:main.py", "symbol:main.py:build", "CONTAINS"),
        ("file:main.py", "symbol:main.py:helper", "CONTAINS"),
        ("file:main.py", "symbol:main.py:Widget", "CONTAINS"),
        ("file:models.py", "symbol:models.py:Base", "CONTAINS"),
        ("file:models.py", "symbol:models.py:Derived", "CONTAINS"),
        ("file:main.py", "file:utils.py", "IMPORTS"),
        ("symbol:main.py:main", "symbol:main.py:helper", "CALLS"),
        ("symbol:models.py:Derived", "symbol:models.py:Base", "INHERITS"),
        ("symbol:main.py:build", "symbol:main.py:Widget", "INSTANTIATES"),
    ]
    assert len(by_type["CALLS"]) == 1
    assert len(by_type["IMPORTS"]) == 1
    assert len(by_type["INHERITS"]) == 1
    assert len(by_type["INSTANTIATES"]) == 1
    assert graph["summary"]["relationships"] == 10
    assert [relationship["type"] for relationship in graph["relationships"]] == [
        "CONTAINS",
        "CONTAINS",
        "CONTAINS",
        "CONTAINS",
        "CONTAINS",
        "CONTAINS",
        "IMPORTS",
        "CALLS",
        "INHERITS",
        "INSTANTIATES",
    ]


def test_function_local_del_shadows_import_alias(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def first_target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def main():\n"
        "    from alpha import first_target as run\n"
        "    del run\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == set()


def test_function_local_unpacking_assignment_shadows_import_alias(tmp_path):
    (tmp_path / "alpha.py").write_text(
        "def first_target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def main():\n"
        "    from alpha import first_target as run\n"
        "    run, other = (None, None)\n"
        "    run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == set()


def test_function_local_starred_unpacking_assignment_shadows_import_alias(
    tmp_path,
):
    (tmp_path / "alpha.py").write_text(
        "def target():\n"
        "    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "def caller(flag):\n"
        "    from alpha import target as run\n"
        "    if flag:\n"
        "        *run, rest = [1, 2]\n"
        "        run()\n",
        encoding="utf-8",
    )

    index_data = RepositoryIndexer().index(str(tmp_path))
    graph = CodeGraphBuilder().build(index_data)

    call_pairs = {
        (relationship["source"], relationship["target"])
        for relationship in graph["relationships"]
        if relationship["type"] == "CALLS"
    }

    assert call_pairs == set()
    assert any(
        assignment["name"] == "run"
        for assignment in index_data["assignments"]
    )
