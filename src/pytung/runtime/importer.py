"""Thin adapters around Python's native import and attribute lookup machinery."""

from __future__ import annotations

import importlib
from types import ModuleType
from typing import Any

from pytung.exceptions import PyTungAttributeError, PyTungImportError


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
) -> Any:
    """Return the real exported object or raise a source-located error."""
    try:
        return getattr(module, attribute)
    except AttributeError as exc:
        raise PyTungAttributeError(module_name, attribute, filename, line) from exc
