from pathlib import Path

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


def test_cli_compile_check_run_and_source_unchanged(tmp_path: Path, capsys) -> None:
    main_file = make_project(tmp_path)
    original = main_file.read_text()
    assert main(["compile", str(main_file)]) == 0
    assert "from training import Trainer" in capsys.readouterr().out
    assert main(["check", str(main_file)]) == 0
    assert "OK" in capsys.readouterr().out
    assert main(["run", str(main_file)]) == 0
    assert "trained" in capsys.readouterr().out
    assert main_file.read_text() == original


def test_compile_to_output(tmp_path: Path) -> None:
    main_file = make_project(tmp_path)
    output = tmp_path / "build" / "compiled.py"
    assert main(["compile", str(main_file), "-o", str(output)]) == 0
    assert "from training import Trainer" in output.read_text()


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
