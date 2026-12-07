"""Small reproducible cold transformation benchmark; reports measurements, makes no claims."""

from pathlib import Path
from tempfile import TemporaryDirectory
from timeit import timeit

from pytung import PyTungConfig, compile_source

with TemporaryDirectory() as temp:
    root = Path(temp)
    (root / "models.py").write_text("class Model: pass\n", encoding="utf-8")
    config = PyTungConfig(project_root=root)
    imports = ["import { Model } from @/models"] * 50
    source = "\n".join(imports + [f"value_{i} = {i}" for i in range(1000)])
    cold = timeit(lambda: compile_source(source, config=config), number=1)
    warm = timeit(lambda: compile_source(source, config=config), number=3) / 3
    print(f"Source: {len(source):,} characters, 50 imports")
    print(f"First transformation: {cold:.3f}s")
    print(f"Mean of 3 subsequent transformations: {warm:.3f}s")
