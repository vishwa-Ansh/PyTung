"""In-memory script execution with normal ``__main__`` metadata."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType

from pytung.compiler.transformer import transform_file
from pytung.config.schema import PyTungConfig
from pytung.exceptions import PyTungExecutionError


def run_file(
    path: str | Path, args: Sequence[str] = (), config: PyTungConfig | None = None
) -> None:
    """Execute a transformed script in-process; exits propagate as ``SystemExit``."""
    script = Path(path).expanduser().resolve()
    effective = config or PyTungConfig(project_root=script.parent)
    result = transform_file(script, config=effective)
    old_path = list(sys.path)
    search_paths = [str(script.parent), str(effective.source_path)]
    for target in effective.effective_aliases().values():
        alias_root = (effective.project_root / target).resolve()
        if str(alias_root) not in search_paths:
            search_paths.append(str(alias_root))
        package_directory = alias_root
        while (package_directory / "__init__.py").is_file():
            package_parent = package_directory.parent
            if str(package_parent) not in search_paths:
                search_paths.append(str(package_parent))
            package_directory = package_parent
    sys.path[:0] = [entry for entry in search_paths if entry not in sys.path]
    sys.argv = [str(script), *args]
    module = ModuleType("__main__")
    namespace = module.__dict__
    namespace.update(
        {
            "__name__": "__main__",
            "__file__": str(script),
            "__package__": None,
            "__cached__": None,
            "__spec__": None,
            "__loader__": None,
            "__builtins__": __builtins__,
        }
    )
    previous_main = sys.modules.get("__main__")
    sys.modules["__main__"] = module
    try:
        try:
            code = compile(result.code, str(script), "exec")
        except (SyntaxError, ValueError) as exc:
            generated_line = getattr(exc, "lineno", None)
            original_line = (
                result.source_map.original_line(generated_line) if generated_line else None
            )
            raise PyTungExecutionError(
                str(script),
                str(exc),
                line=original_line or generated_line or 1,
                column=getattr(exc, "offset", None) or 1,
            ) from exc
        exec(code, namespace)  # noqa: S102 - executes the user's local script, not remote code
    finally:
        if previous_main is None:
            del sys.modules["__main__"]
        else:
            sys.modules["__main__"] = previous_main
        sys.path[:] = old_path
