# PyTung

PyTung lets you write JavaScript-style named imports in regular Python `.py`
files. It transforms those imports in memory, then runs the transformed source
with Python. Your source files stay unchanged.

```python
import { Trainer, CNN as ConvNet } from "@/training/train"

trainer = Trainer()
model = ConvNet()
trainer.train()
model.forward()
```

Use `pytung run main.py` to execute the file. Python 3.11 or newer is required;
PyTung has no runtime dependencies. Version 0.1.0 is an alpha release and has
not yet been verified on every supported platform.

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
        └── train.py
```

With the default `source_root = "src"`, add this to `main.py`:

```python
import { Trainer } from "@/training/train"

trainer = Trainer()
trainer.train()
```

Define `Trainer` in `src/training/train.py`, then run:

```console
pytung run main.py
```

The full guide is in [Getting started](docs/getting-started.md). A runnable
example is in [examples/basic_project](examples/basic_project).

## Commands

| Command | Purpose |
| --- | --- |
| `pytung init` | Create a default `pytung.toml` in the current directory. |
| `pytung run main.py` | Transform and execute a Python file. |
| `pytung compile main.py` | Print the transformed Python source. |
| `pytung compile main.py -o build/main.py` | Write transformed code to an output file. |
| `pytung check main.py` | Validate imports and transformed syntax without running the program. |
| `pytung config` | Show the effective configuration for the current directory. |
| `pytung --help` | Show command help. |
| `pytung --version` | Show the installed version. |

See the [CLI reference](docs/cli.md) for arguments, config discovery, and exit
codes.

## Import syntax

```python
import { Trainer, CNN, ResNet } from "@/training/train"
import { Trainer as ModelTrainer, CNN as ConvNet } from "@/training/train"
import {
    Trainer,
    CNN as ImageModel,
} from "@/training/train"
```

PyTung converts these statements to ordinary Python imports, for example:

```python
from training.train import Trainer, CNN as ConvNet
```

Only module-level named imports are supported. PyTung leaves regular Python
imports, strings, comments, f-strings, and other Python syntax alone. See
[Import syntax](docs/syntax.md) for the supported grammar and limitations.

## Configuration

`pytung init` creates a starter configuration. You can add aliases as your
project grows:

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
can also be configured. The `cache` option is reserved and currently has no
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
  PyTung syntax. `python main.py` cannot parse the custom import statement.
- Imports resolve to Python modules or packages under configured alias roots.
  A directory imported as a package must contain `__init__.py`; module files
  can also live in namespace package directories. Missing exported names are
  reported by Python when the program runs; `check` does not execute or inspect
  imported modules.
- Alias paths cannot escape their configured roots. Symlink escapes are checked
  after path resolution.
- `run` executes local code with normal Python privileges. PyTung is not a
  security sandbox.
- Type checker plugins, editor integrations, syntax highlighting, and language
  server features are not implemented.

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
