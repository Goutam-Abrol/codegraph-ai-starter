
from pathlib import Path

from codegraph_ai.services import repository_indexer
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


def test_nested_symbols_have_lexical_qualified_names_and_source_spans(tmp_path):
    source = (
        "def outer():\n"
        "    def inner():\n"
        "        return 1\n"
        "    class InnerClass:\n"
        "        def method(self):\n"
        "            return 2\n"
        "    return inner()\n"
        "class Worker:\n"
        "    def reset(self):\n"
        "        pass\n"
    )
    (tmp_path / "symbols.py").write_text(source, encoding="utf-8")

    result = RepositoryIndexer().index(str(tmp_path))

    symbols = result["symbols"]
    assert [
        {
            "name": symbol["name"],
            "qualified_name": symbol["qualified_name"],
            "type": symbol["type"],
            "start_line": symbol["start_line"],
            "end_line": symbol["end_line"],
        }
        for symbol in symbols
    ] == [
        {
            "name": "outer",
            "qualified_name": "outer",
            "type": "function",
            "start_line": 1,
            "end_line": 7,
        },
        {
            "name": "inner",
            "qualified_name": "outer.inner",
            "type": "function",
            "start_line": 2,
            "end_line": 3,
        },
        {
            "name": "InnerClass",
            "qualified_name": "outer.InnerClass",
            "type": "class",
            "start_line": 4,
            "end_line": 6,
        },
        {
            "name": "method",
            "qualified_name": "outer.InnerClass.method",
            "type": "function",
            "start_line": 5,
            "end_line": 6,
        },
        {
            "name": "Worker",
            "qualified_name": "Worker",
            "type": "class",
            "start_line": 8,
            "end_line": 10,
        },
        {
            "name": "reset",
            "qualified_name": "Worker.reset",
            "type": "function",
            "start_line": 9,
            "end_line": 10,
        },
    ]

    assert symbols[1]["qualified_name"].rsplit(".", 1)[0] == symbols[0][
        "qualified_name"
    ]
    assert symbols[2]["qualified_name"].rsplit(".", 1)[0] == symbols[0][
        "qualified_name"
    ]
    assert symbols[3]["qualified_name"].rsplit(".", 1)[0] == symbols[2][
        "qualified_name"
    ]
    assert symbols[5]["qualified_name"].rsplit(".", 1)[0] == symbols[4][
        "qualified_name"
    ]


def test_async_functions_are_extracted_with_lexical_scopes_and_spans(tmp_path):
    source = (
        "async def top_async():\n"
        "    return 1\n"
        "class Worker:\n"
        "    async def refresh(self):\n"
        "        return 2\n"
        "def outer():\n"
        "    async def inner():\n"
        "        return 3\n"
        "    return inner()\n"
    )
    (tmp_path / "async_symbols.py").write_text(source, encoding="utf-8")

    result = RepositoryIndexer().index(str(tmp_path))

    assert [
        {
            "name": symbol["name"],
            "qualified_name": symbol["qualified_name"],
            "type": symbol["type"],
            "start_line": symbol["start_line"],
            "end_line": symbol["end_line"],
        }
        for symbol in result["symbols"]
    ] == [
        {
            "name": "top_async",
            "qualified_name": "top_async",
            "type": "function",
            "start_line": 1,
            "end_line": 2,
        },
        {
            "name": "Worker",
            "qualified_name": "Worker",
            "type": "class",
            "start_line": 3,
            "end_line": 5,
        },
        {
            "name": "refresh",
            "qualified_name": "Worker.refresh",
            "type": "function",
            "start_line": 4,
            "end_line": 5,
        },
        {
            "name": "outer",
            "qualified_name": "outer",
            "type": "function",
            "start_line": 6,
            "end_line": 9,
        },
        {
            "name": "inner",
            "qualified_name": "outer.inner",
            "type": "function",
            "start_line": 7,
            "end_line": 8,
        },
    ]


