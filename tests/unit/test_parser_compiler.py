from dataclasses import replace
from pathlib import Path

import pytest

from pytung import CompilationError, PyTungConfig, PyTungSyntaxError, compile_source
from pytung.parser import ImportKind, parse_imports


def project(tmp_path: Path) -> PyTungConfig:
    (tmp_path / "training").mkdir()
    (tmp_path / "training" / "__init__.py").write_text("class Trainer: pass\nclass CNN: pass\n")
    return PyTungConfig(project_root=tmp_path)


def test_named_alias_and_multiline(tmp_path: Path) -> None:
    source = "import {\n Trainer as T,\n CNN\n} from @/training\nvalue = 4\n"
    result = compile_source(source, config=project(tmp_path))
    assert "import_attribute" in result.code
    assert "'Trainer'" in result.code and "'CNN'" in result.code
    assert result.code.endswith("\n\n\n\nvalue = 4\n")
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
    assert "# keep" in code
    assert code.endswith("\n")


def test_disabled_line_preservation_keeps_valid_code_and_source_map(tmp_path: Path) -> None:
    config = replace(project(tmp_path), preserve_lines=False)
    source = "before = 1\nimport {\n Trainer\n} from @/training\nafter = 2\n"
    result = compile_source(source, config=config)
    lines = result.code.splitlines()
    assert lines[0] == "before = 1"
    assert "import_attribute" in lines[1]
    assert lines[2] == "after = 2"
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


def test_parser_supports_module_forms_and_preserves_standard_imports() -> None:
    source = (
        'import numpy from "numpy"\n'
        "import dataframe as df from 'pandas'\n"
        "import os\nfrom pathlib import Path\n"
    )
    imports = parse_imports(source)
    assert len(imports) == 2
    assert imports[0].kind == ImportKind.MODULE
    assert imports[0].module_alias == "numpy"
    assert imports[0].source == "numpy"
    assert imports[1].module_alias == "df"
    assert imports[1].source == "pandas"


def test_multiline_named_import_comments_and_trailing_comma() -> None:
    imports = parse_imports('import {\n  Path, # comment\n  PurePath as PP,\n} from "pathlib"\n')
    assert [item.local_name for item in imports[0].names] == ["Path", "PP"]
    assert imports[0].source == "pathlib"


def test_parser_recognizes_hierarchical_imports_and_module_aliases() -> None:
    imports = parse_imports(
        'import {\n'
        '  metrics: { mean_squared_error, r2_score as r2, },\n'
        '  linear_model as LM,\n'
        '} from "sklearn"\n'
    )
    statement = imports[0]
    assert statement.items is not None
    assert statement.items[0].name == "metrics"
    assert [item.local_name for item in statement.items[0].children or ()] == [
        "mean_squared_error",
        "r2",
    ]
    assert statement.items[1].local_name == "LM"
    assert "import_hierarchy" in compile_source(
        'import { metrics: { mean_squared_error } } from "sklearn"\n'
    ).code


def test_nested_import_collisions_suggest_aliases() -> None:
    with pytest.raises(CompilationError, match="module_a.*module_b.*use aliases"):
        compile_source(
            'import { module_a: { Model }, module_b: { Model } } from "mypackage"\n'
        )


def test_nested_collision_points_to_repeated_name() -> None:
    source = (
        'import {\n'
        '    module_a: { Model },\n'
        '    module_b: { Model },\n'
        '} from "mypackage"\n'
    )
    with pytest.raises(CompilationError) as error:
        compile_source(source, filename="main.py")
    diagnostic = error.value.diagnostics[0]
    assert diagnostic.line == 3
    assert diagnostic.column == 17


def test_invalid_python_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(PyTungSyntaxError, match="invalid syntax"):
        compile_source("def broken(:\n pass\n", config=project(tmp_path))


def test_parse_diagnostic_has_precise_location(tmp_path: Path) -> None:
    with pytest.raises(CompilationError) as error:
        compile_source("import { A } nope\n", filename="main.py", config=project(tmp_path))
    diagnostic = error.value.diagnostics[0]
    assert (diagnostic.filename, diagnostic.line, diagnostic.column) == ("main.py", 1, 12)
    assert diagnostic.message == "expected 'from' after the named import list"
    assert "module after its closing brace" in (diagnostic.explanation or "")
    rendered = diagnostic.render("import { A } nope\n")
    assert "import { A } nope" in rendered
    assert "Why:" in rendered and "Hint:" in rendered
