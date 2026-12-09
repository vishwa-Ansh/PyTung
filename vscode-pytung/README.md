# PyTung for Visual Studio Code

This extension detects PyTung imports in `.py` files and switches those editor
tabs into PyTung language mode. It also supports `.pyt` files and offers
completion for names exported by installed Python modules, including names
inside PyTung Hierarchical Import (PHI) groups. It uses the active Python
extension interpreter when available. Set `pytung.pythonPath` if the package
is installed in a different interpreter.

## Try it from this checkout

Open `vscode-pytung` as a VS Code extension project and press **F5**. In the
Extension Development Host, open a PyTung `.py` or `.pyt` file. The extension
detects custom imports in `.py` and changes that editor tab's language mode.
The custom
language mode avoids Pylance parsing PyTung imports as invalid Python.
Completions are available inside flat and nested imports and after imported
modules or names, such as `np.`, `M.`, or `mean_squared_error.`. Within a group,
the extension queries the corresponding dotted submodule. At a package level,
it suggests exported names and immediate submodules without importing those
submodules just to list them.

Run PyTung files with `pytung run main.py` (or `main.pyt`). The CLI compiles
file contents and does not require a particular extension.

## Install as a VS Code extension

Package this folder as a VSIX with `@vscode/vsce`, then install the resulting
file with `code --install-extension pytung-universal-import-syntax-0.1.9.vsix`.

## Scope

The extension supplies import member completion and syntax coloring. It does
not provide Python type checking or the full Pylance language service for
`.pyt` files. Pylance cannot parse PyTung's custom import grammar directly.
