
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
