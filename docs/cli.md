# Command-line reference

The command is `pytung`. Run `pytung --help` for a short summary or
`pytung <command> --help` for command-specific arguments.

## `pytung init`

Creates `pytung.toml` in the current directory with `source_root = "src"` and
the default `@` alias. It does not overwrite an existing file; that case exits
with status 2.

## `pytung run FILE [ARGS ...]`

Transforms `FILE` in memory and executes it as `__main__` using the file path
and arguments in `__file__` and `sys.argv`. The original file is not modified.

```console
pytung run main.py input.json --verbose
```

The script's exit status is propagated. Ctrl+C returns status 130. Code executed
by the script has normal Python permissions; this command is not a sandbox.

## `pytung compile FILE [-o OUTPUT]`

Transforms imports and validates the resulting Python without executing it.
Without `-o`, the generated source is written to standard output:

```console
pytung compile main.py
```

With `-o`, the output file is created (including missing parent directories):

```console
pytung compile main.py -o build/main.py
```

The input file is never overwritten by `compile`.

## `pytung check FILE`

Checks custom import syntax, module path resolution, and transformed Python
syntax. It prints `FILE: OK` on success. It does not execute the file or inspect
whether the imported module actually defines every requested name.

## `pytung config`

Prints the effective configuration as JSON. Discovery starts from the current
working directory, not from an arbitrary source file.

## General options and exit status

- `pytung --help`: list commands and options.
- `pytung --version`: print the installed version.
- `pytung` returns status 1 for a PyTung parse, resolution, configuration, or
  transformed-syntax error.
- `pytung init` returns status 2 when `pytung.toml` already exists.
- Argument parsing errors use argparse's status 2.
- `run` propagates `SystemExit` from the executed program.

Commands that accept a source file discover `pytung.toml` from that file's
directory upward. See [Configuration](configuration.md) for path rules.
