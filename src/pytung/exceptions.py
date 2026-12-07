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


class PyTungSyntaxError(CompilationError):
    """A syntax error in a PyTung import or transformed Python source."""


class PyTungImportError(PyTungError):
    """A native import failed while resolving a PyTung import statement."""

    def __init__(self, module: str, filename: str, line: int, detail: str) -> None:
        self.module = module
        self.filename = filename
        self.line = line
        super().__init__(f"{filename}:{line}: cannot import module {module!r}: {detail}")


class PyTungAttributeError(PyTungError):
    """A requested module attribute does not exist."""

    def __init__(self, module: str, attribute: str, filename: str, line: int) -> None:
        self.module = module
        self.attribute = attribute
        self.filename = filename
        self.line = line
        super().__init__(f"{filename}:{line}: module {module!r} has no attribute {attribute!r}")


class PyTungExecutionError(PyTungError):
    """PyTung could not prepare transformed source for execution."""

    def __init__(self, filename: str, detail: str) -> None:
        self.filename = filename
        super().__init__(f"{filename}: could not prepare program for execution: {detail}")
