"""Opt-in integration with Python's standard source-module import machinery."""

from __future__ import annotations

import importlib.abc
import importlib.machinery
import importlib.util
import os
import re
import sys
import sysconfig
from collections.abc import Sequence
from pathlib import Path
from types import CodeType, ModuleType

from pytung.compiler.transformer import compile_source
from pytung.config.loader import load_config
from pytung.config.schema import PyTungConfig

_PYTUNG_IMPORT = re.compile(
    r"\bimport[ \t]*(?:\{|[A-Za-z_]\w*(?:[ \t]+as[ \t]+\w+)?[ \t]+from\b)"
)
_STARTUP_HOOK_NAME = "pytung_runtime_import_hook.pth"
_STARTUP_HOOK_LINE = (
    "import pytung.runtime.import_hook as _pytung_import_hook; "
    "_pytung_import_hook.install_import_hook()\n"
)


def _source_candidate(path: Path) -> bool:
    """Cheaply identify files that may contain PyTung syntax before wrapping them."""
    try:
        source = importlib.util.decode_source(path.read_bytes())
    except (OSError, SyntaxError, UnicodeError):
        return False
    return _PYTUNG_IMPORT.search(source) is not None


def _within(path: Path, roots: tuple[Path, ...]) -> bool:
    resolved = path.resolve()
    for root in roots:
        try:
            resolved.relative_to(root)
            return True
        except ValueError:
            continue
    return False


class PyTungSourceLoader(importlib.machinery.SourceFileLoader):
    """Source loader that transforms PyTung imports and delegates Python source."""

    def __init__(self, fullname: str, path: str, config: PyTungConfig) -> None:
        super().__init__(fullname, path)
        self._pytung_config = config

    def get_code(self, fullname: str) -> CodeType | None:
        source = importlib.util.decode_source(self.get_data(self.path))
        result = compile_source(source, filename=self.path, config=self._pytung_config)
        if not result.imports:
            return super().get_code(fullname)
        return self.source_to_code(result.code, self.path)


class PyTungFinder(importlib.abc.MetaPathFinder):
    """Meta-path finder that wraps only local Python files containing PyTung syntax."""

    def __init__(self, config: PyTungConfig) -> None:
        self.configs: list[PyTungConfig] = [config]
        self.roots: set[Path] = self._roots_for(config)
        self._added_sys_paths: set[str] = set()
        self._add_import_paths(config)

    def _add_import_paths(self, config: PyTungConfig) -> None:
        """Make configured local import roots visible to Python's normal importer."""
        candidates = {config.source_path}
        for target in config.effective_aliases().values():
            alias_root = Path(target).expanduser()
            if not alias_root.is_absolute():
                alias_root = config.project_root / alias_root
            candidates.add(alias_root)

        additions: list[str] = []
        for candidate in candidates:
            resolved = str(candidate.resolve())
            if Path(resolved).is_dir() and resolved not in sys.path:
                additions.append(resolved)
                self._added_sys_paths.add(resolved)
        if additions:
            sys.path[:0] = additions

    @staticmethod
    def _roots_for(config: PyTungConfig) -> set[Path]:
        roots = {config.project_root.resolve(), config.source_path.resolve()}
        for target in config.effective_aliases().values():
            alias_root = Path(target).expanduser()
            if not alias_root.is_absolute():
                alias_root = config.project_root / alias_root
            roots.add(alias_root.resolve())
        return roots

    def add_config(self, config: PyTungConfig) -> None:
        if all(existing.project_root != config.project_root for existing in self.configs):
            self.configs.append(config)
            self.roots.update(self._roots_for(config))
            self._add_import_paths(config)

    def remove_import_paths(self) -> None:
        """Remove only paths this finder added, preserving pre-existing entries."""
        for added_path in self._added_sys_paths:
            try:
                sys.path.remove(added_path)
            except ValueError:
                pass
        self._added_sys_paths.clear()

    def _config_for(self, path: Path) -> PyTungConfig:
        resolved = path.resolve()
        candidates = [
            config
            for config in self.configs
            if _within(resolved, tuple(self._roots_for(config)))
        ]
        if candidates:
            return max(candidates, key=lambda config: len(str(config.project_root)))
        return self.configs[0]

    def find_spec(
        self,
        fullname: str,
        path: Sequence[str] | None = None,
        target: ModuleType | None = None,
    ) -> importlib.machinery.ModuleSpec | None:
        spec = importlib.machinery.PathFinder.find_spec(fullname, path, target)
        if spec is None:
            return None
        if not isinstance(spec.loader, importlib.machinery.SourceFileLoader) or not spec.origin:
            return spec
        source_path = Path(spec.origin)
        if source_path.suffix != ".py" or not _within(source_path, tuple(self.roots)):
            return spec
        if not _source_candidate(source_path):
            return spec
        spec.loader = PyTungSourceLoader(
            fullname, spec.origin, self._config_for(source_path)
        )
        return spec


_active_finder: PyTungFinder | None = None


def install_import_hook(
    project_root: str | os.PathLike[str] | None = None,
    *,
    config: PyTungConfig | None = None,
) -> PyTungFinder:
    """Install the PyTung loader for project modules in the current interpreter.

    Installation is idempotent. The finder delegates module discovery to
    ``PathFinder`` and scopes transformation to the project and configured
    source-alias roots.
    """
    global _active_finder
    if config is None:
        config = load_config(start=Path(project_root) if project_root is not None else Path.cwd())
    if _active_finder is None:
        _active_finder = PyTungFinder(config)
        try:
            path_finder_index = sys.meta_path.index(importlib.machinery.PathFinder)
        except ValueError:
            sys.meta_path.append(_active_finder)
        else:
            sys.meta_path.insert(path_finder_index, _active_finder)
    else:
        _active_finder.add_config(config)
    return _active_finder


def uninstall_import_hook() -> bool:
    """Remove the active PyTung finder; return whether one was installed."""
    global _active_finder
    finder = _active_finder
    if finder is None:
        return False
    try:
        sys.meta_path.remove(finder)
    except ValueError:
        pass
    finder.remove_import_paths()
    _active_finder = None
    return True


def startup_hook_path() -> Path:
    """Return the startup-hook file path for the active Python environment."""
    return Path(sysconfig.get_paths()["purelib"]) / _STARTUP_HOOK_NAME


def install_startup_hook() -> Path:
    """Opt in the active environment so external servers load the finder at startup."""
    target = startup_hook_path()
    if target.exists():
        if target.read_text(encoding="utf-8") != _STARTUP_HOOK_LINE:
            raise FileExistsError(f"refusing to overwrite existing startup file {target}")
    else:
        target.write_text(_STARTUP_HOOK_LINE, encoding="utf-8", newline="\n")
    install_import_hook()
    return target


def uninstall_startup_hook() -> bool:
    """Remove PyTung's opt-in environment startup file, if it exists."""
    target = startup_hook_path()
    if not target.exists():
        uninstall_import_hook()
        return False
    if target.read_text(encoding="utf-8") != _STARTUP_HOOK_LINE:
        raise FileExistsError(f"refusing to remove an unrecognized startup file {target}")
    target.unlink()
    uninstall_import_hook()
    return True


def startup_hook_installed() -> bool:
    """Check whether PyTung's startup file is installed in this environment."""
    target = startup_hook_path()
    return target.is_file() and target.read_text(encoding="utf-8") == _STARTUP_HOOK_LINE
