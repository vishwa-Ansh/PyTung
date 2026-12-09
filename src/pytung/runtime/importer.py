"""Thin adapters around Python's native import and attribute lookup machinery."""

from __future__ import annotations

import importlib
from types import ModuleType
from typing import Any, TypeAlias

from pytung.exceptions import PyTungAttributeError, PyTungImportError

ImportTree: TypeAlias = tuple[tuple[str, str | None, "ImportTree | None"], ...]


def import_module(module_name: str, *, filename: str, line: int) -> ModuleType:
    """Import and return the real cached Python module object."""
    try:
        return importlib.import_module(module_name)
    except (ImportError, ValueError) as exc:
        raise PyTungImportError(module_name, filename, line, str(exc)) from exc


def import_attribute(
    module: ModuleType,
    module_name: str,
    attribute: str,
    *,
    filename: str,
    line: int,
    allow_submodule: bool = False,
) -> Any:
    """Return a real exported object, optionally accepting an aliased submodule."""
    if allow_submodule:
        submodule_name = f"{module_name}.{attribute}"
        try:
            return import_module(submodule_name, filename=filename, line=line)
        except PyTungImportError as import_exc:
            cause = import_exc.__cause__
            if not isinstance(cause, ModuleNotFoundError) or cause.name != submodule_name:
                raise
    try:
        return getattr(module, attribute)
    except AttributeError as exc:
        raise PyTungAttributeError(module_name, attribute, filename, line) from exc


def import_hierarchy(
    module_name: str,
    items: ImportTree,
    *,
    filename: str,
    line: int,
) -> tuple[Any, ...]:
    """Resolve the explicitly requested submodules and attributes in an import tree.

    A root-level aliased leaf is interpreted as a module alias when that dotted
    submodule exists. If it does not, lookup falls back to the root module's
    attribute so existing named aliases keep working.
    """
    root = import_module(module_name, filename=filename, line=line)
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
                child = import_module(child_name, filename=filename, line=line)
                visit(children, child, child_name)
                continue
            if is_root and alias is not None:
                child_name = f"{parent_name}.{name}"
                try:
                    value: Any = import_module(child_name, filename=filename, line=line)
                except PyTungImportError as exc:
                    cause = exc.__cause__
                    if not isinstance(cause, ModuleNotFoundError) or cause.name != child_name:
                        raise
                    value = import_attribute(
                        parent, parent_name, name, filename=filename, line=line
                    )
                resolved.append(value)
            else:
                resolved.append(
                    import_attribute(parent, parent_name, name, filename=filename, line=line)
                )

    visit(items, root, module_name, is_root=True)
    return tuple(resolved)
