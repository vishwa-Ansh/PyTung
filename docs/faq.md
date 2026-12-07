# Frequently asked questions

### Do I need a new file extension?

No. Keep `.py` files. Use `pytung run`, `pytung check`, or `pytung compile` on
files that contain PyTung import syntax. The standard `python main.py` command
cannot parse that syntax before PyTung transforms it.

### Does PyTung modify my source file?

No. `run`, `check`, and `compile` read the input without changing it. `compile
-o output.py` writes generated code to the separate output path you provide.

### Do normal Python imports still work?

Yes. PyTung transforms only the custom named import statement. Standard Python
imports, strings, comments, f-strings, and other language syntax remain Python.

### Can I import a class method directly?

No. Import the class, create an instance, and call the method:

```python
import { Trainer } from "@/training/train"

trainer = Trainer()
trainer.train()
```

### Does `check` run my program?

No. It resolves the requested modules and validates the transformed syntax. It
does not execute code or verify the names exported by an imported module.

### Is PyTung a sandbox?

No. `pytung run` executes the project with the current user's normal Python
permissions. Only run code you trust.

### Does Pyright or mypy understand the new syntax?

Not directly. Editor integrations, type checker plugins, and language-server
features are not implemented. `pytung compile` can produce standard Python for
inspection or a separate build step.

### Is the `cache` setting active?

No. The setting is reserved for future use; version 0.1.0 does not cache source
transformations.
