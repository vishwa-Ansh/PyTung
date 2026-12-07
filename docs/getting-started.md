# Getting started

This guide creates a small project, configures its source directory, and runs a
Python script that contains PyTung imports.

## 1. Create the project

Use this layout:

```text
my-project/
├── main.py
├── pytung.toml
└── src/
    └── training/
        ├── __init__.py
        └── train.py
```

From `my-project/`, initialize the default configuration:

```console
pytung init
```

The generated config sets `source_root = "src"` and maps `@` to `src`. It
refuses to overwrite an existing `pytung.toml`.

## 2. Define a module

Put this in `src/training/train.py`:

```python
class Trainer:
    def train(self) -> None:
        print("Training started")
```

`src/training/__init__.py` may be empty. Keeping it makes `training` a regular
Python package; Python namespace packages are also supported when importing a
module file from a directory without an initializer.

## 3. Write the entry point

Put this in `main.py`:

```python
import { Trainer } from "@/training/train"

trainer = Trainer()
trainer.train()
```

`@/training/train` means “look below the configured source root, then import
`training.train`.” The generated import is:

```python
from training.train import Trainer
```

## 4. Check and run

```console
pytung check main.py
pytung run main.py
```

`check` validates custom import paths and the transformed Python syntax. It
does not execute `main.py`. `run` transforms and executes the file, and the
original `main.py` remains unchanged.

## 5. Add an alias (optional)

Edit `pytung.toml` to add a shorter prefix:

```toml
[project]
name = "my-project"
source_root = "src"

[aliases]
"@" = "src"
"@training" = "src/training"
```

You can now write `import { Trainer } from "@training/train"`. PyTung still
generates the import name relative to the source root, so the module is
`training.train`.

For all CLI commands, see the [CLI reference](cli.md). For the complete config
schema, see [Configuration](configuration.md).
