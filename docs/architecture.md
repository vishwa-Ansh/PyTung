# Architecture

PyTung keeps parsing, path resolution, Python import execution, and CLI behavior
in separate layers.

## Source pipeline

1. Python's `tokenize` module scans the file. It distinguishes code from strings,
   comments, and f-strings without regex-only parsing.
2. The parser creates immutable `ImportStatement` records for module imports,
   named imports, and recursively nested PHI import trees. It checks local-name
   collisions before transformation. Ordinary Python imports are not rewritten.
3. Dotted module names are passed to Python's native import machinery at runtime.
   Path-style sources are resolved through `ModuleResolver` and checked against
   configured roots.
4. The transformer emits valid Python that calls a small PyTung runtime adapter.
   The adapter uses `importlib.import_module` for only the requested dotted
   submodules and `getattr` for exported names; it does not scan package trees
   or wrap imported objects.
5. The transformed program is AST-validated, compiled with the original
   filename, then executed as `__main__` by `pytung run`.

## Standard Python imports and application servers

`pytung hook install` opts the current Python environment into a `.pth`
startup bootstrap. At interpreter startup it installs a `MetaPathFinder` just
before Python's `PathFinder`. The finder delegates discovery to `PathFinder`
and wraps only project `.py` files that contain a PyTung import marker. Its
`SourceFileLoader` transforms those modules before compiling them; ordinary
modules retain their native loader. Python still creates the module, spec,
package metadata, and `sys.modules` entry. Existing configured `source_root`
and alias directories are added to `sys.path`, making project modules
importable through Python's regular import machinery.

This allows Uvicorn, Gunicorn, Django, and other servers to import a module
containing PyTung syntax through the normal import API. The hook does not run
the application as `__main__`, start an event loop, process requests, or
implement ASGI/WSGI. The selected server continues to own its normal lifecycle.
`pytung run` continues to execute standalone scripts through its existing
in-memory executor.

## Runtime semantics

The adapter uses normal Python module caching and import hooks. Repeated imports
return the same module object from `sys.modules`, and named bindings refer to
the module's real attributes. PyTung does not import optional or third-party
packages during its own startup; those packages load only when the source
statement executes.

Import failures are wrapped in source-aware `PyTungImportError` or
`PyTungAttributeError` exceptions. The original Python exception is preserved
as the chained cause. Other exceptions raised by user code are not wrapped.

## Design choices

- Tokenization protects Python lexical context. A small grammar does not need a
  second parser dependency.
- Runtime imports are dynamic, so PyTung works with any importable package
  without maintaining a supported-package registry.
- A small helper module centralizes import and attribute errors, while the
  transformer only generates source-level bindings.
- Source line padding and `SourceMap` preserve the connection between generated
  code and the original file.

The optional VS Code extension provides syntax coloring and runtime-based
completion for imports. It does not replace the Python language server's full
type checking or navigation features. See [VS Code](vscode.md).
