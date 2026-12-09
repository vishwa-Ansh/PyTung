import asyncio
import importlib
import importlib.machinery
import sys
import sysconfig
from pathlib import Path

from pytung.runtime.import_hook import (
    install_import_hook,
    install_startup_hook,
    startup_hook_installed,
    startup_hook_path,
    uninstall_import_hook,
    uninstall_startup_hook,
)


def clear_modules(prefix: str) -> None:
    for name in tuple(sys.modules):
        if name == prefix or name.startswith(f"{prefix}."):
            del sys.modules[name]


def test_standard_import_loads_transformed_module_and_preserves_objects(
    tmp_path: Path, monkeypatch
) -> None:
    module_name = "pytung_hook_app"
    module_path = tmp_path / f"{module_name}.py"
    module_path.write_text(
        "import asyncio\n"
        'import { wraps } from "functools"\n'
        "def decorate(function):\n"
        "    @wraps(function)\n"
        "    async def wrapped(*args, **kwargs):\n"
        "        return await function(*args, **kwargs)\n"
        "    return wrapped\n"
        "class Service:\n"
        "    @staticmethod\n"
        "    async def fetch():\n"
        "        return 'ready'\n"
        "@decorate\n"
        "async def endpoint():\n"
        "    return await Service.fetch()\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    clear_modules(module_name)
    install_import_hook(tmp_path)
    try:
        module = importlib.import_module(module_name)
        assert module.__spec__ is not None
        assert module.__spec__.name == module_name
        assert module.__loader__.__class__.__name__ == "PyTungSourceLoader"
        assert asyncio.run(module.endpoint()) == "ready"
        assert module.endpoint.__name__ == "endpoint"
        assert module.Service.__module__ == module_name
    finally:
        uninstall_import_hook()
        clear_modules(module_name)


def test_ordinary_python_module_keeps_native_loader(tmp_path: Path, monkeypatch) -> None:
    module_name = "pytung_hook_plain"
    (tmp_path / f"{module_name}.py").write_text(
        "from pathlib import Path\nvalue = Path('.')\n", encoding="utf-8"
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    clear_modules(module_name)
    install_import_hook(tmp_path)
    try:
        module = importlib.import_module(module_name)
        assert isinstance(module.__loader__, importlib.machinery.SourceFileLoader)
        assert module.value == Path(".")
    finally:
        uninstall_import_hook()
        clear_modules(module_name)


def test_import_hook_preserves_package_metadata_and_relative_imports(
    tmp_path: Path, monkeypatch
) -> None:
    package = tmp_path / "pytung_hook_package"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "models.py").write_text("class Model: pass\n", encoding="utf-8")
    (package / "views.py").write_text(
        'import { Model as ExportedModel } from "pytung_hook_package.models"\n'
        "from .models import Model\n"
        "def view(): return Model is ExportedModel\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    clear_modules(package.name)
    install_import_hook(tmp_path)
    try:
        module = importlib.import_module("pytung_hook_package.views")
        assert module.__package__ == package.name
        assert module.__spec__ is not None
        assert module.view()
    finally:
        uninstall_import_hook()
        clear_modules(package.name)


def test_startup_hook_install_status_and_remove(tmp_path: Path, monkeypatch) -> None:
    site_packages = tmp_path / "site-packages"
    site_packages.mkdir()
    monkeypatch.setattr(sysconfig, "get_paths", lambda: {"purelib": str(site_packages)})
    try:
        installed = install_startup_hook()
        assert installed == startup_hook_path()
        assert startup_hook_installed()
        assert "install_import_hook" in installed.read_text(encoding="utf-8")
        assert uninstall_startup_hook()
        assert not startup_hook_installed()
        assert not uninstall_startup_hook()
    finally:
        uninstall_import_hook()
