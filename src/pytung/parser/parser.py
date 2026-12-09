"""Token-based parser for PyTung's module and named import forms."""

from __future__ import annotations

import ast
import bisect
import io
import keyword
import tokenize

from pytung.exceptions import Diagnostic, ParseError

from .nodes import ImportedName, ImportItem, ImportKind, ImportStatement

_IGNORED = {
    tokenize.NL,
    tokenize.NEWLINE,
    tokenize.COMMENT,
    tokenize.INDENT,
    tokenize.DEDENT,
    tokenize.ENCODING,
    tokenize.ENDMARKER,
}


def _line_offsets(source: str) -> list[int]:
    offsets = [0]
    offsets.extend(index + 1 for index, char in enumerate(source) if char == "\n")
    return offsets


def _offset(offsets: list[int], pos: tuple[int, int], source_len: int) -> int:
    line, column = pos
    if line - 1 >= len(offsets):
        return source_len
    return min(offsets[line - 1] + column, source_len)


def _fail(message: str, token: tokenize.TokenInfo, filename: str) -> ParseError:
    return _fail_at(message, filename, token.start[0], token.start[1] + 1)


def _fail_at(message: str, filename: str, line: int, column: int) -> ParseError:
    explanation, hint = _parse_explanation(message)
    diagnostic = Diagnostic(
        message,
        filename,
        line,
        column,
        "SYNTAX",
        explanation,
        hint,
    )
    return ParseError(message, diagnostic)


def _parse_explanation(message: str) -> tuple[str, str | None]:
    if "missing closing '}'" in message:
        return "An opening import brace has no matching closing brace.", "Add `}` before the `from` clause."
    if "expected 'from'" in message:
        return "A named import must specify the module after its closing brace.", (
            'Write `} from "package.module"`.'
        )
    if "cannot be empty" in message:
        return "At least one name must be selected inside the import braces.", None
    if "duplicate imported name" in message or "import name collision" in message:
        return "Each imported value creates a local name; duplicate local names would conflict.", (
            "Use `as` to give each imported name a unique local name."
        )
    if "expected 'as'" in message:
        return "An alias must use the `as` keyword between the imported and local names.", (
            "Use the form `OriginalName as local_name`."
        )
    if "expected a valid" in message:
        return "The text at the caret is not a valid Python identifier for an import name.", (
            "Use a name that starts with a letter or underscore and contains only letters, digits, or underscores."
        )
    if "expected '{' after a submodule" in message:
        return "A submodule group needs braces around the names imported from it.", (
            "Use the form `submodule: { Name }`."
        )
    if "expected an imported name" in message:
        return "There is an empty entry in the comma-separated import list.", (
            "Add an imported name after the comma or remove the extra comma."
        )
    if "expected 'name'" in message or "expected 'valid" in message:
        return "This import entry does not match PyTung's supported name and alias forms.", (
            "Use `Name`, `Name as alias`, or `submodule: { Name }`."
        )
    if "keyword" in message:
        return "Python keywords cannot be used as imported names or local aliases.", None
    if "module path" in message or "after 'from'" in message:
        return "PyTung needs a non-empty module name after `from`.", (
            'Check the spelling and quote the path, for example `from "pathlib"`.'
        )
    return "The import statement does not match the supported PyTung syntax.", (
        "Review the import examples in the PyTung syntax guide."
    )


def _name(token: tokenize.TokenInfo, filename: str, role: str) -> str:
    if token.type != tokenize.NAME:
        raise _fail(f"expected a valid {role} identifier", token, filename)
    if keyword.iskeyword(token.string):
        raise _fail(
            f"{token.string!r} is a Python keyword, not a valid {role} identifier", token, filename
        )
    return token.string


def _significant(tokens: list[tokenize.TokenInfo]) -> list[int]:
    return [index for index, token in enumerate(tokens) if token.type not in _IGNORED]


def _parse_names(inner: list[tokenize.TokenInfo], filename: str) -> tuple[ImportedName, ...]:
    parts: list[list[tokenize.TokenInfo]] = [[]]
    for token in inner:
        if token.type == tokenize.OP and token.string == ",":
            parts.append([])
        elif token.type not in {tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT}:
            parts[-1].append(token)
    if parts and not parts[-1] and len(parts) > 1:
        parts.pop()
    if not parts or not parts[0]:
        fallback = inner[0] if inner else tokenize.TokenInfo(tokenize.OP, "{", (1, 0), (1, 1), "")
        raise _fail("named import list cannot be empty", fallback, filename)

    names: list[ImportedName] = []
    local_names: set[str] = set()
    for part in parts:
        if len(part) not in {1, 3}:
            raise _fail(
                "expected 'name' or 'name as alias'", part[0] if part else inner[-1], filename
            )
        imported_name = _name(part[0], filename, "imported")
        alias: str | None = None
        if len(part) == 3:
            if part[1].type != tokenize.NAME or part[1].string != "as":
                raise _fail("expected 'as' before the alias", part[1], filename)
            alias = _name(part[2], filename, "alias")
        imported = ImportedName(imported_name, alias)
        if imported.local_name in local_names:
            raise _fail(f"duplicate imported name {imported.local_name!r}", part[0], filename)
        local_names.add(imported.local_name)
        names.append(imported)
    return tuple(names)


