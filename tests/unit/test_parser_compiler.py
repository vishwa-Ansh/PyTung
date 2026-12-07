from dataclasses import replace
from pathlib import Path

import pytest

from pytung import CompilationError, PyTungConfig, compile_source
from pytung.parser import parse_imports


def project(tmp_path: Path) -> PyTungConfig:
    (tmp_path / "training").mkdir()
    (tmp_path / "training" / "__init__.py").write_text("class Trainer: pass\nclass CNN: pass\n")
    return PyTungConfig(project_root=tmp_path)


def test_named_alias_and_multiline(tmp_path: Path) -> None:
    source = "import {\n Trainer as T,\n CNN\n} from @/training\nvalue = 4\n"
    result = compile_source(source, config=project(tmp_path))
    assert result.code == "from training import Trainer as T, CNN\n\n\n\nvalue = 4\n"
    assert result.source_map.original_line(5) == 5


def test_string_comments_fstrings_and_normal_import_untouched(tmp_path: Path) -> None:
    source = '''"""import { Fake } from @/nope"""
# import { Fake } from @/nope
text = "import { Fake } from @/nope"
formatted = f"import {{ Fake }} from @/nope"
import os
'''
    assert compile_source(source, config=project(tmp_path)).code == source


def test_trailing_comment_is_preserved(tmp_path: Path) -> None:
    code = compile_source(
        "import {Trainer} from @/training # keep\n", config=project(tmp_path)
    ).code
    assert code == "from training import Trainer  # keep\n"


def test_disabled_line_preservation_keeps_valid_code_and_source_map(tmp_path: Path) -> None:
    config = replace(project(tmp_path), preserve_lines=False)
    source = "before = 1\nimport {\n Trainer\n} from @/training\nafter = 2\n"
    result = compile_source(source, config=config)
    assert result.code == "before = 1\nfrom training import Trainer\nafter = 2\n"
    assert result.source_map.generated_to_original == (1, 2, 5)


@pytest.mark.parametrize(
    "source, message",
    [
        ("import { A } @/training\n", "expected 'from'"),
        ("import { A } from\n", "missing module path"),
        ("import { A, A } from @/training\n", "duplicate imported name"),
        ("import { class } from @/training\n", "keyword"),
        ("import { A from @/training\n", "missing closing"),
    ],
)
def test_malformed_syntax_has_diagnostic(tmp_path: Path, source: str, message: str) -> None:
    with pytest.raises(CompilationError, match=message):
        compile_source(source, config=project(tmp_path))


def test_parser_exposes_immutable_import_ir() -> None:
    imports = parse_imports("import {Thing as T} from @/thing\n")
    assert imports[0].names[0].name == "Thing"
    assert imports[0].names[0].local_name == "T"


def test_invalid_python_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(CompilationError, match="invalid syntax"):
        compile_source("def broken(:\n pass\n", config=project(tmp_path))


def test_parse_diagnostic_has_precise_location(tmp_path: Path) -> None:
    with pytest.raises(CompilationError) as error:
        compile_source("import { A } nope\n", filename="main.py", config=project(tmp_path))
    diagnostic = error.value.diagnostics[0]
    assert (diagnostic.filename, diagnostic.line, diagnostic.column) == ("main.py", 1, 12)
    assert diagnostic.message == "expected 'from' after the named import list"
