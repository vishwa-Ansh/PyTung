"""Public errors and source diagnostics."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Diagnostic:
    """A source-located compilation or configuration diagnostic."""

    message: str
    filename: str = "<string>"
    line: int = 1
    column: int = 1
    code: str = "PYTUNG"

    def __str__(self) -> str:
        return f"{self.filename}:{self.line}:{self.column}: {self.code}: {self.message}"


class PyTungError(Exception):
    """Base class for expected PyTung errors."""


class ParseError(PyTungError):
    """A malformed custom import statement."""

    def __init__(self, message: str, diagnostic: Diagnostic | None = None) -> None:
        self.diagnostic = diagnostic
        super().__init__(message)


class ResolutionError(PyTungError):
    """An alias or module could not be safely resolved."""


class ConfigError(PyTungError):
    """Invalid project configuration."""


class CompilationError(PyTungError):
    """Compilation failed with one or more diagnostics."""

    def __init__(self, diagnostics: list[Diagnostic]) -> None:
        self.diagnostics = tuple(diagnostics)
        super().__init__("\n".join(map(str, diagnostics)))