def _split_items(
    inner: list[tokenize.TokenInfo], filename: str
) -> tuple[tuple[tokenize.TokenInfo, ...], ...]:
    """Split a brace group's entries on commas at the current nesting level."""
    parts: list[tuple[tokenize.TokenInfo, ...]] = []
    current: list[tokenize.TokenInfo] = []
    depth = 0
    for token in inner:
        if token.type == tokenize.OP and token.string == "{":
            depth += 1
        elif token.type == tokenize.OP and token.string == "}":
            depth -= 1
            if depth < 0:
                raise _fail("unexpected closing '}' in import list", token, filename)
        if token.type == tokenize.OP and token.string == "," and depth == 0:
            if not current:
                raise _fail("expected an imported name before ','", token, filename)
            parts.append(tuple(current))
            current = []
        else:
            current.append(token)
    if depth:
        token = inner[-1] if inner else tokenize.TokenInfo(tokenize.OP, "{", (1, 0), (1, 1), "")
        raise _fail("missing closing '}' in nested import", token, filename)
    if current:
        parts.append(tuple(current))
    elif not parts:
        token = inner[0] if inner else tokenize.TokenInfo(tokenize.OP, "{", (1, 0), (1, 1), "")
        raise _fail("named import list cannot be empty", token, filename)
    return tuple(parts)


def _parse_items(
    inner: list[tokenize.TokenInfo], filename: str
) -> tuple[ImportItem, ...]:
    """Parse simple entries and recursively nested submodule groups."""
    items: list[ImportItem] = []
    for part in _split_items(inner, filename):
        name = _name(part[0], filename, "imported")
        if len(part) >= 2 and part[1].type == tokenize.OP and part[1].string == ":":
            if (
                len(part) < 4
                or part[2].type != tokenize.OP
                or part[2].string != "{"
                or part[-1].type != tokenize.OP
                or part[-1].string != "}"
            ):
                token = part[1]
                raise _fail("expected '{' after a submodule name", token, filename)
            children = _parse_items(list(part[3:-1]), filename)
            items.append(
                ImportItem(
                    name,
                    children=children,
                    line=part[0].start[0],
                    column=part[0].start[1],
                )
            )
            continue
        if len(part) not in {1, 3}:
            raise _fail("expected 'name', 'name as alias', or 'module: { names }'", part[0], filename)
        alias: str | None = None
        if len(part) == 3:
            if part[1].type != tokenize.NAME or part[1].string != "as":
                raise _fail("expected 'as' before the alias", part[1], filename)
            alias = _name(part[2], filename, "alias")
        items.append(
            ImportItem(name, alias, line=part[0].start[0], column=part[0].start[1])
        )
    return tuple(items)


def _validate_item_bindings(
    items: tuple[ImportItem, ...], source: str, filename: str
) -> None:
    """Reject duplicate local bindings and explain cross-submodule collisions."""
    bindings: dict[str, str] = {}

    def visit(group: tuple[ImportItem, ...], module: str, *, root: bool = False) -> None:
        for item in group:
            if item.children is not None:
                visit(item.children, f"{module}.{item.name}")
                continue
            target = f"{module}.{item.name}" if root and item.alias else module
            previous_target = bindings.get(item.local_name)
            if previous_target is not None:
                if previous_target != target:
                    message = (
                        f"import name collision for {item.local_name!r}: requested from "
                        f"{previous_target!r} and {target!r}; use aliases to give each "
                        "import a distinct local name"
                    )
                else:
                    message = f"duplicate imported name {item.local_name!r}"
                raise _fail_at(message, filename, item.line, item.column + 1)
            bindings[item.local_name] = target

    visit(items, source, root=True)


def _statement_end(tokens: list[tokenize.TokenInfo], after: int) -> int:
    for index in range(after, len(tokens)):
        if tokens[index].type in {tokenize.NEWLINE, tokenize.ENDMARKER}:
            return index
    return len(tokens) - 1


def _read_source(
    tokens: list[tokenize.TokenInfo],
    from_index: int,
    filename: str,
    source: str,
    offsets: list[int],
) -> tuple[str, int, int, str | None]:
    from_token = tokens[from_index]
    end_index = _statement_end(tokens, from_index + 1)
    path_tokens = [
        token
        for token in tokens[from_index + 1 : end_index]
        if token.type not in {tokenize.COMMENT, tokenize.NL}
    ]
    if not path_tokens:
        raise _fail("missing module path after 'from'", from_token, filename)
    start = _offset(offsets, path_tokens[0].start, len(source))
    end = _offset(offsets, path_tokens[-1].end, len(source))
    path = source[start:end].strip()
    if len(path_tokens) == 1 and path_tokens[0].type == tokenize.STRING:
        try:
            path = ast.literal_eval(path)
        except (SyntaxError, ValueError) as exc:
            raise _fail(
                "module path must be a plain string literal", path_tokens[0], filename
            ) from exc
    if not isinstance(path, str) or not path.strip():
        raise _fail("module path must be a non-empty string", from_token, filename)
    trailing_comment = next(
        (
            token.string
            for token in tokens[from_index + 1 : end_index]
            if token.type == tokenize.COMMENT
        ),
        None,
    )
    return path.strip(), end_index, tokens[end_index].start[0], trailing_comment


