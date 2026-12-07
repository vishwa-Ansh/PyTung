"""Measure parser, transform, and runtime overhead on reproducible local inputs."""

from pathlib import Path
from tempfile import TemporaryDirectory
from timeit import timeit

from pytung import PyTungConfig, compile_source
from pytung.parser import parse_imports
from pytung.runtime.executor import run_file

with TemporaryDirectory() as temp:
    root = Path(temp)
    (root / "models.py").write_text("class Model: pass\n", encoding="utf-8")
    config = PyTungConfig(project_root=root)
    imports = ["import { Model } from @/models"] * 50
    source = "\n".join(imports + [f"value_{i} = {i}" for i in range(1000)])
    parse_time = timeit(lambda: parse_imports(source), number=5) / 5
    transform_time = timeit(lambda: compile_source(source, config=config), number=5) / 5
    script = root / "run.py"
    script.write_text('import { Path } from "pathlib"\nvalue = Path(".")\n', encoding="utf-8")
    runtime_time = timeit(lambda: run_file(script, config=config), number=5) / 5
    print(f"Source: {len(source):,} characters, 50 imports")
    print(f"Mean parse time (5 runs): {parse_time:.3f}s")
    print(f"Mean transform time (5 runs): {transform_time:.3f}s")
    print(f"Mean run time (5 runs, one pathlib import): {runtime_time:.3f}s")
