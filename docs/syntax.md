# Import syntax

PyTung adds one import form to Python source files:

```text
import { name [, name [as local_name]] [, ...] } from module_path
```

For example:

```python
import { Trainer, CNN as ConvNet } from "@/training/train"
```

PyTung transforms it into:

```python
from training.train import Trainer, CNN as ConvNet
```

## Names and aliases

- Each imported name must be a valid, non-keyword Python identifier.
- `as local_name` gives the imported object a different local name.
- Two imports in the same statement cannot bind the same local name.
- A trailing comma is allowed.
- Names refer to module-level values. A class method is not an independent
  module export; import the class and call its method on an instance.

## Multiline form

Whitespace and comments are allowed between names inside the braces:

```python
import {
    Trainer,  # the trainer class
    CNN as ConvNet,
} from "@/training/train"
```

The statement must be at module scope (start at column zero). Ordinary Python
imports remain unchanged:

```python
import json
from pathlib import Path
```

Text that looks like an import inside comments, strings, docstrings, and
f-strings is ignored by the scanner.

## Module paths

The path after `from` can be quoted or bare. Prefer quoted paths for readability:

```python
import { Trainer } from "@/training/train"
import { Trainer } from @/training/train
```

Supported path forms include:

- `@/training/train`: path relative to the `@` alias, which defaults to
  `project.source_root`.
- `@training/train`: path relative to a configured `@training` alias.
- `src/training/train.py`: project-relative path, when it falls under a
  configured alias root.
- An absolute path inside a configured alias root.

Use forward slashes in source syntax on every platform. PyTung normalizes
Windows path separators during resolution. Resolved paths must stay inside a
configured alias root.

## Unsupported forms

PyTung 0.1.0 supports module-level named imports only. Default imports,
namespace imports, wildcard imports, dynamic imports, method-level imports,
relative-dot Python import syntax, and custom imports inside functions or
classes are not supported. Python's regular import syntax remains available
for these use cases.

After transformation, PyTung validates the result with `ast.parse` by default.
`pytung check` resolves the module path but does not verify that each requested
name exists. Python reports a missing exported name when the program runs.
