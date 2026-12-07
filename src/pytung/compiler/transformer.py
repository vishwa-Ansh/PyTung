"""Source transformation, diagnostics, and Python syntax validation."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

from pytung.config.schema import PyTungConfig
from pytung.exceptions import CompilationError, Diagnostic, ParseError, ResolutionError
from pytung.parser import ImportStatement, parse_imports
from pytung.resolver import ModuleResolver


@dataclass(frozen=True, slots=True)
class SourceMap:
    """Line correspondence for generated source; preserved lines map identically."""

    generated_to_original: tuple[int, ...]

    def original_line(self, generated_line: int) -> int | None:
        if generated_line < 1 or generated_line > len(self.generated_to_original):
            return None
        return self.generated_to_original[generated_line - 1]


@dataclass(frozen=True, slots=True)
class CompileResult:
    """Transformed source plus diagnostics and a generated-to-original line map."""

    code: str
    diagnostics: tuple[Diagnostic, ...]
    source_map: SourceMap
    filename: str
    imports: tuple[ImportStatement, ...]


def _generated(statement: ImportStatement, module: str) -> str:
    names = ", ".join(
        name.name + (f" as {name.alias}" if name.alias else "") for name in statement.names
    )
    comment = f"  {statement.trailing_comment}" if statement.trailing_comment else ""
    return f"from {module} import {names}{comment}"


def _origin_lines(text: str, start_line: int) -> list[int]:
    """Return source line origins for complete line-aligned text segments."""
    lines = text.splitlines(keepends=True)
    return [start_line + index for index in range(len(lines))]


def compile_source(
    source: str,
    *,
    filename: str = "<string>",
    config: PyTungConfig | None = None,
    validate_python: bool | None = None,
) -> CompileResult:
    """Transform custom imports in ``source`` into regular Python import statements.

    The resolver uses ``config`` or defaults to the current directory as the
    project root. The input string is never modified.
    """
    effective = config or PyTungConfig()
    try:
        imports = parse_imports(source, filename)
    except ParseError as exc:
        diagnostic = exc.diagnostic or Diagnostic(str(exc), filename, 1, 1, "PARSE")
        raise CompilationError([diagnostic]) from exc
    resolver = ModuleResolver(effective)
    replacements: list[tuple[int, int, str]] = []
    diagnostics: list[Diagnostic] = []
    for statement in imports:
        try:
            module = resolver.resolve(statement.source)
        except ResolutionError as exc:
            diagnostics.append(
                Diagnostic(
                    str(exc), filename, statement.start_line, statement.column + 1, "RESOLVE"
                )
            )
            continue
        generated = _generated(statement, module)
        if effective.preserve_lines:
            # The replacement consumes the original terminating newline too.
            generated += "\n" * max(1, statement.end_line - statement.start_line + 1)
        else:
            generated += "\n"
        replacements.append((statement.start_offset, statement.end_offset, generated))
    if diagnostics:
        raise CompilationError(diagnostics)
    pieces: list[str] = []
    line_origins: list[int] = []
    cursor = 0
    original_line = 1
    for start, end, replacement in replacements:
        unchanged = source[cursor:start]
        pieces.append(unchanged)
        line_origins.extend(_origin_lines(unchanged, original_line))
        original_line += unchanged.count("\n")
        pieces.append(replacement)
        line_origins.extend(_origin_lines(replacement, original_line))
        original_line += source[start:end].count("\n")
        cursor = end
    unchanged = source[cursor:]
    pieces.append(unchanged)
    line_origins.extend(_origin_lines(unchanged, original_line))
    transformed = "".join(pieces)
    should_validate = effective.validate_python if validate_python is None else validate_python
    if should_validate:
        try:
            ast.parse(transformed, filename=filename)
        except SyntaxError as exc:
            diagnostic = Diagnostic(exc.msg, filename, exc.lineno or 1, exc.offset or 1, "PYTHON")
            raise CompilationError([diagnostic]) from exc
    source_map = SourceMap(tuple(line_origins))
    return CompileResult(transformed, (), source_map, filename, imports)


def transform_file(
    path: str | Path,
    *,
    config: PyTungConfig | None = None,
    output: str | Path | None = None,
) -> CompileResult:
    """Transform a Python file; optionally write generated code to ``output``."""
    source_path = Path(path).expanduser().resolve()
    effective = config or PyTungConfig(project_root=source_path.parent)
    result = compile_source(
        source_path.read_text(encoding="utf-8"), filename=str(source_path), config=effective
    )
    if output is not None:
        output_path = Path(output).expanduser()
        if not output_path.is_absolute():
            output_path = Path.cwd() / output_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(result.code, encoding="utf-8")
    return result
