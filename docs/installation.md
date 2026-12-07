# Installation

PyTung requires Python 3.11 or newer and has no runtime dependencies. Version
0.1.0 is currently an alpha source release. Install it from the repository
checkout or from a wheel produced by the build; do not assume it is available
from a package index.

## Install from the source checkout

From the repository root, run:

```console
python -m pip install .
```

To edit PyTung itself, use an editable install:

```console
python -m pip install -e .
```

Both commands install the `pytung` command. You can also invoke the CLI as
`python -m pytung`.

## Install a built wheel

Build the wheel from the repository root:

```console
python -m pip install build
python -m build
```

Then install the generated wheel from `dist/`:

```console
python -m pip install dist/pytung-0.1.0-py3-none-any.whl
```

The wheel filename may include a different version. Use the filename generated
by your build.

## Confirm the installation

```console
pytung --version
pytung --help
```

If the command is not found, check that the Python environment's scripts
directory is on your `PATH`, or run `python -m pytung --help` with that same
environment's Python executable.

PyTung reads and transforms a source file in memory. `run` never overwrites the
input. `compile -o` writes transformed Python only to the output path you name.
