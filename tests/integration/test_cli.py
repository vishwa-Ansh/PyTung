from pathlib import Path

import pytest

from pytung.cli.commands import main


def make_project(root: Path) -> Path:
    (root / "src" / "training").mkdir(parents=True)
    (root / "src" / "training" / "__init__.py").write_text(
        "class Trainer:\n    def train(self): print('trained')\n"
    )
    (root / "pytung.toml").write_text('[project]\nsource_root="src"\n[aliases]\n"@"="src"\n')
    main_file = root / "main.py"
    main_file.write_text("import { Trainer } from @/training\nTrainer().train()\n")
    return main_file


def test_init_creates_default_config_without_overwriting(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["init"]) == 0
    config = tmp_path / "pytung.toml"
    original = config.read_text()
    assert 'source_root = "src"' in original
    assert main(["init"]) == 2
    assert config.read_text() == original
    capsys.readouterr()


def test_external_server_hook_commands(tmp_path: Path, monkeypatch, capsys) -> None:
    import sysconfig

    from pytung.runtime.import_hook import uninstall_import_hook

    site_packages = tmp_path / "site-packages"
    site_packages.mkdir()
    monkeypatch.setattr(sysconfig, "get_paths", lambda: {"purelib": str(site_packages)})
    monkeypatch.chdir(tmp_path)
    try:
        assert main(["hook", "install"]) == 0
        assert "Installed PyTung startup hook" in capsys.readouterr().out
        assert main(["hook", "status"]) == 0
        assert capsys.readouterr().out.strip() == "Installed"
        assert main(["hook", "uninstall"]) == 0
        assert "Removed" in capsys.readouterr().out
    finally:
        uninstall_import_hook()


def test_cli_compile_check_run_and_source_unchanged(tmp_path: Path, capsys) -> None:
    main_file = make_project(tmp_path)
    original = main_file.read_text()
    assert main(["compile", str(main_file)]) == 0
    compiled = capsys.readouterr().out
    assert "importer as" in compiled
    assert "'training'" in compiled and "'Trainer'" in compiled
    assert main(["check", str(main_file)]) == 0
    assert "OK" in capsys.readouterr().out
    assert main(["run", str(main_file)]) == 0
    assert "trained" in capsys.readouterr().out
    assert main_file.read_text() == original


def test_compile_to_output(tmp_path: Path) -> None:
    main_file = make_project(tmp_path)
    output = tmp_path / "build" / "compiled.py"
    assert main(["compile", str(main_file), "-o", str(output)]) == 0
    assert "import_attribute" in output.read_text()


def test_run_provides_script_main_metadata_and_arguments(tmp_path: Path, capsys) -> None:
    main_file = make_project(tmp_path)
    main_file.write_text(
        "import { Trainer } from @/training\n"
        "import __main__\n"
        "print(__name__, __main__.__file__, __package__, __import__('sys').argv[1])\n"
    )
    assert main(["run", str(main_file), "argument"]) == 0
    captured = capsys.readouterr().out
    assert "__main__" in captured
    assert str(main_file) in captured
    assert "None argument" in captured


def test_multiple_multiline_nested_and_standard_imports(tmp_path: Path, capsys) -> None:
    main_file = make_project(tmp_path)
    nested = tmp_path / "src" / "pkg" / "nested"
    nested.mkdir(parents=True)
    (tmp_path / "src" / "pkg" / "__init__.py").write_text("")
    (nested / "__init__.py").write_text("")
    (nested / "module.py").write_text("class Nested:\n    value = 'nested'\n")
    main_file.write_text(
        "import json\n"
        "import { Trainer } from @/training\n"
        "import {\n    Nested as Thing,\n} from @/pkg/nested/module\n"
        "print(json.dumps([Trainer.__name__, Thing.value]))\n"
    )
    assert main(["run", str(main_file)]) == 0
    assert '["Trainer", "nested"]' in capsys.readouterr().out


def test_universal_modules_named_objects_identity_and_local_packages(
    tmp_path: Path, capsys
) -> None:
    main_file = make_project(tmp_path)
    package = tmp_path / "src" / "fakepkg"
    package.mkdir()
    (package / "__init__.py").write_text("from .module import Exported\n")
    (package / "module.py").write_text("class Exported: pass\n")
    main_file.write_text(
        'import pathlib from "pathlib"\n'
        'import pathlib_again as pa from "pathlib"\n'
        'import { Path, PurePath as PP } from "pathlib"\n'
        'import { Exported } from "fakepkg"\n'
        "import json\n"
        "from pathlib import Path as StandardPath\n"
        "assert pathlib is pa\n"
        "assert pathlib.Path is Path is StandardPath\n"
        "assert PP is pathlib.PurePath\n"
        "assert Exported.__module__ == 'fakepkg.module'\n"
        "print(json.dumps({'module': pathlib.__name__, 'class': Exported.__name__}))\n"
    )
    assert main(["run", str(main_file)]) == 0
    assert capsys.readouterr().out.strip() == '{"module": "pathlib", "class": "Exported"}'


