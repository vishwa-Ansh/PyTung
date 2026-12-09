"""PyTung: universal JavaScript-inspired imports for Python source files."""

from pytung.compiler.transformer import CompileResult, SourceMap, compile_source, transform_file
from pytung.config.schema import PyTungConfig
from pytung.exceptions import (
    CompilationError,
    ConfigError,
    Diagnostic,
    ParseError,
    PyTungAttributeError,
    PyTungError,
    PyTungExecutionError,
    PyTungImportError,
    PyTungSyntaxError,
    ResolutionError,
)
from pytung.runtime.import_hook import install_import_hook, uninstall_import_hook

__version__ = "1.0.0"

__all__ = [
    "CompilationError",
    "CompileResult",
    "ConfigError",
    "Diagnostic",
    "ParseError",
    "PyTungAttributeError",
    "PyTungConfig",
    "PyTungError",
    "PyTungExecutionError",
    "PyTungImportError",
    "PyTungSyntaxError",
    "ResolutionError",
    "SourceMap",
    "__version__",
    "compile_source",
    "install_import_hook",
    "transform_file",
    "uninstall_import_hook",
]
