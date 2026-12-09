# Universal import syntax

PyTung supports three import forms in regular Python source files. Module paths
are strings interpreted at runtime using the current Python interpreter.

## Import a module

```python
import numpy from "numpy"
import np as numpy_alias from "numpy"
import nn from "torch.nn"
```

The first identifier is the variable that receives the imported module. The
optional `as` identifier changes that local binding. The path can be any module
path accepted by Python's import system, including standard-library modules,
installed packages, and local packages available on `sys.path`.

For example, `import np from "numpy"` binds the actual `numpy` module object to
`np`; it does not make a wrapper or copy.

## Import named objects

```python
import { Path, PurePath } from "pathlib"
import { BaseModel, Field as field } from "pydantic"
import { Tensor as TorchTensor, nn } from "torch"
```

PyTung imports the module, looks up each requested attribute, and binds the
actual object into the current Python scope. Classes and functions retain their
identity, methods, and call signatures. An alias changes only the local name.

The braces may span lines and include comments, arbitrary whitespace, and a
trailing comma:

```python
import {
    BaseModel,
    Field as field,  # field metadata helper
    ConfigDict,
} from "pydantic"
```

## Hierarchical imports (PHI)

PyTung Hierarchical Import lets one statement import names from selected
submodules of a package. Each group name is resolved as a dotted submodule with
Python's normal import machinery; PyTung does not search or preload sibling
modules.

```python
import {
    metrics: {
        mean_squared_error,
        mean_absolute_error,
        r2_score,
    },
    linear_model: {
        LinearRegression,
        LogisticRegression,
    },
    preprocessing: {
        StandardScaler,
        OneHotEncoder,
    },
    model_selection: {
        train_test_split,
    },
} from "sklearn"
```

The imported functions and classes are the actual objects from their
submodules. Groups can be nested to any depth, for example
`subpackage: { child: { Thing } }` resolves `package.subpackage.child`.

### Module aliases and mixed imports

Alias a submodule at the root to keep it as a module object:

```python
import {
    metrics as M,
    linear_model as LM,
    preprocessing as PP,
} from "sklearn"

loss = M.mean_squared_error([1, 2], [1, 3])
model = LM.LinearRegression()
scaler = PP.StandardScaler()
```

Submodule groups, module aliases, and other groups can be combined in the same
statement:

```python
import {
    metrics: { mean_squared_error, r2_score },
    linear_model as LM,
    preprocessing: { StandardScaler },
} from "sklearn"
```

For PyTorch, import the `nn` and `optim` submodules without loading unrelated
parts of a project package:

```python
import {
    nn: { Linear, ReLU },
    optim as optim,
} from "torch"

model = Linear(10, 2)
activation = ReLU()
optimizer_type = optim.Adam
```

A root-level aliased entry such as `metrics as M` first resolves the dotted
submodule `package.metrics`. If that submodule does not exist, PyTung falls
back to the root package attribute, preserving existing forms such as
`Field as field` when importing an exported object.

### Name collisions

PyTung rejects multiple imports that would bind different submodules to the
same local name rather than silently replacing an earlier value:

```python
import {
    module_a: { Model },
    module_b: { Model },
} from "mypackage"
```

Give each binding its own alias to fix the collision:

```python
import {
    module_a: { Model as AModel },
    module_b: { Model as BModel },
} from "mypackage"
```

The collision is reported as a source-located syntax diagnostic. Missing
submodules raise `PyTungImportError`; missing exported names raise
`PyTungAttributeError`. Both retain the original Python exception as their
cause and identify the requested dotted module path.

## Import local project modules

Use path aliases when you want paths relative to the project rather than
importable dotted module names:

```python
import { Trainer } from "@/training/train"
import train_module from "@/training/train"
```

`@/` maps to `project.source_root`. Other aliases, such as `@models`, can be
configured in `pytung.toml`. Project-relative paths and absolute paths are also
accepted when they resolve inside a configured alias root. See
[Configuration](configuration.md).

## Standard Python remains available

PyTung only transforms its custom forms. Ordinary Python imports remain valid
and unchanged:

```python
import os
import sys
from pathlib import Path
from collections import deque
```

Import-like text inside comments, normal strings, docstrings, and f-strings is
not treated as PyTung syntax. Custom imports can appear in a function or other
Python scope; their bindings follow that scope's normal Python behavior.

## Module path spelling

Use dotted import names for installed modules, for example `"torch.nn"` or
`"sklearn.model_selection"`. Use slash-separated paths for configured project
aliases, for example `"@/models/cnn"`. Single- and double-quoted paths are
supported. Bare paths are supported for compatibility with the original local
import syntax, though quoted paths are easier to read.

## Errors and validation

`pytung check file.py` parses and transforms the source without importing the
requested modules. This keeps checks lightweight and avoids importing packages
or running their initialization code. At runtime, PyTung raises
`PyTungImportError` for a module that cannot be imported and
`PyTungAttributeError` for a requested name that the module does not expose.
Both include the source filename and line, and chain the original Python error
as `__cause__`.

PyTung validates transformed Python syntax by default. Malformed custom
statements raise `PyTungSyntaxError`, which carries source-located diagnostics.

## Limitations

- Module names must be absolute dotted names. For local relative imports, use a
  configured path alias.
- An imported name must be a module attribute. Methods should be imported via
  their containing class or object, then called normally.
- Import statements run at their position in the program. Import side effects
  and failures therefore occur when that line executes.
- `python file.py` cannot parse custom syntax directly. Use `pytung run`, or
  generate valid Python with `pytung compile`.
- External servers can import PyTung modules after the opt-in
  [startup hook](cli.md#pytung-hook-installstatusuninstall) is installed in
  their Python environment. The hook applies to imported project modules; it
  does not transform a script passed directly to `python file.py`.