def test_import_errors_name_module_attribute_and_source_line(tmp_path: Path, capsys) -> None:
    main_file = tmp_path / "missing.py"
    main_file.write_text('import absent from "pytung_missing_module_for_test"\n')
    assert main(["run", str(main_file)]) == 1
    output = capsys.readouterr().err
    assert "missing.py:1" in output
    assert "pytung_missing_module_for_test" in output
    assert "ModuleNotFoundError" in output
    assert "Why:" in output and "Hint:" in output
    assert 'import absent from "pytung_missing_module_for_test"' in output
    assert "^" in output

    main_file.write_text('import { definitely_absent } from "pathlib"\n')
    assert main(["run", str(main_file)]) == 1
    output = capsys.readouterr().err
    assert "missing.py:1" in output
    assert "definitely_absent" in output
    assert "AttributeError" in output
    assert "Why:" in output and "Hint:" in output
    assert 'import { definitely_absent } from "pathlib"' in output


def test_syntax_errors_show_source_line_caret_and_explanation(
    tmp_path: Path, capsys
) -> None:
    main_file = tmp_path / "broken.py"
    main_file.write_text('import { Path from "pathlib"\n', encoding="utf-8")

    assert main(["check", str(main_file)]) == 1

    output = capsys.readouterr().err
    assert "broken.py:1:" in output
    assert 'import { Path from "pathlib"' in output
    assert "^" in output
    assert "Why:" in output
    assert "Hint:" in output


def test_check_does_not_import_custom_dependencies(tmp_path: Path, capsys) -> None:
    main_file = tmp_path / "main.py"
    main_file.write_text('import optional_dependency from "pytung_absent_until_runtime"\n')
    assert main(["check", str(main_file)]) == 0
    assert "OK" in capsys.readouterr().out


def test_absolute_configured_alias_supports_package_relative_imports(
    tmp_path: Path, capsys
) -> None:
    external = tmp_path / "external" / "library"
    external.mkdir(parents=True)
    (external / "__init__.py").write_text("")
    (external / "helper.py").write_text("class Exported: value = 'ok'\n")
    (external / "module.py").write_text("from .helper import Exported\n")
    (tmp_path / "pytung.toml").write_text(
        f'[project]\nsource_root="src"\n[aliases]\n"@library"="{external.as_posix()}"\n'
    )
    main_file = tmp_path / "main.py"
    main_file.write_text('import { Exported } from "@library/module"\nprint(Exported.value)\n')
    assert main(["run", str(main_file)]) == 0
    assert capsys.readouterr().out.strip() == "ok"


def test_nested_function_import_is_indented_and_executed(tmp_path: Path, capsys) -> None:
    main_file = tmp_path / "main.py"
    main_file.write_text(
        "def resolve_type():\n"
        '    import { Path } from "pathlib"\n'
        "    return Path.__name__\n"
        "print(resolve_type())\n"
    )
    assert main(["run", str(main_file)]) == 0
    assert capsys.readouterr().out.strip() == "Path"


def test_program_exit_status_propagates(tmp_path: Path) -> None:
    main_file = tmp_path / "exit_program.py"
    main_file.write_text("raise SystemExit(7)\n")
    with pytest.raises(SystemExit) as error:
        main(["run", str(main_file)])
    assert error.value.code == 7


def test_optional_numpy_module_import(tmp_path: Path, capsys) -> None:
    import pytest

    pytest.importorskip("numpy")
    main_file = tmp_path / "numpy_program.py"
    main_file.write_text('import np from "numpy"\nprint(np.__name__)\n')
    assert main(["run", str(main_file)]) == 0
    assert capsys.readouterr().out.strip() == "numpy"


def test_optional_pydantic_named_import(tmp_path: Path, capsys) -> None:
    import pytest

    pytest.importorskip("pydantic")
    main_file = tmp_path / "pydantic_program.py"
    main_file.write_text(
        'import { BaseModel, Field } from "pydantic"\nprint(BaseModel.__name__, Field.__name__)\n'
    )
    assert main(["run", str(main_file)]) == 0
    assert capsys.readouterr().out.strip() == "BaseModel Field"


def test_optional_pytorch_named_import(tmp_path: Path, capsys) -> None:
    import pytest

    pytest.importorskip("torch")
    main_file = tmp_path / "torch_program.py"
    main_file.write_text(
        'import { Tensor, nn } from "torch"\nprint(Tensor.__name__, nn.__name__)\n'
    )
    assert main(["run", str(main_file)]) == 0
    assert capsys.readouterr().out.strip() == "Tensor torch.nn"
