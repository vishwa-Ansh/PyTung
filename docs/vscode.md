# Visual Studio Code

Pylance parses `.py` files as Python. It reports PyTung's custom imports as
syntax errors, and those errors prevent normal completion from understanding
the names imported by PyTung.

PyTung includes an optional VS Code extension in the repository's
`vscode-pytung/` directory. It detects PyTung imports and
switches the editor tab to the `pytung` language mode. This clears Python
parser diagnostics for that file and adds completions for names exported by
installed modules.

## Install from a VSIX

From the repository root, build the local package with PowerShell:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\vscode-pytung\build-vsix.ps1
```

Install the generated `.vsix` from the VS Code Extensions view using **Install
from VSIX…**, or run:

```console
code --install-extension path/to/generated-extension.vsix
```

Reload the VS Code window after installation.

## Completions

The extension suggests names inside flat imports and PHI groups. For a nested
group it queries that dotted submodule, and for package-level entries it can
suggest immediate submodules as well as exported names:

```python
import {
    metrics: { mean_squared_error },
    linear_model as LM,
} from "sklearn"

LM.
```

After imports, completions also follow aliases and nested imported names, such
as `LM.`, `mean_squared_error.`, or `M.` for `metrics as M`.

It uses the active Python extension interpreter when available. Set
`pytung.pythonPath` in VS Code settings if the package is installed in another
environment.

## Limitations

PyTung language mode does not provide the full Pylance type checker, go-to
definition, or type-aware completion. The extension offers syntax coloring and
runtime-based import member suggestions. Use `pytung check` for PyTung syntax
validation and `pytung compile` to generate valid Python for static analysis.
