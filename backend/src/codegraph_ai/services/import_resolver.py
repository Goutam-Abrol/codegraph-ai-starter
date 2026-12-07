
import ast
from pathlib import PurePosixPath


class ImportResolver:
    """Resolve Python import statements to indexed repository files."""

    def __init__(self, file_paths: list[str]):
        self.file_paths = set(file_paths)
        self.module_to_file = {}

        for file_path in file_paths:
            module_name = self._path_to_module(file_path)

            if module_name:
                self.module_to_file[module_name] = file_path

    @staticmethod
    def _path_to_module(file_path: str) -> str | None:
        path = PurePosixPath(file_path)

        if path.suffix != ".py":
            return None

        parts = list(path.with_suffix("").parts)

        # Remove common source roots.
        for root in ("src", "backend"):
            if root in parts:
                parts = parts[parts.index(root) + 1:]
                break

        # Convert package __init__.py to its package name.
        if parts and parts[-1] == "__init__":
            parts.pop()

        if not parts:
            return None

        return ".".join(parts)

    def resolve(self, source_file: str, statement: str) -> list[str]:
        """Return indexed target files referenced by an import statement."""
        try:
            tree = ast.parse(statement)
        except SyntaxError:
            return []

        resolved = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    target = self.module_to_file.get(alias.name)
                    if target and target != source_file:
                        resolved.add(target)

            elif isinstance(node, ast.ImportFrom):
                module = self._resolve_relative_module(
                    source_file,
                    node.level,
                    node.module or "",
                )

                submodule_found = False

                # First, check whether imported names are submodules.
                for alias in node.names:
                    if alias.name == "*":
                        continue

                    submodule = f"{module}.{alias.name}" if module else alias.name
                    target = self.module_to_file.get(submodule)

                    if target and target != source_file:
                        resolved.add(target)
                        submodule_found = True

                # If no submodule exists, resolve the base module itself.
                if not submodule_found and module:
                    target = self.module_to_file.get(module)

                    if target and target != source_file:
                        resolved.add(target)

                # Support: from package import module
                for alias in node.names:
                    if alias.name == "*":
                        continue

                    submodule = f"{module}.{alias.name}" if module else alias.name
                    target = self.module_to_file.get(submodule)

                    if target and target != source_file:
                        resolved.add(target)

                    # Support: from package import module
                    for alias in node.names:
                        if alias.name == "*":
                            continue

                        submodule = f"{module}.{alias.name}" if module else alias.name
                        target = self.module_to_file.get(submodule)

                        if target and target != source_file:
                            resolved.add(target)

        return sorted(resolved)

    def _resolve_relative_module(
        self,
        source_file: str,
        level: int,
        module: str,
    ) -> str:
        if level == 0:
            return module

        source_module = self._path_to_module(source_file)

        if not source_module:
            return module

        parts = source_module.split(".")

        # A module file belongs to its containing package.
        if not source_file.endswith("/__init__.py"):
            parts = parts[:-1]

        # level=1 means current package; level=2 means parent package.
        remove_count = level - 1

        if remove_count:
            parts = parts[:-remove_count]

        if module:
            parts.extend(module.split("."))

        return ".".join(parts)