def test_decorated_symbol_span_includes_decorator_and_uses_utf8_byte_columns(
    tmp_path,
):
    source = (
        "# λ\n"
        "@mark\n"
        "def greet():\n"
        "    return \"λ\"\n"
    )
    (tmp_path / "decorated.py").write_text(source, encoding="utf-8")

    result = RepositoryIndexer().index(str(tmp_path))

    assert result["symbols"] == [{
        "file": "decorated.py",
        "name": "greet",
        "qualified_name": "greet",
        "type": "function",
        "start_line": 3,
        "end_line": 4,
        "span": {
            "start_byte": 5,
            "end_byte": 39,
            "start_line": 2,
            "start_column": 1,
            "end_line": 4,
            "end_column": 16,
        },
    }]


def test_repeated_same_scope_declarations_are_preserved_with_source_spans(
    tmp_path,
):
    source = (
        "def duplicate():\n"
        "    return 1\n"
        "def duplicate():\n"
        "    return 2\n"
        "class Worker:\n"
        "    def reset(self):\n"
        "        return 1\n"
        "    def reset(self):\n"
        "        return 2\n"
    )
    (tmp_path / "repeated_symbols.py").write_text(source, encoding="utf-8")

    result = RepositoryIndexer().index(str(tmp_path))
    symbols = result["symbols"]

    assert [
        {
            "name": symbol["name"],
            "qualified_name": symbol["qualified_name"],
            "type": symbol["type"],
            "start_line": symbol["start_line"],
            "end_line": symbol["end_line"],
        }
        for symbol in symbols
    ] == [
        {
            "name": "duplicate",
            "qualified_name": "duplicate",
            "type": "function",
            "start_line": 1,
            "end_line": 2,
        },
        {
            "name": "duplicate",
            "qualified_name": "duplicate",
            "type": "function",
            "start_line": 3,
            "end_line": 4,
        },
        {
            "name": "Worker",
            "qualified_name": "Worker",
            "type": "class",
            "start_line": 5,
            "end_line": 9,
        },
        {
            "name": "reset",
            "qualified_name": "Worker.reset",
            "type": "function",
            "start_line": 6,
            "end_line": 7,
        },
        {
            "name": "reset",
            "qualified_name": "Worker.reset",
            "type": "function",
            "start_line": 8,
            "end_line": 9,
        },
    ]

    duplicate_functions = [
        symbol for symbol in symbols if symbol["qualified_name"] == "duplicate"
    ]
    duplicate_methods = [
        symbol for symbol in symbols if symbol["qualified_name"] == "Worker.reset"
    ]

    assert len(duplicate_functions) == 2
    assert len(duplicate_methods) == 2
    assert (
        duplicate_functions[0]["start_line"],
        duplicate_functions[0]["end_line"],
    ) != (
        duplicate_functions[1]["start_line"],
        duplicate_functions[1]["end_line"],
    )
    assert (
        duplicate_methods[0]["start_line"],
        duplicate_methods[0]["end_line"],
    ) != (
        duplicate_methods[1]["start_line"],
        duplicate_methods[1]["end_line"],
    )


def test_multiline_import_statement_has_complete_source_span(tmp_path):
    source = (
        "from package import (\n"
        "    alpha,\n"
        "    beta,\n"
        ")\n"
    )
    (tmp_path / "imports.py").write_text(source, encoding="utf-8")

    result = RepositoryIndexer().index(str(tmp_path))

    assert result["imports"] == [{
        "file": "imports.py",
        "statement": "from package import (\n    alpha,\n    beta,\n)",
        "start_line": 1,
        "scope": None,
        "span": {
            "start_byte": 0,
            "end_byte": 44,
            "start_line": 1,
            "start_column": 1,
            "end_line": 4,
            "end_column": 2,
        },
    }]


