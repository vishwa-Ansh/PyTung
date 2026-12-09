# Overview

PyTung adds a small import transformation layer to Python source code. It is
intended for projects that prefer JavaScript-style named imports or need
project-relative aliases for local modules.

## How it works

1. PyTung reads a source file or source string.
2. Its parser recognizes only documented custom import forms.
3. The compiler replaces those forms with calls to PyTung's runtime importer.
4. Python executes the transformed code using its normal import machinery.

`pytung run` performs these steps in memory. It never rewrites the input file.
`pytung compile` can print the transformed Python or write it to a separate
output file.

For framework-managed apps, the optional import hook lets the standard Python
import system transform project modules as they load. This keeps the framework
in charge of application discovery, ASGI/WSGI serving, event loops, and
requests. See [Architecture](architecture.md#standard-python-imports-and-application-servers).

## Example

```python
import http_client from "httpx"
import { BaseModel, Field as field } from "pydantic"
import { UserService } from "@/services/users"
import { metrics: { mean_squared_error }, linear_model as LM } from "sklearn"
```

- `http_client` receives the module object imported from `httpx`.
- `BaseModel` and `Field` are looked up on the imported `pydantic` module.
- `field` is the local name for that same `Field` object.
- `@/services/users` resolves beneath the configured source root.
- PHI resolves `sklearn.metrics` and `sklearn.linear_model` directly, then
  binds the requested function and module objects.

## When PyTung may fit

- You want to name exactly which objects a module contributes to a file.
- You want short, configured paths for modules in your own source tree.
- You are comfortable executing files with `pytung run` or compiling them
  before using tools that expect standard Python syntax.

## Runtime behavior and boundaries

- Imports run when execution reaches the statement, so Python import side
  effects and errors happen at that point.
- Modules use Python's import cache and import hooks.
- `pytung check` validates syntax and local paths but does not import external
  packages or verify their exported names.
- PyTung is not a sandbox. Executed code has the current user's permissions.
- Pylance and other Python parsers do not understand custom PyTung imports in
  raw source. The optional VS Code extension provides import completions, not
  full Python language-service support.

See [Architecture](architecture.md) for the transformation pipeline and
[FAQ](faq.md) for common questions.
