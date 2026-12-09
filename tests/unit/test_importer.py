import importlib
import sys
from types import ModuleType

import pytest

from pytung import PyTungAttributeError, PyTungImportError
from pytung.runtime.importer import import_attribute, import_module


def test_native_module_and_attribute_identity() -> None:
    pathlib = import_module("pathlib", filename="identity.py", line=3)
    assert pathlib is importlib.import_module("pathlib")
    path_type = import_attribute(pathlib, "pathlib", "Path", filename="identity.py", line=4)
    assert path_type is pathlib.Path
    assert path_type is importlib.import_module("pathlib").Path


def test_native_import_cache_is_respected() -> None:
    module = ModuleType("pytung_fake_cached_module")
    sys.modules[module.__name__] = module
    try:
        first = import_module(module.__name__, filename="cache.py", line=1)
        second = import_module(module.__name__, filename="cache.py", line=2)
        assert first is module
        assert second is module
    finally:
        del sys.modules[module.__name__]


def test_missing_module_has_location_and_original_cause() -> None:
    with pytest.raises(PyTungImportError) as error:
        import_module("pytung_module_that_does_not_exist", filename="main.py", line=7)
    assert error.value.module == "pytung_module_that_does_not_exist"
    assert error.value.filename == "main.py"
    assert error.value.line == 7
    assert isinstance(error.value.__cause__, ModuleNotFoundError)
    assert "main.py:7:1" in str(error.value)
    assert "Why:" in str(error.value) and "Hint:" in str(error.value)


def test_missing_attribute_has_location_and_original_cause() -> None:
    module = ModuleType("pytung_fake_attribute_module")
    with pytest.raises(PyTungAttributeError) as error:
        import_attribute(module, module.__name__, "Absent", filename="main.py", line=9)
    assert error.value.module == module.__name__
    assert error.value.attribute == "Absent"
    assert (error.value.filename, error.value.line) == ("main.py", 9)
    assert isinstance(error.value.__cause__, AttributeError)
    assert "main.py:9:1" in str(error.value)
    assert "Why:" in str(error.value) and "Hint:" in str(error.value)
