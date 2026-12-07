"""Immutable intermediate representation for named imports."""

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