def parse_imports(source: str, filename: str = "<string>") -> tuple[ImportStatement, ...]:
    """Parse PyTung module and named imports from otherwise ordinary Python source.

    Comments, strings, docstrings, and f-strings are handled by Python's tokenizer
    and are not searched as raw text. Standard Python imports are left untouched.
    """
    offsets = _line_offsets(source)
    tokens: list[tokenize.TokenInfo] = []
    try:
        tokens.extend(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError):
        # Preserve prior tokens so malformed custom braces can get a focused error.
        pass
    significant = _significant(tokens)
    statements: list[ImportStatement] = []
    pos = 0

    while pos + 1 < len(significant):
        import_token = tokens[significant[pos]]
        if import_token.type != tokenize.NAME or import_token.string != "import":
            pos += 1
            continue

        next_token = tokens[significant[pos + 1]]
        if next_token.type == tokenize.OP and next_token.string == "{":
            depth = 1
            close_pos = pos + 2
            while close_pos < len(significant) and depth:
                current = tokens[significant[close_pos]]
                if current.type == tokenize.OP and current.string == "{":
                    depth += 1
                elif current.type == tokenize.OP and current.string == "}":
                    depth -= 1
                close_pos += 1
            if depth:
                raise _fail("missing closing '}' in named import", next_token, filename)
            close_token_index = significant[close_pos - 1]
            close_token = tokens[close_token_index]
            inner = tokens[significant[pos + 2] : close_token_index]
            parse_tokens = [token for token in inner if token.type not in _IGNORED]
            items = _parse_items(parse_tokens, filename)
            from_pos = close_pos
            if (
                from_pos >= len(significant)
                or tokens[significant[from_pos]].type != tokenize.NAME
                or tokens[significant[from_pos]].string != "from"
            ):
                raise _fail("expected 'from' after the named import list", close_token, filename)
            from_index = significant[from_pos]
            path, end_index, end_line, trailing = _read_source(
                tokens, from_index, filename, source, offsets
            )
            has_nested_items = any(item.children is not None for item in items)
            if not has_nested_items:
                names = _parse_names(inner, filename)
                parsed_items = None
            else:
                _validate_item_bindings(items, path, filename)
                names = tuple(
                    ImportedName(item.name, item.alias)
                    for item in items
                    if item.children is None
                )
                parsed_items = items
            statements.append(
                ImportStatement(
                    names=names,
                    source=path,
                    start_offset=_offset(offsets, import_token.start, len(source)),
                    end_offset=_offset(offsets, tokens[end_index].end, len(source)),
                    start_line=import_token.start[0],
                    end_line=end_line,
                    column=import_token.start[1],
                    trailing_comment=trailing,
                    kind=ImportKind.NAMED,
                    items=parsed_items,
                )
            )
            pos = bisect.bisect_right(significant, end_index)
            continue

        # A plain Python `import name` or `import name as alias` has no `from`
        # clause and remains untouched. Only consume a PyTung form when the
        # clause follows the binding on the same physical line.
        binding_pos = pos + 1
        if next_token.type != tokenize.NAME:
            pos += 1
            continue
        module_alias = _name(next_token, filename, "module binding")
        binding_pos += 1
        if binding_pos < len(significant):
            maybe_as = tokens[significant[binding_pos]]
            if maybe_as.type == tokenize.NAME and maybe_as.string == "as":
                if binding_pos + 1 >= len(significant):
                    pos += 1
                    continue
                module_alias = _name(tokens[significant[binding_pos + 1]], filename, "module alias")
                binding_pos += 2
        if binding_pos >= len(significant):
            pos += 1
            continue
        from_token = tokens[significant[binding_pos]]
        if from_token.type != tokenize.NAME or from_token.string != "from":
            pos += 1
            continue
        if from_token.start[0] != import_token.start[0]:
            # A following regular `from ... import ...` belongs to another line.
            pos += 1
            continue
        from_index = significant[binding_pos]
        path, end_index, end_line, trailing = _read_source(
            tokens, from_index, filename, source, offsets
        )
        statements.append(
            ImportStatement(
                names=(),
                source=path,
                start_offset=_offset(offsets, import_token.start, len(source)),
                end_offset=_offset(offsets, tokens[end_index].end, len(source)),
                start_line=import_token.start[0],
                end_line=end_line,
                column=import_token.start[1],
                trailing_comment=trailing,
                kind=ImportKind.MODULE,
                module_alias=module_alias,
            )
        )
        pos = bisect.bisect_right(significant, end_index)
    return tuple(statements)
