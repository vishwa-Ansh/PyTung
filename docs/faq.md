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

### Does Pyright or mypy understand the syntax?

Not directly. Type checker plugins, editor integrations, and language-server
features are not implemented. `pytung compile` emits valid Python for a
separate analysis or build step.