def test_syntax_error_file_is_indexed_and_does_not_stop_indexing(tmp_path):
    invalid_source = b"def broken(:\n    pass\n"
    invalid_path = tmp_path / "invalid.py"
    invalid_path.write_bytes(invalid_source)

    indexer = RepositoryIndexer()
    result = indexer.index(str(tmp_path))

    assert [file["path"] for file in result["files"]] == ["invalid.py"]
    assert result["files"][0]["has_syntax_errors"] is True
    assert result["summary"]["files_indexed"] == 1
    assert result["summary"]["skipped_files"] == 0
    assert result["summary"]["total_size_bytes"] == len(invalid_source)

    valid_source = b"value = 1\n"
    (tmp_path / "valid.py").write_bytes(valid_source)

    result = indexer.index(str(tmp_path))

    assert [file["path"] for file in result["files"]] == [
        "invalid.py",
        "valid.py",
    ]
    assert result["files"][0]["has_syntax_errors"] is True
    assert result["files"][1]["has_syntax_errors"] is False
    assert result["summary"]["files_indexed"] == 2
    assert result["summary"]["skipped_files"] == 0
    assert result["summary"]["total_size_bytes"] == len(invalid_source) + len(
        valid_source
    )


def test_read_failure_skips_file_and_continues_indexing(tmp_path, monkeypatch):
    unreadable_path = tmp_path / "a_unreadable.py"
    valid_path = tmp_path / "b_valid.py"
    unreadable_path.write_bytes(b"unreadable = True\n")
    valid_source = b"value = 1\n"
    valid_path.write_bytes(valid_source)

    original_read_bytes = Path.read_bytes

    def fail_read_for_one_file(path):
        if path == unreadable_path:
            raise OSError("simulated file read failure")
        return original_read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", fail_read_for_one_file)

    result = RepositoryIndexer().index(str(tmp_path))

    assert [file["path"] for file in result["files"]] == ["b_valid.py"]
    assert result["summary"]["skipped_files"] == 1
    assert result["summary"]["files_indexed"] == 1
    assert result["summary"]["total_size_bytes"] == len(valid_source)


def test_invalid_utf8_file_is_handled_without_stopping_indexing(tmp_path):
    invalid_source = b"value = \xff\n"
    valid_source = b"value = 1\n"
    (tmp_path / "invalid.py").write_bytes(invalid_source)
    (tmp_path / "valid.py").write_bytes(valid_source)

    result = RepositoryIndexer().index(str(tmp_path))

    assert [file["path"] for file in result["files"]] == [
        "invalid.py",
        "valid.py",
    ]
    assert result["files"][0]["has_syntax_errors"] is True
    assert result["files"][1]["has_syntax_errors"] is False
    assert result["summary"]["files_indexed"] == 2
    assert result["summary"]["skipped_files"] == 0
    assert result["summary"]["total_size_bytes"] == len(invalid_source) + len(
        valid_source
    )


