"""Token based scanner and parser for the named import extension."""

from __future__ import annotations

import io
import keyword
import tokenize

from pytung.exceptions import Diagnostic, ParseError

from .nodes import ImportedName, ImportStatement


def _line_offsets(source: str) -> list[int]:
    offsets = [0]
    offsets.extend(i + 1 for i, char in enumerate(source) if char == "\n")
    return offsets


def _offset(offsets: list[int], pos: tuple[int, int], source_len: int) -> int:
    line, column = pos
    if line - 1 >= len(offsets):
        return source_len
    return min(offsets[line - 1] + column, source_len)


def _significant(tokens: list[tokenize.TokenInfo], start: int = 0) -> list[int]:
    ignored = {
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.COMMENT,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENCODING,
        tokenize.ENDMARKER,
    }
    return [i for i in range(start, len(tokens)) if tokens[i].type not in ignored]


def _fail(message: str, token: tokenize.TokenInfo, filename: str) -> ParseError:
    diagnostic = Diagnostic(message, filename, token.start[0], token.start[1] + 1, "PARSE")
    return ParseError(message, diagnostic)


def _parse_names(inner: list[tokenize.TokenInfo], filename: str) -> tuple[ImportedName, ...]:
    parts: list[list[tokenize.TokenInfo]] = [[]]
    for token in inner:
        if token.type == tokenize.OP and token.string == ",":
            parts.append([])
        elif token.type not in {tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT}:
            parts[-1].append(token)
    if parts and not parts[-1] and len(parts) > 1:
        parts.pop()  # A trailing comma is valid.
    if not parts or not parts[0]:
        raise _fail(
            "named import list cannot be empty",
            inner[0] if inner else tokenize.TokenInfo(tokenize.OP, "{", (1, 0), (1, 1), ""),
            filename,
        )
    result: list[ImportedName] = []
    local_names: set[str] = set()
    for part in parts:
        if len(part) not in {1, 3} or part[0].type != tokenize.NAME:
            token = part[0] if part else inner[-1]
            raise _fail(
                "expected an identifier optionally followed by 'as identifier'", token, filename
            )
        name = part[0].string
        alias: str | None = None
        if keyword.iskeyword(name):
            raise _fail(
                f"{name!r} is a Python keyword, not an importable identifier", part[0], filename
            )
        if len(part) == 3:
            if (
                part[1].type != tokenize.NAME
                or part[1].string != "as"
                or part[2].type != tokenize.NAME
            ):
                raise _fail("expected 'as' followed by an identifier", part[1], filename)
            alias = part[2].string
            if keyword.iskeyword(alias):
                raise _fail(
                    f"{alias!r} is a Python keyword and cannot be an alias", part[2], filename
                )
        imported = ImportedName(name, alias)
        if imported.local_name in local_names:
            raise _fail(f"duplicate imported name {imported.local_name!r}", part[0], filename)
        local_names.add(imported.local_name)
        result.append(imported)
    return tuple(result)


def parse_imports(source: str, filename: str = "<string>") -> tuple[ImportStatement, ...]:
    """Parse custom imports while ignoring comments and every kind of string literal.

    The standard tokenizer provides lexical boundaries, so import-like text inside
    strings, docstrings, and f-strings is never interpreted as syntax.
    """
    offsets = _line_offsets(source)
    tokens: list[tokenize.TokenInfo] = []
    generator = tokenize.generate_tokens(io.StringIO(source).readline)
    try:
        tokens.extend(generator)
    except (tokenize.TokenError, IndentationError):
        # Keep the tokens emitted before the malformed construct; custom brace
        # diagnostics below are more useful than tokenizer's generic EOF error.
        pass
    sig = _significant(tokens)
    statements: list[ImportStatement] = []
    pos = 0
    while pos + 1 < len(sig):
        import_token = tokens[sig[pos]]
        brace = tokens[sig[pos + 1]]
        if (
            import_token.type != tokenize.NAME
            or import_token.string != "import"
            or not (brace.type == tokenize.OP and brace.string == "{")
        ):
            pos += 1
            continue
        if import_token.start[1] != 0:
            raise _fail("custom imports are supported only at module scope", import_token, filename)

        depth = 1
        close_pos = pos + 2
        while close_pos < len(sig) and depth:
            current = tokens[sig[close_pos]]
            if current.type == tokenize.OP and current.string == "{":
                depth += 1
            elif current.type == tokenize.OP and current.string == "}":
                depth -= 1
            close_pos += 1
        if depth:
            raise _fail("missing closing '}' in named import", brace, filename)
        close_index = sig[close_pos - 1]
        close_token = tokens[close_index]
        inner = [tokens[i] for i in range(sig[pos + 2], close_index)]
        names = _parse_names(inner, filename)

        after = close_pos
        if (
            after >= len(sig)
            or tokens[sig[after]].type != tokenize.NAME
            or tokens[sig[after]].string != "from"
        ):
            raise _fail("expected 'from' after the named import list", close_token, filename)
        from_token = tokens[sig[after]]
        # Find the logical newline, allowing an inline comment but not a second
        # statement. Parenthesized custom paths are deliberately unsupported.
        newline_index = None
        for token_index in range(sig[after] + 1, len(tokens)):
            if tokens[token_index].type == tokenize.NEWLINE:
                newline_index = token_index
                break
            if tokens[token_index].type == tokenize.ENDMARKER:
                newline_index = token_index
                break
        if newline_index is None:
            newline_index = len(tokens) - 1
        path_tokens = [
            t
            for t in tokens[sig[after] + 1 : newline_index]
            if t.type not in {tokenize.COMMENT, tokenize.NL}
        ]
        if not path_tokens:
            raise _fail("missing module path after 'from'", from_token, filename)
        path_start = _offset(offsets, path_tokens[0].start, len(source))
        path_end = _offset(offsets, path_tokens[-1].end, len(source))
        module_path = source[path_start:path_end].strip()
        if len(path_tokens) == 1 and path_tokens[0].type == tokenize.STRING:
            import ast

            try:
                module_path = ast.literal_eval(module_path)
            except (ValueError, SyntaxError):
                raise _fail(
                    "module path string must be a plain string literal", path_tokens[0], filename
                )
        if not isinstance(module_path, str) or not module_path.strip():
            raise _fail("missing module path after 'from'", from_token, filename)
        end_pos = tokens[newline_index].end
        trailing = next(
            (
                t.string
                for t in tokens[sig[after] + 1 : newline_index]
                if t.type == tokenize.COMMENT
            ),
            None,
        )
        statements.append(
            ImportStatement(
                names=names,
                source=module_path.strip(),
                start_offset=_offset(offsets, import_token.start, len(source)),
                end_offset=_offset(offsets, end_pos, len(source)),
                start_line=import_token.start[0],
                end_line=tokens[newline_index].start[0],
                column=import_token.start[1],
                trailing_comment=trailing,
            )
        )
        pos = close_pos + 1
    return tuple(statements)
