"""Safe project alias and Python module resolution."""

from __future__ import annotations

import os
import re
from pathlib import Path

from pytung.config.schema import PyTungConfig
from pytung.exceptions import ResolutionError

_SEGMENT = re.compile(r"^[A-Za-z_]\w*$", re.ASCII)


class ModuleResolver:
    """Resolve aliases, project-relative paths, and in-root absolute paths."""

    def __init__(self, config: PyTungConfig) -> None:
        self.config = config

    def resolve(self, source: str) -> str:
        if not isinstance(source, str) or not source.strip():
            raise ResolutionError("module path is empty")
        normalized = source.replace("\\", "/")
        roots = [
            (alias, (self.config.project_root / target).resolve())
            for alias, target in self.config.effective_aliases().items()
        ]
        roots.sort(key=lambda item: len(item[0]), reverse=True)

        chosen_root: Path | None = None
        candidate: Path | None = None
        matched_alias = False
        for alias, target in roots:
            if normalized == alias:
                remainder = ""
                matched_alias = True
            else:
                prefix = alias.rstrip("/") + "/"
                if not normalized.startswith(prefix):
                    continue
                remainder = normalized[len(prefix) :]
                matched_alias = True
            segments = remainder.split("/") if remainder else []
            if any(part in {"..", ""} for part in segments):
                raise ResolutionError(f"module path {source!r} contains an unsafe path segment")
            chosen_root = target
            candidate = (target / Path(remainder.replace("/", os.sep))).resolve()
            break

        if not matched_alias:
            supplied = Path(normalized)
            candidate = (
                supplied.resolve()
                if supplied.is_absolute()
                else (self.config.project_root / supplied).resolve()
            )
            for _, root in roots:
                try:
                    candidate.relative_to(root)
                except ValueError:
                    continue
                chosen_root = root
                break
            if chosen_root is None:
                raise ResolutionError(
                    f"module path {source!r} is outside every configured alias root"
                )

        assert chosen_root is not None and candidate is not None
        try:
            candidate.relative_to(chosen_root)
        except ValueError as exc:
            raise ResolutionError(f"module path {source!r} escapes its configured root") from exc

        if candidate.suffix == ".py":
            file_candidate = candidate
        else:
            file_candidate = candidate.with_suffix(".py")
            init_candidate = candidate / "__init__.py"
            if file_candidate.is_file():
                pass
            elif init_candidate.is_file():
                candidate = init_candidate.parent
            else:
                raise ResolutionError(f"module {source!r} does not exist under {chosen_root}")
        if not file_candidate.is_file() and not (candidate / "__init__.py").is_file():
            raise ResolutionError(f"module {source!r} does not exist under {chosen_root}")
        module_root = self.config.source_path.resolve()
        module_path = candidate if candidate.is_dir() else file_candidate
        try:
            relative_module = module_path.relative_to(module_root)
        except ValueError:
            package_directory = module_path if module_path.is_dir() else module_path.parent
            while (package_directory / "__init__.py").is_file():
                module_root = package_directory.parent
                package_directory = package_directory.parent
            if module_root == self.config.source_path.resolve():
                module_root = chosen_root
            relative_module = module_path.relative_to(module_root)
        module_parts = list(
            relative_module.with_suffix("").parts
            if relative_module.suffix == ".py"
            else relative_module.parts
        )
        if not module_parts or any(not _SEGMENT.fullmatch(part) for part in module_parts):
            raise ResolutionError(f"module path {source!r} is not a valid Python module name")
        return ".".join(module_parts)
