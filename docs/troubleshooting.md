# Troubleshooting

## `pytung` is not recognized

Install PyTung into the Python environment you are using, then try
`python -m pytung --version`. If that works but the `pytung` command does not,
activate the environment or add its scripts directory to `PATH`.

## No config file is found

Run `pytung config` from the project directory. `run`, `check`, and `compile`
start discovery in the target source file's directory and walk upward.
`config` starts from the current working directory. The exact filename is
`pytung.toml`.

## A local alias does not resolve

Use `@/path/to/module` or define an alias in `[aliases]`. Slash-prefixed paths
require an explicit `"/"` alias. Alias prefixes use longest-prefix matching.
Check that the module exists under the alias root and that resolved paths do
not escape it.

## A dotted module cannot be imported

Dotted names such as `torch.nn` are loaded at runtime by the current Python
interpreter. Activate the environment where the package is installed, or add
your local package to the interpreter's import path. `pytung check` deliberately
does not import packages, so an unavailable dotted module is reported when the
program runs instead.

## An imported name is missing

Confirm that the target module exposes that attribute. PyTung raises
`PyTungAttributeError` with the source file, line, module, and missing name. Its
`__cause__` retains the original Python `AttributeError`.

For PHI imports, check the full submodule route. For example,
`preprocessing: { StandardScaler }` from `sklearn` looks for
`sklearn.preprocessing.StandardScaler`. Missing groups raise
`PyTungImportError`; missing names within an imported group raise
`PyTungAttributeError`.

## A module import fails

PyTung raises `PyTungImportError` with the source file, line, and requested
module. The CLI marks the import line and explains whether the requested module
or one of its dependencies is missing. The original `ImportError` or
`ModuleNotFoundError` is available as `__cause__` and is also displayed by the
CLI.

## Python reports a syntax error

Run `pytung compile main.py` to inspect transformed source. PyTung validates the
transformed result by default. Custom statements must follow one of the
documented forms; all surrounding source must still be valid Python.

`pytung check` and `pytung run` show the file, line, column, source line, and a
caret at the error. They also explain why parsing failed and suggest a fix. For
example, a missing closing brace reports the unmatched `{` and recommends
adding `}` before `from`.

```text
main.py:1:8: error[SYNTAX]: missing closing '}' in named import
     1 | import { Path from "pathlib"
       |        ^
  Why: An opening import brace has no matching closing brace.
  Hint: Add `}` before the `from` clause.
```

## VS Code shows a red underline on a PyTung import

Pylance only accepts Python syntax, while PyTung transforms its custom imports
when the program runs. Install the optional [VS Code extension](vscode.md). It
detects custom imports in `.py` tabs and switches those tabs to PyTung language mode. Run them with
`pytung run file.py`. The extension provides import completions; Pylance type
checking is not available in PyTung language mode.

For completions inside a PHI statement, put the cursor inside a group such as
`metrics: { ... }`. The extension uses the selected Python interpreter to
inspect that dotted submodule. If suggestions are empty, confirm the package is
installed in that interpreter and set `pytung.pythonPath` if needed.

## Tracebacks point to unexpected lines

`compiler.preserve_lines` defaults to true and pads replaced multiline
statements. If you disable it, use `CompileResult.source_map` to map generated
line numbers back to the original source.
