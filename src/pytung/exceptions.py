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
    explanation: str | None = None
    hint: str | None = None

    def __str__(self) -> str:
        return self.render()

    def render(self, source: str | None = None) -> str:
        """Format an error with its source line, caret, cause, and repair hint."""
        output = [
            f"{self.filename}:{self.line}:{self.column}: error[{self.code}]: {self.message}"
        ]
        source_lines = source.splitlines() if source is not None else []
        if 1 <= self.line <= len(source_lines):
            line_text = source_lines[self.line - 1]
            expanded = line_text.expandtabs(4)
            prefix = line_text[: max(self.column - 1, 0)].expandtabs(4)
            gutter = str(self.line)
            output.extend(
                (
                    f"  {gutter:>4} | {expanded}",
                    f"       | {' ' * len(prefix)}^",
                )
            )
        if self.explanation:
            output.append(f"  Why: {self.explanation}")
        if self.hint:
            output.append(f"  Hint: {self.hint}")
        return "\n".join(output)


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

    def __init__(
        self,
        module: str,
        filename: str,
        line: int,
        detail: str,
        *,
        column: int = 1,
        explanation: str | None = None,
        hint: str | None = None,
    ) -> None:
        self.module = module
        self.filename = filename
        self.line = line
        self.column = column
        self.detail = detail
        self.explanation = explanation or detail
        self.hint = hint
        message = f"cannot import module {module!r}: {detail}. Why: {self.explanation}"
        if hint:
            message += f" Hint: {hint}"
        super().__init__(f"{filename}:{line}:{column}: {message}")


class PyTungAttributeError(PyTungError):
    """A requested module attribute does not exist."""

    def __init__(
        self,
        module: str,
        attribute: str,
        filename: str,
        line: int,
        *,
        column: int = 1,
    ) -> None:
        self.module = module
        self.attribute = attribute
        self.filename = filename
        self.line = line
        self.column = column
        self.explanation = (
            f"PyTung imported {module!r}, but Python could not find the requested "
            f"name {attribute!r} on it."
        )
        self.hint = "Check the spelling and make sure the name belongs to this module or submodule."
        super().__init__(
            f"{filename}:{line}:{column}: module {module!r} has no attribute {attribute!r}. "
            f"Why: {self.explanation} Hint: {self.hint}"
        )


class PyTungExecutionError(PyTungError):
    """PyTung could not prepare transformed source for execution."""

    def __init__(
        self, filename: str, detail: str, *, line: int = 1, column: int = 1
    ) -> None:
        self.filename = filename
        self.line = line
        self.column = column
        self.detail = detail
        self.explanation = "Python could not compile the transformed module."
        self.hint = "Check the syntax around the reported source location."
        super().__init__(
            f"{filename}:{line}:{column}: could not prepare program for execution: {detail} "
            f"Why: {self.explanation} Hint: {self.hint}"
        )
