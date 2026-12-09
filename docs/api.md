# Python API

The supported public API is exported from the `pytung` package:

```python
from pytung import PyTungConfig, compile_source, install_import_hook, transform_file
```

## `compile_source`

```python
compile_source(
    source: str,
    *,
    filename: str = "<string>",
    config: PyTungConfig | None = None,
    validate_python: bool | None = None,
) -> CompileResult
```

Transforms source text without writing files or importing requested modules.
When `config` is omitted, the current working directory is the project root.
The optional `validate_python` argument overrides the corresponding config
setting for this call. Dotted module names are left for Python to resolve when
the transformed program runs; path aliases are validated against the
configured filesystem roots.

```python
from pathlib import Path
from pytung import PyTungConfig, compile_source

config = PyTungConfig(project_root=Path.cwd(), source_root="src")
result = compile_source(
    'import { Trainer } from "@/training/train"\n',
    filename="main.py",
    config=config,
)
print(result.code)
```

## `transform_file`

```python
transform_file(
    path: str | pathlib.Path,
    *,
    config: PyTungConfig | None = None,
    output: str | pathlib.Path | None = None,
) -> CompileResult
```

Reads and transforms a UTF-8 Python source file. With no config, the source
file's parent directory is the project root. If `output` is provided, generated
code is written there; a relative output path is relative to the current
working directory. The input is not changed.

## Configuration object

`PyTungConfig` is an immutable dataclass. Its main fields are:

- `project_root`: base directory for configuration paths.
- `source_root`: default target for the `@` alias.
- `aliases`: additional alias-to-directory mappings.
- `preserve_lines`: retain original line positions in generated code.
- `validate_python`: parse generated code with `ast.parse`.
- `cache`: reserved and currently unused.

Example:

```python
config = PyTungConfig(
    project_root=Path.cwd() / "my-project",
    source_root="src",
    aliases={"@models": "src/models"},
)
```

## Import hook for application servers

Use the explicit hook API when another Python process or library will import
the application modules:

```python
from pathlib import Path
from pytung import install_import_hook

install_import_hook(Path.cwd())
```

This affects the current interpreter only. For a separate Uvicorn, Gunicorn,
or Django server process, run `pytung hook install` once in that environment;
the `.pth` bootstrap installs the same finder at interpreter startup. Call
`uninstall_import_hook()` to remove a programmatically installed finder.
Neither API starts or controls a server or event loop.

## Result and errors

Both functions return an immutable `CompileResult` containing:

- `code`: generated Python source.
- `diagnostics`: an empty tuple on successful compilation.
- `source_map`: `SourceMap`, with `original_line(generated_line)` for mapping
  generated line numbers back to the input.
- `filename`: the source filename used for diagnostics and compilation.
- `imports`: parsed immutable import records.

Malformed imports or invalid transformed Python raise `PyTungSyntaxError`, a
`CompilationError` subclass. Its `diagnostics` property contains source
filename, line, column, code, and message. At runtime, unavailable modules raise
`PyTungImportError`; missing module attributes raise `PyTungAttributeError`.
Both include source context and chain the original Python exception. Config
loading raises `ConfigError` for invalid settings. File operations can raise
`OSError` or `UnicodeDecodeError`.

`pytung run` is a CLI feature; execution is not part of `compile_source` or
`transform_file`. See the [CLI reference](cli.md).
