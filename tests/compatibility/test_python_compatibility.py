from pathlib import Path

from pytung import PyTungConfig, compile_source


def test_regular_python_features_remain_valid(tmp_path: Path) -> None:
    (tmp_path / "models.py").write_text("value = 42\n")
    source = '''"""docstring mentioning import { Nope } from @/bad"""
import os
from pathlib import Path
@staticmethod
def decorated(x: int) -> str:
    async def inner() -> str:
        return f"{x}: import {{ Nope }} from @/bad"
    yield from (str(x),)
with open(__file__, "r") as stream:
    comment = "# nothing to transform"
'''
    result = compile_source(source, config=PyTungConfig(project_root=tmp_path))
    assert result.code == source
