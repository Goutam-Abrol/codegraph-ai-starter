
from codegraph_ai.services.repository_indexer import RepositoryIndexer


def test_excluded_directories_are_not_indexed(tmp_path):
    (tmp_path / "main.py").write_text(
        "def main():\n    pass\n",
        encoding="utf-8",
    )

    excluded_dirs = [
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
    ]

    for directory in excluded_dirs:
        folder = tmp_path / directory
        folder.mkdir()
        (folder / "hidden.py").write_text(
            "def hidden():\n    pass\n",
            encoding="utf-8",
        )

    result = RepositoryIndexer().index(str(tmp_path))

    indexed_paths = [file["path"] for file in result["files"]]

    assert indexed_paths == ["main.py"]
    assert result["summary"]["files_indexed"] == 1
    assert result["summary"]["symbols_found"] == 1


def test_symbolic_link_directories_are_not_indexed(tmp_path):
    workspace = tmp_path / "workspace"
    outside = tmp_path / "outside"

    workspace.mkdir()
    outside.mkdir()

    (workspace / "main.py").write_text(
        "def main(): pass\n",
        encoding="utf-8",
    )

    (outside / "secret.py").write_text(
        "def secret(): pass\n",
        encoding="utf-8",
    )

    (workspace / "external_link").symlink_to(
        outside,
        target_is_directory=True,
    )

    result = RepositoryIndexer().index(str(workspace))

    indexed_paths = [file["path"] for file in result["files"]]

    assert indexed_paths == ["main.py"]
    assert result["summary"]["files_indexed"] == 1


def test_oversized_files_are_skipped(tmp_path):
    (tmp_path / "main.py").write_text(
        "def main(): pass\n",
        encoding="utf-8",
    )

    (tmp_path / "large.py").write_text(
        "x" * (RepositoryIndexer.MAX_FILE_SIZE + 1),
        encoding="utf-8",
    )

    result = RepositoryIndexer().index(str(tmp_path))

    indexed_paths = [file["path"] for file in result["files"]]

    assert indexed_paths == ["main.py"]
    assert result["summary"]["files_indexed"] == 1
    assert result["summary"]["skipped_files"] == 1


def test_total_repository_size_limit_is_enforced(tmp_path):
    indexer = RepositoryIndexer()

    indexer.MAX_TOTAL_SIZE = 30
    indexer.MAX_FILE_SIZE = 100

    (tmp_path / "first.py").write_text(
        "x" * 20,
        encoding="utf-8",
    )

    (tmp_path / "second.py").write_text(
        "y" * 20,
        encoding="utf-8",
    )

    result = indexer.index(str(tmp_path))

    assert result["summary"]["files_indexed"] == 1
    assert result["summary"]["total_size_bytes"] == 20
    assert result["summary"]["skipped_files"] == 1


def test_function_calls_are_extracted(tmp_path):
    source = """
def helper():
    pass

def main():
    helper()
"""

    (tmp_path / "main.py").write_text(
        source,
        encoding="utf-8",
    )

    result = RepositoryIndexer().index(str(tmp_path))

    assert "calls" in result

    calls = result["calls"]

    assert len(calls) == 1
    assert calls[0]["file"] == "main.py"
    assert calls[0]["caller"] == "main"
    assert calls[0]["callee"] == "helper"
    assert calls[0]["line"] == 6


def test_class_without_parent_has_no_inheritance(tmp_path):
    source = """
class Account:
    pass
"""

    (tmp_path / "models.py").write_text(
        source,
        encoding="utf-8",
    )

    result = RepositoryIndexer().index(str(tmp_path))

    assert result["inheritance"] == []
    assert result["summary"]["inheritance_found"] == 0


def test_single_class_inheritance_is_extracted(tmp_path):
    source = """
class Account:
    pass

class SavingsAccount(Account):
    pass
"""

    (tmp_path / "models.py").write_text(
        source,
        encoding="utf-8",
    )

    result = RepositoryIndexer().index(str(tmp_path))

    inheritance = result["inheritance"]

    assert len(inheritance) == 1
    assert inheritance[0]["file"] == "models.py"
    assert inheritance[0]["child"] == "SavingsAccount"
    assert inheritance[0]["parent"] == "Account"
    assert inheritance[0]["line"] == 5
    assert result["summary"]["inheritance_found"] == 1


def test_multiple_class_inheritance_is_extracted(tmp_path):
    source = """
class Account:
    pass

class Auditable:
    pass

class PremiumAccount(Account, Auditable):
    pass
"""

    (tmp_path / "models.py").write_text(
        source,
        encoding="utf-8",
    )

    result = RepositoryIndexer().index(str(tmp_path))

    inheritance = result["inheritance"]

    assert len(inheritance) == 2

    parents = {
        item["parent"]
        for item in inheritance
        if item["child"] == "PremiumAccount"
    }

    assert parents == {"Account", "Auditable"}
    assert result["summary"]["inheritance_found"] == 2


def test_qualified_parent_expression_is_preserved(tmp_path):
    source = """
class SavingsAccount(module.Account):
    pass
"""

    (tmp_path / "models.py").write_text(
        source,
        encoding="utf-8",
    )

    result = RepositoryIndexer().index(str(tmp_path))

    inheritance = result["inheritance"]

    assert len(inheritance) == 1
    assert inheritance[0]["child"] == "SavingsAccount"
    assert inheritance[0]["parent"] == "module.Account"
