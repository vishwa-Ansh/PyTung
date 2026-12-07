# Contributing

Use Python 3.11 or newer. Install the project and development tools with
`python -m pip install -e . pytest ruff mypy build`. Run `python -m pytest`,
`ruff check src tests`, and `mypy` before opening a pull request.

Parser changes should include valid and malformed examples, source-location
assertions, and compatibility coverage proving ordinary Python remains intact.
Resolver changes must retain traversal and symlink escape protections. Keep
runtime dependencies in the standard library unless a concrete need justifies
otherwise. Do not add an import hook or modify original source files.
