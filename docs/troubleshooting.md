# Troubleshooting

## `pytung` is not recognized

Install PyTung into the same Python environment you are using, then check
`python -m pytung --version`. If that works but `pytung --version` does not,
add that environment's scripts directory to `PATH` or activate the environment.

## No config file is found

Run `pytung config` from the project directory. `run`, `check`, and `compile`
start discovery at the target file's directory and walk upward. `config` starts
at the current working directory. The filename must be exactly
`pytung.toml`.

## No configured alias matches

Use the default source-root alias, such as `@/training/train`, or add a prefix
to `[aliases]` in `pytung.toml`. A slash-prefixed path requires an explicit
`"/"` entry. Alias prefixes are matched as complete prefixes; the longest
matching one wins.

## Module does not exist or path is outside the root

Check the path relative to the selected alias root and confirm that the file
ends in `.py` or the directory is a package with `__init__.py`. Paths containing
`..` or resolving outside an alias root are rejected. Absolute paths must also
be inside a configured alias root.

## An imported name is missing

`pytung check` resolves the module but does not import it or inspect its names.
Run the program to let Python verify the export. Make sure the requested value
is defined at module scope in the target module or package.

## Python reports a syntax error

Inspect the transformed source with `pytung compile main.py`. PyTung validates
the transformed result by default. Custom imports must start at module scope;
they cannot appear inside a function or class. All other code must be valid
Python after the custom import is transformed.

## Tracebacks point to unexpected lines

`compiler.preserve_lines` defaults to true, which pads replaced multiline
statements to preserve later line numbers. If you disable it, use the result's
source map or keep line preservation enabled while debugging.
