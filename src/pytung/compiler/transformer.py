"""Source transformation, diagnostics, and Python syntax validation."""

from __future__ import annotations

import ast
import keyword
from dataclasses import dataclass
from pathlib import Path

from pytung.config.schema import PyTungConfig
from pytung.exceptions import (
    CompilationError,
    Diagnostic,
    ParseError,
    PyTungSyntaxError,
    ResolutionError,
)
from pytung.parser import ImportItem, ImportKind, ImportStatement, parse_imports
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


def _module_name(source: str, resolver: ModuleResolver) -> str:
    """Map path-style sources through aliases; pass importable dotted names through."""
    path_source = (
        source.startswith(("@", "/", "./", "../"))
        or "/" in source
        or "\\" in source
        or source.endswith(".py")
        or Path(source).is_absolute()
    )
    if path_source:
        return resolver.resolve(source)
    if source.startswith("."):
        raise ResolutionError(
            "relative dotted module names are not supported; use a configured path alias"
        )
    if any(not part.isidentifier() or keyword.iskeyword(part) for part in source.split(".")):
        raise ResolutionError(f"{source!r} is not a valid dotted Python module name")
    return source


def _unique_name(source: str, used: set[str], stem: str) -> str:
    candidate = stem
    suffix = 0
    while candidate in used or candidate in source:
        suffix += 1
        candidate = f"{stem}_{suffix}"
    used.add(candidate)
    return candidate


def _generated(
    statement: ImportStatement,
    module: str,
    filename: str,
    source: str,
    used_names: set[str],
) -> str:
    helper = _unique_name(source, used_names, "_pytung_importer")
    prefix = f"from pytung.runtime import importer as {helper}; "
    if statement.kind == ImportKind.MODULE:
        assert statement.module_alias is not None
        operation = (
            f"{statement.module_alias} = {helper}.import_module({module!r}, "
            f"filename={filename!r}, line={statement.start_line}, "
            f"column={statement.column + 1}); del {helper}"
        )
    elif statement.items is not None:
        def encode(items: tuple[ImportItem, ...]) -> tuple[tuple[object, ...], ...]:
            return tuple(
                (
                    item.name,
                    item.alias,
                    encode(item.children) if item.children is not None else None,
                )
                for item in items
            )

        def bindings(items: tuple[ImportItem, ...]) -> tuple[str, ...]:
            result: list[str] = []
            for item in items:
                if item.children is None:
                    result.append(item.local_name)
                else:
                    result.extend(bindings(item.children))
            return tuple(result)

        target_names = bindings(statement.items)
        local_names = ", ".join(target_names)
        if len(target_names) == 1:
            local_names += ","
        operation = (
            f"{local_names} = {helper}.import_hierarchy({module!r}, "
            f"{encode(statement.items)!r}, filename={filename!r}, "
            f"line={statement.start_line}, column={statement.column + 1}); del {helper}"
        )
    else:
        module_temp = _unique_name(source, used_names, "_pytung_module")
        pieces = [
            (
                f"{module_temp} = {helper}.import_module({module!r}, "
                f"filename={filename!r}, line={statement.start_line}, "
                f"column={statement.column + 1})"
            )
        ]
        pieces.extend(
            f"{name.local_name} = {helper}.import_attribute({module_temp}, {module!r}, "
            f"{name.name!r}, filename={filename!r}, line={statement.start_line}, "
            f"column={statement.column + 1}"
            f"{', allow_submodule=True' if name.alias else ''})"
            for name in statement.names
        )
        pieces.extend((f"del {module_temp}", f"del {helper}"))
        operation = "; ".join(pieces)
    comment = f"  {statement.trailing_comment}" if statement.trailing_comment else ""
    return prefix + operation + comment


def _origin_lines(text: str, start_line: int) -> list[int]:
    """Return source line origins for complete line-aligned text segments."""
    lines = text.splitlines(keepends=True)
    return [start_line + index for index in range(len(lines))]


def _resolution_help(message: str) -> tuple[str, str]:
    if "does not exist" in message:
        return (
            "PyTung resolved this as a local path, but no module or package file exists there.",
            "Check the path and the source_root/alias in pytung.toml.",
        )
    if "outside every configured alias root" in message or "escapes its configured root" in message:
        return (
            "Local imports are restricted to configured project roots to prevent path escapes.",
            "Add a valid alias in pytung.toml or move the module inside a configured root.",
        )
    if "relative dotted module names" in message:
        return (
            "PyTung resolves absolute dotted imports and configured path aliases, not relative dots.",
            'Use a configured path such as `@/package/module` or an absolute name such as "pkg.mod".',
        )
    return (
        "PyTung could not convert this source into a valid Python module path.",
        "Check the dotted module spelling or use a configured local path alias.",
    )


def compile_source(
    source: str,
    *,
    filename: str = "<string>",
    config: PyTungConfig | None = None,
    validate_python: bool | None = None,
) -> CompileResult:
    """Transform PyTung imports in ``source`` into executable Python source.

    The resolver uses ``config`` or defaults to the current directory as the
    project root. The input string is never modified.
    """
    effective = config or PyTungConfig()
    try:
        imports = parse_imports(source, filename)
    except ParseError as exc:
        diagnostic = exc.diagnostic or Diagnostic(str(exc), filename, 1, 1, "PARSE")
        raise PyTungSyntaxError([diagnostic]) from exc
    resolver = ModuleResolver(effective)
    replacements: list[tuple[int, int, str]] = []
    diagnostics: list[Diagnostic] = []
    used_names: set[str] = set()
    for statement in imports:
        try:
            module = _module_name(statement.source, resolver)
        except ResolutionError as exc:
            explanation, hint = _resolution_help(str(exc))
            diagnostics.append(
                Diagnostic(
                    str(exc),
                    filename,
                    statement.start_line,
                    statement.column + 1,
                    "RESOLVE",
                    explanation,
                    hint,
                )
            )
            continue
        generated = _generated(statement, module, filename, source, used_names)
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
    source_map = SourceMap(tuple(line_origins))
    should_validate = effective.validate_python if validate_python is None else validate_python
    if should_validate:
        try:
            ast.parse(transformed, filename=filename)
        except SyntaxError as exc:
            generated_line = exc.lineno or 1
            original_line = source_map.original_line(generated_line) or generated_line
            diagnostic = Diagnostic(
                exc.msg,
                filename,
                original_line,
                exc.offset or 1,
                "PYTHON",
                "After PyTung imports are transformed, the remaining source must still be valid Python.",
                "Review the syntax near this line; look for a missing colon, bracket, or indentation.",
            )
            raise PyTungSyntaxError([diagnostic]) from exc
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
