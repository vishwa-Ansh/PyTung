import os
import subprocess
from pathlib import Path

import pytest

from pytung import ConfigError, PyTungConfig, ResolutionError
from pytung.config.loader import discover_config, load_config
from pytung.resolver import ModuleResolver


def test_load_config_and_nested_discovery(tmp_path: Path) -> None:
    (tmp_path / "pytung.toml").write_text(
        '[project]\nsource_root="src"\n[aliases]\n"@models"="src/models"\n'
    )
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    assert discover_config(nested) == tmp_path / "pytung.toml"
    config = load_config(start=nested)
    assert config.source_root == "src"
    assert config.effective_aliases()["@models"] == "src/models"


def test_module_and_package_resolution(tmp_path: Path) -> None:
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    (tmp_path / "src" / "pkg" / "__init__.py").write_text("")
    (tmp_path / "src" / "pkg" / "mod.py").write_text("")
    resolver = ModuleResolver(PyTungConfig(project_root=tmp_path, source_root="src"))
    assert resolver.resolve("@/pkg") == "pkg"
    assert resolver.resolve("@/pkg/mod") == "pkg.mod"


def test_custom_and_root_slash_aliases(tmp_path: Path) -> None:
    (tmp_path / "src" / "models").mkdir(parents=True)
    (tmp_path / "src" / "models" / "cnn.py").write_text("")
    resolver = ModuleResolver(
        PyTungConfig(
            project_root=tmp_path, source_root="src", aliases={"@models": "src/models", "/": "src"}
        )
    )
    assert resolver.resolve("@models/cnn") == "models.cnn"
    assert resolver.resolve("/models/cnn") == "models.cnn"


def test_windows_separators_are_normalized(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "module.py").write_text("")
    assert (
        ModuleResolver(PyTungConfig(project_root=tmp_path)).resolve(r"@\pkg\module") == "pkg.module"
    )


def test_project_relative_and_absolute_paths_are_root_checked(tmp_path: Path) -> None:
    source_root = tmp_path / "src"
    source_root.mkdir()
    module = source_root / "one.py"
    module.write_text("")
    resolver = ModuleResolver(PyTungConfig(project_root=tmp_path, source_root="src"))
    assert resolver.resolve("src/one.py") == "one"
    assert resolver.resolve(str(module)) == "one"
    outside = tmp_path / "outside.py"
    outside.write_text("")
    with pytest.raises(ResolutionError, match="outside every configured alias root"):
        resolver.resolve(str(outside))


def test_absolute_alias_root_keeps_package_qualification(tmp_path: Path) -> None:
    external_package = tmp_path / "external" / "library"
    external_package.mkdir(parents=True)
    (external_package / "__init__.py").write_text("")
    (external_package / "module.py").write_text("")
    config = PyTungConfig(
        project_root=tmp_path,
        source_root="src",
        aliases={"@library": str(external_package)},
    )
    assert ModuleResolver(config).resolve("@library/module") == "library.module"


@pytest.mark.parametrize("path", ["@/../outside", "@/a/../../outside"])
def test_path_traversal_rejected(tmp_path: Path, path: str) -> None:
    with pytest.raises(ResolutionError, match="unsafe"):
        ModuleResolver(PyTungConfig(project_root=tmp_path)).resolve(path)


def test_symlink_escape_rejected(tmp_path: Path) -> None:
    root = tmp_path / "src"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "mod.py").write_text("")
    try:
        (root / "escape").symlink_to(outside, target_is_directory=True)
    except OSError:
        if os.name == "nt":
            link = root / "escape"
            command = f'mklink /J "{link}" "{outside}"'
            result = subprocess.run(
                ["cmd.exe", "/c", command], capture_output=True, text=True, check=False
            )
            if result.returncode != 0:
                pytest.skip("neither symbolic links nor junctions are available")
        else:
            pytest.skip("symlink creation is unavailable")
    with pytest.raises(ResolutionError, match="escapes"):
        ModuleResolver(PyTungConfig(project_root=tmp_path, source_root="src")).resolve(
            "@/escape/mod"
        )


def test_invalid_configuration_rejected(tmp_path: Path) -> None:
    path = tmp_path / "pytung.toml"
    path.write_text("[compiler]\nvalidate_python = 'yes'\n")
    with pytest.raises(ConfigError, match="must be true or false"):
        load_config(path)


def test_malicious_looking_toml_is_data_only(tmp_path: Path) -> None:
    path = tmp_path / "pytung.toml"
    expression = "__import__('pathlib').Path('owned').touch()"
    path.write_text(f'[aliases]\n"@" = "{expression}"\n')
    config = load_config(path)
    assert config.aliases["@"] == expression
    assert not (tmp_path / "owned").exists()
