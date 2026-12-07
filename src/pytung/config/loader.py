"""Safe TOML configuration loading and project discovery."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from pytung.exceptions import ConfigError

from .schema import PyTungConfig


def discover_config(start: str | Path | None = None) -> Path | None:
    """Find the nearest ``pytung.toml`` walking upward from a path or directory."""
    current = Path(start or Path.cwd()).expanduser().resolve()
    if current.is_file():
        current = current.parent
    for parent in (current, *current.parents):
        candidate = parent / "pytung.toml"
        if candidate.is_file():
            return candidate
    return None


def _table(data: dict[str, Any], key: str) -> dict[str, Any]:
    value = data.get(key, {})
    if not isinstance(value, dict):
        raise ConfigError(f"[{key}] must be a TOML table")
    return value


def load_config(path: str | Path | None = None, *, start: str | Path | None = None) -> PyTungConfig:
    """Load and validate TOML; absent configuration yields documented defaults."""
    config_path = Path(path).expanduser().resolve() if path is not None else discover_config(start)
    if config_path is None:
        root = Path(start or Path.cwd()).expanduser().resolve()
        if root.is_file():
            root = root.parent
        return PyTungConfig(project_root=root)
    try:
        with config_path.open("rb") as stream:
            data = tomllib.load(stream)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"cannot read {config_path}: {exc}") from exc
    project = _table(data, "project")
    aliases = _table(data, "aliases")
    compiler = _table(data, "compiler")
    runtime = _table(data, "runtime")
    if set(project) - {"name", "source_root"}:
        raise ConfigError(
            f"unknown project option(s): {', '.join(sorted(set(project) - {'name', 'source_root'}))}"
        )
    if set(compiler) - {"preserve_lines", "validate_python"}:
        raise ConfigError(
            f"unknown compiler option(s): {', '.join(sorted(set(compiler) - {'preserve_lines', 'validate_python'}))}"
        )
    if set(runtime) - {"cache"}:
        raise ConfigError(
            f"unknown runtime option(s): {', '.join(sorted(set(runtime) - {'cache'}))}"
        )
    name = project.get("name", "")
    source_root = project.get("source_root", ".")
    if not isinstance(name, str) or not isinstance(source_root, str) or not source_root:
        raise ConfigError("project.name and project.source_root must be non-empty strings")
    checked_aliases: dict[str, str] = {}
    for alias, target in aliases.items():
        if not isinstance(alias, str) or not alias or not isinstance(target, str) or not target:
            raise ConfigError("alias names and targets must be non-empty strings")
        if alias not in {"@", "/"} and not (alias.startswith("@") and alias[1:].isidentifier()):
            raise ConfigError(f"invalid alias prefix {alias!r}")
        checked_aliases[alias] = target
    for section, values in (("compiler", compiler), ("runtime", runtime)):
        for key, value in values.items():
            if not isinstance(value, bool):
                raise ConfigError(f"{section}.{key} must be true or false")
    unknown = set(data) - {"project", "aliases", "compiler", "runtime"}
    if unknown:
        raise ConfigError(f"unknown top-level configuration key(s): {', '.join(sorted(unknown))}")
    return PyTungConfig(
        project_root=config_path.parent,
        name=name,
        source_root=source_root,
        aliases=checked_aliases,
        preserve_lines=compiler.get("preserve_lines", True),
        validate_python=compiler.get("validate_python", True),
        cache=runtime.get("cache", True),
        config_file=config_path,
    )
