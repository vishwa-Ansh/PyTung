"""Immutable intermediate representation for named imports."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ImportKind(StrEnum):
    """The PyTung import binding form."""

    MODULE = "module"
    NAMED = "named"


@dataclass(frozen=True, slots=True)
class ImportedName:
    name: str
    alias: str | None = None

    @property
    def local_name(self) -> str:
        return self.alias or self.name


@dataclass(frozen=True, slots=True)
class ImportItem:
    """One entry in a hierarchical import tree.

    ``children is None`` identifies a symbol or module-alias leaf. A tuple of
    children identifies a submodule group rooted at ``name``.
    """

    name: str
    alias: str | None = None
    children: tuple[ImportItem, ...] | None = None
    line: int = 1
    column: int = 0

    @property
    def local_name(self) -> str:
        return self.alias or self.name


@dataclass(frozen=True, slots=True)
class ImportStatement:
    names: tuple[ImportedName, ...]
    source: str
    start_offset: int
    end_offset: int
    start_line: int
    end_line: int
    column: int
    trailing_comment: str | None = None
    kind: ImportKind = ImportKind.NAMED
    module_alias: str | None = None
    items: tuple[ImportItem, ...] | None = None