def test_extraction_failure_does_not_leave_partial_records_or_corrupt_summary(
    tmp_path,
    monkeypatch,
):
    failing_path = tmp_path / "a_failing.py"
    valid_path = tmp_path / "b_valid.py"
    failing_path.write_text("value = 1\n", encoding="utf-8")
    valid_source = "def valid_function():\n    return 1\n"
    valid_path.write_text(valid_source, encoding="utf-8")

    indexer = RepositoryIndexer()
    original_extract_nodes = indexer._extract_nodes

    def fail_after_partial_extraction(
        node,
        source,
        file_path,
        symbols,
        imports,
        calls,
        inheritance,
        instantiations,
        scope="",
        function_scope="",
    ):
        if file_path == "a_failing.py":
            marker = {"file": file_path, "marker": True}
            symbols.append(marker.copy())
            imports.append(marker.copy())
            calls.append(marker.copy())
            inheritance.append(marker.copy())
            instantiations.append(marker.copy())
            raise ValueError("simulated extraction failure")

        original_extract_nodes(
            node,
            source,
            file_path,
            symbols,
            imports,
            calls,
            inheritance,
            instantiations,
            scope,
            function_scope,
        )

    monkeypatch.setattr(indexer, "_extract_nodes", fail_after_partial_extraction)

    result = indexer.index(str(tmp_path))

    assert [file["path"] for file in result["files"]] == ["b_valid.py"]
    assert result["summary"]["skipped_files"] == 1
    assert result["summary"]["files_indexed"] == 1
    assert result["summary"]["total_size_bytes"] == len(valid_source.encode("utf-8"))

    for collection_name in (
        "symbols",
        "imports",
        "calls",
        "inheritance",
        "instantiations",
    ):
        assert all(
            record.get("file") != "a_failing.py"
            for record in result[collection_name]
        )

    assert any(
        symbol["file"] == "b_valid.py"
        and symbol["name"] == "valid_function"
        and symbol["type"] == "function"
        for symbol in result["symbols"]
    )
    assert result["summary"]["symbols_found"] == len(result["symbols"])
    assert result["summary"]["imports_found"] == len(result["imports"])
    assert result["summary"]["calls_found"] == len(result["calls"])
    assert result["summary"]["inheritance_found"] == len(result["inheritance"])
    assert result["summary"]["instantiations_found"] == len(
        result["instantiations"]
    )


def test_max_files_limit_selects_files_deterministically_and_reports_truncation(
    tmp_path,
    monkeypatch,
):
    (tmp_path / "a.py").write_text("a = 1\n", encoding="utf-8")
    (tmp_path / "b.py").write_text("b = 1\n", encoding="utf-8")

    indexer = RepositoryIndexer()
    indexer.MAX_FILES = 1
    original_walk = repository_indexer.os.walk

    def reverse_walk(root, topdown=True, followlinks=False):
        for current_root, dirs, filenames in original_walk(
            root,
            topdown=topdown,
            followlinks=followlinks,
        ):
            yield current_root, dirs, sorted(filenames, reverse=True)

    monkeypatch.setattr(repository_indexer.os, "walk", reverse_walk)

    result = indexer.index(str(tmp_path))

    assert [file["path"] for file in result["files"]] == ["a.py"]
    assert result["summary"]["truncated"] is True
    assert result["summary"]["truncation_reason"] == "max_files"
    assert result["summary"]["unvisited_files"] == 1
    assert result["summary"]["skipped_files"] == 0


def test_max_files_limit_at_exact_end_is_not_truncated(tmp_path):
    (tmp_path / "a.py").write_text("a = 1\n", encoding="utf-8")

    indexer = RepositoryIndexer()
    indexer.MAX_FILES = 1

    result = indexer.index(str(tmp_path))

    assert [file["path"] for file in result["files"]] == ["a.py"]
    assert result["summary"]["truncated"] is False
    assert result["summary"]["truncation_reason"] is None
    assert result["summary"]["unvisited_files"] == 0


def test_max_files_limit_sorts_directory_traversal(tmp_path, monkeypatch):
    for directory in ("a_dir", "z_dir"):
        folder = tmp_path / directory
        folder.mkdir()
        (folder / "module.py").write_text("value = 1\n", encoding="utf-8")

    indexer = RepositoryIndexer()
    indexer.MAX_FILES = 1
    original_walk = repository_indexer.os.walk

    def reverse_directory_walk(root, topdown=True, followlinks=False):
        for current_root, dirs, filenames in original_walk(
            root,
            topdown=topdown,
            followlinks=followlinks,
        ):
            dirs.sort(reverse=True)
            yield current_root, dirs, filenames

    monkeypatch.setattr(repository_indexer.os, "walk", reverse_directory_walk)

    result = indexer.index(str(tmp_path))

    assert [file["path"] for file in result["files"]] == ["a_dir/module.py"]
    assert result["summary"]["truncated"] is True
    assert result["summary"]["unvisited_files"] == 1


