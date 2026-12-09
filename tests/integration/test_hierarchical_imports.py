import importlib
import sys
from pathlib import Path

import pytest

from pytung.cli.commands import main


def make_package(root: Path) -> None:
    for name in tuple(sys.modules):
        if name == "phi_pkg" or name.startswith("phi_pkg."):
            del sys.modules[name]
    importlib.invalidate_caches()
    package = root / "phi_pkg"
    (package / "linear_model").mkdir(parents=True)
    (package / "nested" / "deep").mkdir(parents=True)
    (package / "__init__.py").write_text(
        "ROOT_VALUE = 'root'\nclass RootThing: pass\n", encoding="utf-8"
    )
    (package / "metrics.py").write_text(
        "def mean_squared_error(actual, predicted):\n"
        "    return sum((a - p) ** 2 for a, p in zip(actual, predicted))\n"
        "def r2_score(actual, predicted):\n"
        "    return 0.75\n",
        encoding="utf-8",
    )
    (package / "linear_model" / "__init__.py").write_text(
        "class LinearRegression: pass\nclass LogisticRegression: pass\n", encoding="utf-8"
    )
    (package / "preprocessing.py").write_text(
        "class StandardScaler: pass\nclass OneHotEncoder: pass\n", encoding="utf-8"
    )
    (package / "model_selection.py").write_text(
        "def train_test_split(values):\n    return values, []\n", encoding="utf-8"
    )
    (package / "nested" / "__init__.py").write_text("", encoding="utf-8")
    (package / "nested" / "deep" / "__init__.py").write_text(
        "NESTED_VALUE = 42\n", encoding="utf-8"
    )
    (package / "unused.py").write_text("SENTINEL = True\n", encoding="utf-8")


def test_hierarchical_mixed_imports_and_module_aliases(tmp_path: Path, capsys) -> None:
    make_package(tmp_path)
    main_file = tmp_path / "main.py"
    main_file.write_text(
        'import {\n'
        '    metrics: { mean_squared_error, r2_score as r2 },\n'
        '    linear_model as LM,\n'
        '    preprocessing: { StandardScaler, OneHotEncoder as Encoder },\n'
        '    model_selection: { train_test_split },\n'
        '    nested: { deep: { NESTED_VALUE } },\n'
        '} from "phi_pkg"\n'
        'assert mean_squared_error([1, 2], [1, 4]) == 4\n'
        'assert r2([1], [1]) == 0.75\n'
        'assert LM.LinearRegression.__name__ == "LinearRegression"\n'
        'assert StandardScaler.__name__ == "StandardScaler"\n'
        'assert Encoder.__name__ == "OneHotEncoder"\n'
        'assert train_test_split([1, 2]) == ([1, 2], [])\n'
        'assert NESTED_VALUE == 42\n'
        'print("PHI_OK")\n',
        encoding="utf-8",
    )
    assert main(["run", str(main_file)]) == 0
    assert capsys.readouterr().out.strip() == "PHI_OK"
    assert "phi_pkg.unused" not in sys.modules


def test_root_named_alias_falls_back_to_existing_attribute(tmp_path: Path, capsys) -> None:
    make_package(tmp_path)
    main_file = tmp_path / "main.py"
    main_file.write_text(
        'import { RootThing as Thing } from "phi_pkg"\n'
        'import { metrics as M } from "phi_pkg"\n'
        'print(Thing.__name__, M.mean_squared_error([2], [1]))\n',
        encoding="utf-8",
    )
    assert main(["run", str(main_file)]) == 0
    assert capsys.readouterr().out.strip() == "RootThing 1"


def test_missing_nested_module_and_symbol_report_source_location(
    tmp_path: Path, capsys
) -> None:
    make_package(tmp_path)
    main_file = tmp_path / "main.py"
    main_file.write_text(
        'import { absent: { Value } } from "phi_pkg"\n', encoding="utf-8"
    )
    assert main(["run", str(main_file)]) == 1
    error = capsys.readouterr().err
    assert "main.py:1" in error
    assert "phi_pkg.absent" in error
    assert "ModuleNotFoundError" in error

    main_file.write_text(
        'import { metrics: { Missing } } from "phi_pkg"\n', encoding="utf-8"
    )
    assert main(["run", str(main_file)]) == 1
    error = capsys.readouterr().err
    assert "phi_pkg.metrics" in error
    assert "Missing" in error
    assert "AttributeError" in error


@pytest.mark.parametrize(
    ("package", "source", "expression"),
    [
        ("numpy", 'import { linalg: { norm } } from "numpy"\n', "norm([3, 4]) == 5"),
        (
            "sklearn",
            'import { metrics: { mean_squared_error } } from "sklearn"\n',
            "mean_squared_error([1, 2], [1, 4]) == 2.5",
        ),
        (
            "torch",
            'import { nn as NN } from "torch"\n',
            "NN.Linear(2, 1).__class__.__name__ == 'Linear'",
        ),
    ],
)
def test_optional_third_party_hierarchical_imports(
    tmp_path: Path, capsys, package: str, source: str, expression: str
) -> None:
    pytest.importorskip(package)
    main_file = tmp_path / "third_party.py"
    main_file.write_text(source + f"assert {expression}\nprint('OK')\n", encoding="utf-8")
    assert main(["run", str(main_file)]) == 0
    assert capsys.readouterr().out.strip() == "OK"
