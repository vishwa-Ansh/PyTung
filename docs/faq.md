# Frequently asked questions

### Do I need a new file extension?

No. Keep ordinary `.py` files. Use `pytung run`, `pytung check`, or
`pytung compile` for files containing PyTung syntax. `python main.py` cannot
parse custom statements before PyTung transforms them.

### Can I import any installed package?

Yes. Dotted module names use the active Python interpreter's native import
system. PyTung has no package registry or hardcoded package list. A package
must be installed in the environment running `pytung` or otherwise be
importable from that interpreter.

PHI can select names from exact dotted submodules, for example
`metrics: { mean_squared_error }` from `sklearn`. It imports only the requested
submodules. See [Import syntax](syntax.md#hierarchical-imports-phi).

### Are imported objects copied or wrapped?

No. Module imports return the real module object from Python's import system.
Named imports bind the real module attribute. Python's normal `sys.modules`
cache and import hooks are respected.

### Does PyTung modify my source file?

No. `run`, `check`, and `compile` read the input without changing it.
`pytung compile -o output.py` writes generated code to a separate path.

### Do normal Python imports still work?

Yes. PyTung transforms only its own syntax. Regular imports, strings, comments,
f-strings, and other Python constructs remain Python.

### Does `check` import all requested libraries?

No. It validates custom syntax and local alias paths without importing
dependencies. Imports and attribute checks run only when the statement is
executed by Python.

### Is PyTung a sandbox?

No. `pytung run` executes local code with the current user's normal Python
permissions. Only run code you trust.

### Does Pylance understand the syntax?

Pylance parses `.py` files as Python before PyTung runs, so it reports custom
imports as syntax errors and cannot provide completions from those imports.
Use the optional VS Code extension for PyTung import completions. It detects
custom imports in `.py` tabs and switches those tabs to PyTung language mode.
The extension offers completions inside PHI groups and after imported module
aliases, but does not provide Python type checking; use `pytung compile` to
generate valid Python for a separate analysis step.
