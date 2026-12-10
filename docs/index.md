Title: PyTung: Python Import System by Ansh Vishwakarma
Description: PyTung is an open-source Python import system created by Ansh Vishwakarma. Learn its JavaScript-inspired imports, nested package imports, configuration, and CLI.
Author: Ansh Vishwakarma

# PyTung

Created and maintained by [Ansh Vishwakarma](https://github.com/vishwa-Ansh).

**JavaScript-inspired imports for Python projects.** PyTung lets you import
modules, selected objects, and names from nested package modules in a compact
syntax, then transforms that code to Python in memory when you run it. Your
source files remain unchanged.

```python
import json from "json"
import { Trainer, CNN as ConvNet } from "@/training/train"

model = ConvNet()
Trainer(model).train()
print(json.dumps({"status": "complete"}))
```

PyTung Hierarchical Import (PHI) can select objects from several submodules in
one statement:

```python
import {
    metrics: { mean_squared_error, r2_score },
    linear_model as LM,
} from "sklearn"
```

<div class="grid cards" markdown>

-   :material-rocket-launch-outline: __Get started in five minutes__

    Set up a project, configure `pytung.toml`, and run your first script.

    [Start here](getting-started.md)

-   :material-import: __Learn the syntax__

    Import modules, use PHI groups, select named objects, and add aliases.

    [Import syntax](syntax.md)

-   :material-cog-outline: __Configure a project__

    Understand alias roots, compiler settings, path safety, and config lookup.

    [Configuration](configuration.md)

-   :material-console: __Use the CLI or API__

    Run, validate, or compile scripts; integrate PyTung from Python code.

    [CLI reference](cli.md) · [Python API](api.md)

</div>

## Install

PyTung requires Python 3.11 or newer. It has no runtime dependencies. From the
project checkout:

```console
python -m pip install .
```

Then initialize and run a project:

```console
pytung init
pytung run main.py
```

For FastAPI, Flask, Django, or another framework-managed application, install
the optional import hook once in the active environment with `pytung hook
install`; then launch the app with its normal server command. See
[Framework-managed execution](architecture.md#standard-python-imports-and-application-servers).

See [Installation](installation.md) for editable installs and wheel builds.

## What PyTung does

PyTung recognizes custom imports in ordinary source files and transforms them
to calls into Python's native import system. Imported modules, classes, and
functions remain the actual Python objects. Standard Python imports continue to
work as usual.

```python
import np as numpy from "numpy"
import { Path, PurePath as Pure } from "pathlib"
import { Trainer } from "@/training/train"
```

## Important: run PyTung files through PyTung

Python itself cannot parse PyTung's custom import forms. Use `pytung run`,
`pytung check`, or `pytung compile` for files containing them. `python main.py`
will report a syntax error before PyTung can transform the source.

For VS Code, the optional extension in the `vscode-pytung/` source directory
provides syntax highlighting and import completions. Its custom language mode
replaces Pylance for files containing PyTung imports; it does not add Python
type checking. See [VS Code](vscode.md).

## Learn by topic

| If you want to… | Read |
| --- | --- |
| Understand when PyTung is useful | [Overview](overview.md) |
| Create a working project | [Getting started](getting-started.md) |
| Import installed packages and local modules | [Import syntax](syntax.md) |
| Configure aliases and compiler behavior | [Configuration](configuration.md) |
| Find the right command or option | [CLI reference](cli.md) |
| Transform files from Python code | [Python API](api.md) |
| Solve an error | [Troubleshooting](troubleshooting.md) |

## Project status

PyTung is an alpha project. Check the project's CI results before relying on
it in a production deployment.
