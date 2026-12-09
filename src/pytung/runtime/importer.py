"""Thin adapters around Python's native import and attribute lookup machinery."""

from __future__ import annotations

import importlib
from types import ModuleType
from typing import Any, TypeAlias

from pytung.exceptions import PyTungAttributeError, PyTungImportError

ImportTree: TypeAlias = tuple[tuple[str, str | None, "ImportTree | None"], ...]


def import_module(
    module_name: str, *, filename: str, line: int, column: int = 1
) -> ModuleType:
    """Import and return the real cached Python module object."""
    try:
        return importlib.import_module(module_name)
    except (ImportError, ValueError) as exc:
        if isinstance(exc, ModuleNotFoundError):
            missing = exc.name or module_name
            top_level_name = module_name.split(".", maxsplit=1)[0]
            if missing in {module_name, top_level_name}:
                explanation = (
                    f"Python could not find the top-level module {missing!r} needed to load "
                    f"{module_name!r}."
                )
                hint = (
                    "If this is a project module, check pytung.toml's source_root/aliases "
                    "and ensure that directory is on Python's import path; otherwise install "
                    "the package in the active environment."
                )
            else:
                explanation = (
                    f"Loading {module_name!r} requires dependency {missing!r}, "
                    "but Python could not find that dependency."
                )
                hint = f"Install the missing dependency {missing!r} in the active environment."
        elif isinstance(exc, ImportError):
            explanation = f"Python found {module_name!r}, but an error occurred while loading it: {exc}"
            hint = "Check the package's installation and any dependencies it imports during startup."
        else:
            explanation = f"Python rejected the module name or import request: {exc}"
            hint = "Use an absolute, importable dotted module name."
        raise PyTungImportError(
            module_name,
            filename,
            line,
            str(exc),
            column=column,
            explanation=explanation,
            hint=hint,
        ) from exc


def import_attribute(
    module: ModuleType,
    module_name: str,
    attribute: str,
    *,
    filename: str,
    line: int,
    column: int = 1,
    allow_submodule: bool = False,
) -> Any:
    """Return a real exported object, optionally accepting an aliased submodule."""
    if allow_submodule:
        submodule_name = f"{module_name}.{attribute}"
        try:
            return import_module(
                submodule_name, filename=filename, line=line, column=column
            )
        except PyTungImportError as import_exc:
            cause = import_exc.__cause__
            if not isinstance(cause, ModuleNotFoundError) or cause.name != submodule_name:
                raise
    try:
        return getattr(module, attribute)
    except AttributeError as exc:
        raise PyTungAttributeError(
            module_name, attribute, filename, line, column=column
        ) from exc


def import_hierarchy(
    module_name: str,
    items: ImportTree,
    *,
    filename: str,
    line: int,
    column: int = 1,
) -> tuple[Any, ...]:
    """Resolve the explicitly requested submodules and attributes in an import tree.

    A root-level aliased leaf is interpreted as a module alias when that dotted
    submodule exists. If it does not, lookup falls back to the root module's
    attribute so existing named aliases keep working.
    """
    root = import_module(module_name, filename=filename, line=line, column=column)
    resolved: list[Any] = []

    def visit(
        entries: ImportTree,
        parent: ModuleType,
        parent_name: str,
        *,
        is_root: bool = False,
    ) -> None:
        for name, alias, children in entries:
            if children is not None:
                child_name = f"{parent_name}.{name}"
                child = import_module(
                    child_name, filename=filename, line=line, column=column
                )
                visit(children, child, child_name)
                continue
            if is_root and alias is not None:
                child_name = f"{parent_name}.{name}"
                try:
                    value: Any = import_module(
                        child_name, filename=filename, line=line, column=column
                    )
                except PyTungImportError as exc:
                    cause = exc.__cause__
                    if not isinstance(cause, ModuleNotFoundError) or cause.name != child_name:
                        raise
                    value = import_attribute(
                        parent,
                        parent_name,
                        name,
                        filename=filename,
                        line=line,
                        column=column,
                    )
                resolved.append(value)
            else:
                resolved.append(
                    import_attribute(
                        parent,
                        parent_name,
                        name,
                        filename=filename,
                        line=line,
                        column=column,
                    )
                )

    visit(items, root, module_name, is_root=True)
    return tuple(resolved)
