
import ast
from pathlib import PurePosixPath


class ImportResolver:
    """Resolve Python imports to indexed repository files."""

    def __init__(self, file_paths: list[str]):
        self.file_paths = set(file_paths)
        module_paths = {}

        for file_path in self.file_paths:
            module_name = self._path_to_module(file_path)

            if module_name:
                module_paths.setdefault(module_name, set()).add(file_path)

        self.ambiguous_modules = {
            module_name
            for module_name, candidates in module_paths.items()
            if len(candidates) > 1
        }
        self.module_to_file = {}
        for module_name, candidates in module_paths.items():
            if len(candidates) == 1:
                self.module_to_file[module_name] = next(iter(candidates))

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

                submodule_targets = set()
                has_ambiguous_submodule = False

                # First, check whether imported names are submodules.
                for alias in node.names:
                    if alias.name == "*":
                        continue

                    submodule = (
                        f"{module}.{alias.name}"
                        if module
                        else alias.name
                    )

                    if submodule in self.ambiguous_modules:
                        has_ambiguous_submodule = True
                        continue

                    target = self.module_to_file.get(submodule)

                    if target and target != source_file:
                        submodule_targets.add(target)

                # Prefer submodules when they exist.
                if submodule_targets:
                    resolved.update(submodule_targets)

                # Otherwise, resolve the base module.
                elif module and not has_ambiguous_submodule:
                    target = self.module_to_file.get(module)

                    if target and target != source_file:
                        resolved.add(target)

        return sorted(resolved)

    def resolve_import_bindings(
        self,
        source_file: str,
        statement: str,
    ) -> list[dict]:
        """Extract local import names and their target modules/files."""

        try:
            tree = ast.parse(statement)
        except SyntaxError:
            return []

        bindings = []

        for node in ast.walk(tree):

            if isinstance(node, ast.Import):
                for alias_ordinal, alias in enumerate(node.names):
                    target_file = self.module_to_file.get(alias.name)

                    if not target_file or target_file == source_file:
                        continue

                    bindings.append({
                        "alias_ordinal": alias_ordinal,
                        "local_name": alias.asname or alias.name.split(".")[0],
                        "module_name": alias.name,
                        "imported_name": None,
                        "target_file": target_file,
                    })

            elif isinstance(node, ast.ImportFrom):
                module = self._resolve_relative_module(
                    source_file,
                    node.level,
                    node.module or "",
                )

                for alias_ordinal, alias in enumerate(node.names):
                    if alias.name == "*":
                        continue

                    submodule = (
                        f"{module}.{alias.name}"
                        if module
                        else alias.name
                    )

                    if submodule in self.ambiguous_modules:
                        continue

                    # Prefer an imported submodule.
                    target_file = self.module_to_file.get(submodule)
                    imported_name = None

                    # Otherwise, treat it as a symbol imported
                    # from the base module.
                    if not target_file:
                        if module in self.ambiguous_modules:
                            continue
                        target_file = self.module_to_file.get(module)
                        imported_name = alias.name

                    if not target_file or target_file == source_file:
                        continue

                    bindings.append({
                        "alias_ordinal": alias_ordinal,
                        "local_name": alias.asname or alias.name,
                        "module_name": module,
                        "imported_name": imported_name,
                        "target_file": target_file,
                    })

        return bindings

    def _resolve_relative_module(
        self,
        source_file: str,
        level: int,
        module: str,
    ) -> str:
        """Resolve relative imports to absolute module names."""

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
