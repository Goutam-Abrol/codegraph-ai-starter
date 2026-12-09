
from codegraph_ai.services.repository_indexer import RepositoryIndexer


def test_excluded_directories_are_not_indexed(tmp_path):
    # Create a normal Python file.
    (tmp_path / "main.py").write_text(
        "def main():\n    pass\n",
        encoding="utf-8",
    )

    # Create Python files inside excluded directories.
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

    # Run indexer.
    result = RepositoryIndexer().index(str(tmp_path))

    # Only main.py should be indexed.
    indexed_paths = [file["path"] for file in result["files"]]

    assert indexed_paths == ["main.py"]
    assert result["summary"]["files_indexed"] == 1
    assert result["summary"]["symbols_found"] == 1


def test_symbolic_link_directories_are_not_indexed(tmp_path):
    from pathlib import Path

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
    from codegraph_ai.services.repository_indexer import RepositoryIndexer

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
    from codegraph_ai.services.repository_indexer import RepositoryIndexer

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