def test_max_files_limit_does_not_stat_or_read_unvisited_files(
    tmp_path,
    monkeypatch,
):
    (tmp_path / "a.py").write_text("a = 1\n", encoding="utf-8")
    unvisited_path = tmp_path / "b.py"
    unvisited_path.write_text("b = 1\n", encoding="utf-8")

    indexer = RepositoryIndexer()
    indexer.MAX_FILES = 1
    original_walk = repository_indexer.os.walk
    original_stat = Path.stat
    original_read_bytes = Path.read_bytes

    def reverse_walk(root, topdown=True, followlinks=False):
        for current_root, dirs, filenames in original_walk(
            root,
            topdown=topdown,
            followlinks=followlinks,
        ):
            yield current_root, dirs, sorted(filenames, reverse=True)

    def guarded_stat(path, *args, **kwargs):
        if path == unvisited_path and kwargs.get("follow_symlinks", True):
            raise AssertionError("unvisited candidate must not be statted")
        return original_stat(path, *args, **kwargs)

    def guarded_read_bytes(path):
        if path == unvisited_path:
            raise AssertionError("unvisited candidate must not be read")
        return original_read_bytes(path)

    monkeypatch.setattr(repository_indexer.os, "walk", reverse_walk)
    monkeypatch.setattr(Path, "stat", guarded_stat)
    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)

    result = indexer.index(str(tmp_path))

    assert [file["path"] for file in result["files"]] == ["a.py"]
    assert result["summary"]["unvisited_files"] == 1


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


def test_multiline_call_record_has_complete_source_span(tmp_path):
    source = (
        "def caller():\n"
        "    helper(\n"
        "        1,\n"
        "        2,\n"
        "    )\n"
    )
    (tmp_path / "calls.py").write_text(source, encoding="utf-8")

    result = RepositoryIndexer().index(str(tmp_path))

    assert result["calls"] == [{
        "file": "calls.py",
        "caller": "caller",
        "callee": "helper",
        "line": 2,
        "span": {
            "start_byte": 18,
            "end_byte": 53,
            "start_line": 2,
            "start_column": 5,
            "end_line": 5,
            "end_column": 6,
        },
    }]


def test_multiline_instantiation_record_has_complete_source_span(tmp_path):
    source = (
        "class Widget:\n"
        "    pass\n"
        "\n"
        "def build():\n"
        "    return Widget(\n"
        "        1,\n"
        "    )\n"
    )
    (tmp_path / "construction.py").write_text(source, encoding="utf-8")

    result = RepositoryIndexer().index(str(tmp_path))

    assert result["instantiations"] == [{
        "file": "construction.py",
        "caller": "build",
        "class_name": "Widget",
        "line": 5,
        "span": {
            "start_byte": 48,
            "end_byte": 72,
            "start_line": 5,
            "start_column": 12,
            "end_line": 7,
            "end_column": 6,
        },
    }]


def test_multiline_inheritance_records_span_individual_parent_expressions(
    tmp_path,
):
    source = (
        "class Derived(\n"
        "    BaseOne,\n"
        "    package.BaseTwo,\n"
        "):\n"
        "    pass\n"
    )
    (tmp_path / "models.py").write_text(source, encoding="utf-8")

    result = RepositoryIndexer().index(str(tmp_path))

    assert result["inheritance"] == [
        {
            "file": "models.py",
            "child": "Derived",
            "parent": "BaseOne",
            "line": 1,
            "span": {
                "start_byte": 19,
                "end_byte": 26,
                "start_line": 2,
                "start_column": 5,
                "end_line": 2,
                "end_column": 12,
            },
        },
        {
            "file": "models.py",
            "child": "Derived",
            "parent": "package.BaseTwo",
            "line": 1,
            "span": {
                "start_byte": 32,
                "end_byte": 47,
                "start_line": 3,
                "start_column": 5,
                "end_line": 3,
                "end_column": 20,
            },
        },
    ]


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
