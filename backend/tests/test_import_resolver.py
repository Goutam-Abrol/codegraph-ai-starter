
from codegraph_ai.services.import_resolver import ImportResolver


def test_normal_import():
    resolver = ImportResolver([
        "main.py",
        "utils.py",
    ])

    result = resolver.resolve("main.py", "import utils")

    assert result == ["utils.py"]


def test_from_import():
    resolver = ImportResolver([
        "main.py",
        "utils.py",
    ])

    result = resolver.resolve(
        "main.py",
        "from utils import helper",
    )

    assert result == ["utils.py"]


def test_multiple_imports():
    resolver = ImportResolver([
        "main.py",
        "utils.py",
        "config.py",
    ])

    result = resolver.resolve(
        "main.py",
        "import utils, config",
    )

    assert result == ["config.py", "utils.py"]


def test_aliased_import():
    resolver = ImportResolver([
        "main.py",
        "utils.py",
    ])

    result = resolver.resolve(
        "main.py",
        "import utils as u",
    )

    assert result == ["utils.py"]


def test_package_import():
    resolver = ImportResolver([
        "src/package/__init__.py",
        "src/package/main.py",
        "src/package/utils.py",
    ])

    result = resolver.resolve(
        "src/package/main.py",
        "from package import utils",
    )

    assert result == ["src/package/utils.py"]


def test_relative_import():
    resolver = ImportResolver([
        "src/package/__init__.py",
        "src/package/main.py",
        "src/package/utils.py",
    ])

    result = resolver.resolve(
        "src/package/main.py",
        "from . import utils",
    )

    assert result == ["src/package/utils.py"]


def test_invalid_import():
    resolver = ImportResolver(["main.py", "utils.py"])

    result = resolver.resolve(
        "main.py",
        "this is not valid python",
    )

    assert result == []
