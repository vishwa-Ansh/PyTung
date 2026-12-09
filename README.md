# PyTung

PyTung lets you import Python modules and their exported objects using
JavaScript-inspired syntax in regular `.py` files. It uses Python's native
import machinery, so modules, classes, and functions remain the real cached
Python objects. PyTung transforms source in memory; your files stay unchanged.

```python
import json from "json"
import { Trainer, CNN as ConvNet } from "@/training/train"

trainer = Trainer()
model = ConvNet()
trainer.train()
model.forward()
print(json.dumps({"status": "complete"}))
```

Use `pytung run main.py` to execute the file. Python 3.11 or newer is required;
PyTung has no runtime dependencies. Version 1.0.0 is marked as an alpha
release.

For apps launched by an external server, install PyTung's opt-in import hook in
the same environment once:

```console
pytung hook install
uvicorn main:app --reload
```

The hook transforms imported project modules while Python loads them. Uvicorn,
Gunicorn, Flask, or Django continue to manage their own application lifecycle;
`pytung run` remains for standalone scripts. See the [framework runtime guide](docs/architecture.md#standard-python-imports-and-application-servers).

## Documentation website

The complete guides are available as a searchable MkDocs site. Preview it with
`python -m pip install -e ".[docs]"` followed by `mkdocs serve`. See the
[documentation home](docs/index.md) and [website maintenance guide](docs/website.md).

## Get started

Install PyTung from a source checkout:

```console
python -m pip install .
```

Create a project configuration with `pytung init`. PyTung creates
`pytung.toml` in the current directory and will not overwrite an existing
file. Set up this project structure:

```text
my-project/
├── pytung.toml
├── main.py
└── src/
    └── training/
        ├── __init__.py
        └── train.py
```

With the default `source_root = "src"`, write this in `main.py`:

```python
import { Trainer } from "@/training/train"

trainer = Trainer()
trainer.train()
```

Define `Trainer` in `src/training/train.py`, then run:

```console
pytung run main.py
```

The [Getting started guide](docs/getting-started.md) walks through the project.
The [basic example](examples/basic_project) is runnable as-is.

## Commands

| Command | Purpose |
| --- | --- |
| `pytung init` | Create a default `pytung.toml` in the current directory. |
| `pytung run main.py` | Transform and execute a Python file. |
| `pytung compile main.py` | Print the transformed Python source. |
| `pytung compile main.py -o build/main.py` | Write transformed code to an output file. |
| `pytung check main.py` | Validate PyTung syntax and local path configuration without running the program. |
| `pytung config` | Show the effective configuration for the current directory. |
| `pytung --help` | Show command help. |
| `pytung --version` | Show the installed version. |

See the [CLI reference](docs/cli.md) for arguments, config discovery, and exit
codes.

## Universal import syntax

Import a complete module and choose the Python variable it is bound to:

```python
import numpy from "numpy"
import numpy as np from "numpy"
import nn from "torch.nn"
```

Import selected objects from any importable module:

```python
import { Path, PurePath as Pure } from "pathlib"
import { BaseModel, Field as field } from "pydantic"
import { Tensor, nn } from "torch"
```

Use PyTung Hierarchical Import (PHI) to select names from several package
submodules in one statement. PHI imports only the requested submodules and
keeps the original Python classes, functions, and module objects:

```python
import {
    metrics: { mean_squared_error, r2_score },
    linear_model as LM,
    preprocessing as PP,
} from "sklearn"

loss = mean_squared_error([1, 2], [1, 3])
model = LM.LinearRegression()
scaler = PP.StandardScaler()
```

Duplicate local names from different submodules are rejected with a diagnostic
that recommends aliases. See [Hierarchical imports](docs/syntax.md#hierarchical-imports-phi)
for nested groups, mixed imports, module aliases, errors, and a PyTorch example.

You can also use project path aliases for your own source files:

```python
import { Trainer, CNN as ConvNet } from "@/training/train"
```

The module path may name a standard-library module, installed package, or local
Python module available to the current interpreter. See
[Import syntax](docs/syntax.md) for details and limitations.

## Configuration

`pytung init` creates a starter configuration. Add aliases as your project
grows:

```toml
[project]
name = "deep-learning-project"
source_root = "src"

[aliases]
"@" = "src"
"@models" = "src/models"
"@training" = "src/training"

[compiler]
preserve_lines = true
validate_python = true

[runtime]
cache = true
```

`@/` points to `source_root` by default. Additional aliases match the longest
configured prefix. Paths are relative to `pytung.toml`; an absolute alias root
can also be configured. `runtime.cache` is reserved and currently has no
effect. See [Configuration](docs/configuration.md).

## Python API

```python
from pytung import PyTungConfig, compile_source, transform_file

result = compile_source(source, filename="main.py", config=config)
print(result.code)
transform_file("main.py", config=config, output="build/main.py")
```

See the [Python API reference](docs/api.md) for signatures, return values,
source maps, and exceptions.

## Important behavior

- Use `pytung run`, `pytung check`, or `pytung compile` for files containing
  PyTung syntax. The standard `python main.py` command cannot parse that syntax.
- Dotted module names use the current interpreter's import system. Path aliases
  are resolved under configured roots.
- `check` validates syntax and configured local paths without importing
  dependencies. Missing modules or exported names are reported when the code
  runs, with source location and the original Python exception as the cause.
- Alias paths cannot escape their configured roots. Symlink escapes are checked
  after path resolution.
- `run` executes local code with normal Python privileges. PyTung is not a
  security sandbox.
- Pylance does not parse PyTung's custom import syntax in `.py` files. The
  optional VS Code extension in [`vscode-pytung`](vscode-pytung/README.md)
  detects PyTung imports and provides import completions in PyTung language
  mode.

Read [Troubleshooting](docs/troubleshooting.md) and the [FAQ](docs/faq.md) for
common questions.

## Development

```console
python -m pip install -e . pytest ruff mypy build
python -m pytest
ruff check src tests
mypy
python -m build
```

CI is configured for Python 3.11–3.14 on Windows, Linux, and macOS. Local
verification has been performed on Windows with Python 3.14; CI results for
other platform/version combinations must be checked before making a release
claim. See [Architecture](docs/architecture.md) and
[Contributing](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
