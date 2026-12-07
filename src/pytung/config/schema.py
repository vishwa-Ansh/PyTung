"""Validated immutable configuration model."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType

from pytung.exceptions import ConfigError


@dataclass(frozen=True, slots=True)
class PyTungConfig:
    """Effective project settings; all configured paths are based at ``project_root``."""

    project_root: Path = field(default_factory=Path.cwd)
    name: str = ""
    source_root: str = "."
    aliases: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    preserve_lines: bool = True
    validate_python: bool = True
    cache: bool = True
    config_file: Path | None = None

    def __post_init__(self) -> None:
        root = self.project_root.expanduser().resolve()
        object.__setattr__(self, "project_root", root)
        if not isinstance(self.source_root, str) or not self.source_root:
            raise ConfigError("project.source_root must be a non-empty string")
        aliases = dict(self.aliases)
        for alias, target in {"@": self.source_root, **aliases}.items():
            if (
                not isinstance(alias, str)
                or not alias
                or (
                    alias not in {"@", "/"}
                    and not (alias.startswith("@") and alias[1:].isidentifier())
                )
            ):
                raise ConfigError(f"invalid alias prefix {alias!r}")
            if not isinstance(target, str) or not target:
                raise ConfigError(f"alias {alias!r} must have a non-empty string target")
            target_path = Path(target).expanduser()
            resolved = (
                target_path.resolve()
                if target_path.is_absolute()
                else (root / target_path).resolve()
            )
            if not target_path.is_absolute():
                try:
                    resolved.relative_to(root)
                except ValueError as exc:
                    raise ConfigError(
                        f"configured root for {alias!r} escapes the project directory"
                    ) from exc
        object.__setattr__(self, "aliases", MappingProxyType(aliases))

    @property
    def source_path(self) -> Path:
        candidate = (self.project_root / self.source_root).resolve()
        return candidate

    def effective_aliases(self) -> Mapping[str, str]:
        aliases = {"@": self.source_root}
        aliases.update(self.aliases)
        return MappingProxyType(aliases)
