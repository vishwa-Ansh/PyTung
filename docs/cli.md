# Command-line reference

The command is `pytung`. Use `pytung --help` for a summary or
`pytung <command> --help` for command-specific arguments.

## `pytung init`

Creates `pytung.toml` in the current directory with `source_root = "src"` and
the default `@` alias. It never overwrites an existing file; if one exists, the
command prints an error and exits with status 2.

## `pytung run FILE [ARGS ...]`

Reads `FILE`, transforms PyTung imports in memory, and executes the transformed
program as `__main__`. The source file is not changed. The script path and
arguments are available through `__file__` and `sys.argv`.

```console
pytung run main.py input.json --verbose
```

The program's `SystemExit` status propagates. Ctrl+C returns status 130. Other
exceptions retain their normal Python behavior and traceback. Code runs with
the current user's Python permissions; this command is not a sandbox.

## `pytung compile FILE [-o OUTPUT]`

Transforms imports and validates generated Python without executing the
program. The result contains calls to PyTung's runtime adapter, which uses
Python's `importlib` and `getattr` when the generated code runs.

Without `-o`, the transformed source is printed to standard output:

```console
pytung compile main.py
```

With `-o`, it writes to the requested path and creates missing parent
directories:

```console
pytung compile main.py -o build/main.py
```

The input file is never overwritten.

## `pytung check FILE`

Checks PyTung import syntax, configured local paths, and transformed Python
syntax. It prints `FILE: OK` on success. It does not import modules, execute
code, or confirm that a module exports a requested name. This allows checks to
run without importing third-party packages or triggering their initialization
side effects.

## `pytung config`

Prints effective configuration as JSON. Discovery starts from the current
working directory, not from a source file.

## `pytung hook install|status|uninstall`

External application servers import their app modules through Python's normal
import system. Install PyTung's opt-in startup hook once in the active Python
environment to let that importer transform PyTung syntax in project `.py`
modules:

```console
pytung hook install
uvicorn main:app --reload
```

The install command writes one PyTung-owned `.pth` file to that interpreter's
`site-packages`. On startup, the hook scopes itself to the current project and
its configured source aliases. It also adds existing configured source and
alias directories to `sys.path`, so local modules under `source_root` can be
resolved by Python's normal importer. Python still manages module metadata and
caching. Restart existing server processes after installing the hook. Use
`pytung hook status` to inspect it and `pytung hook uninstall` to remove it
from the environment.

Run the command using the same Python environment that contains Uvicorn and
the application dependencies. The startup hook is opt-in; PyTung does not
install it automatically. `pytung run` remains the standalone script runner.

## General options and exit status

- `pytung --help`: list commands and options.
- `pytung --version`: print the installed version.
- PyTung syntax, configuration, or path errors return status 1.
- `pytung init` returns status 2 if the config already exists.
- Argument parsing errors use argparse's status 2.
- `run` propagates the executed program's `SystemExit`.

Commands that accept a source file discover `pytung.toml` starting at that
file's directory and walking upward. See [Configuration](configuration.md).

Source and runtime import errors include the filename, line and column, the
relevant source line with a caret, a short explanation, and a repair hint when
available. Runtime import errors also print the original Python exception so
you can distinguish a misspelled module from a missing dependency.
