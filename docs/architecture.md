# Architecture

PyTung processes a file in five stages:

1. Python's `tokenize` module scans source. Strings and comments are therefore
   kept distinct from code.
2. The parser recognizes the named import form and creates immutable
   `ImportStatement` and `ImportedName` records.
3. `ModuleResolver` maps aliases or project paths to Python modules and checks
   resolved paths against configured roots.
4. The generator replaces only custom import spans, preserving surrounding
   source and optionally preserving line numbers.
5. `ast.parse` validates the transformed source. The runtime compiles it with
   the original filename and executes it as `__main__`.

The implementation has no runtime dependencies outside the Python standard
library. Tokenization is used instead of regular-expression replacement because
Python lexical context matters: import-like text inside strings and comments
must be ignored. The initial grammar is intentionally small, so it does not
need a separate parser framework.

The parser, result object, diagnostics, and resolver provide a base for future
editor tooling. Syntax highlighting, autocomplete, go-to-definition, language
server support, and type checker plugins are not included in this release.
