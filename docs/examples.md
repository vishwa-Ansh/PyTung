# Examples

## Import a module

```python
import json from "json"

payload = {"ok": True}
print(json.dumps(payload))
```

The imported variable is the actual module object.

## Import selected names

```python
import { Path, PurePath as Pure } from "pathlib"

root = Path("data")
relative = Pure("reports", "daily.csv")
print(root / relative)
```

PyTung imports the named attributes from the module. Aliases only change the
local variable name.

## Use a local source alias

Given this project layout:

```text
project/
├── main.py
├── pytung.toml
└── src/
    └── services/
        ├── __init__.py
        └── users.py
```

Configure the source root and import the module:

```toml
[project]
source_root = "src"
```

```python
import { UserService } from "@/services/users"

service = UserService()
```

The `@/` prefix resolves relative to `source_root`. See [Configuration](configuration.md).

## Import within a function

Custom imports may appear in Python scopes:

```python
def load_report(path: str) -> str:
    import { read_text } from "@/files/reports"
    return read_text(path)
```

The import executes when the function runs, following ordinary Python scope
and execution behavior.

## Multiline named imports

```python
import {
    BaseModel,
    Field as field,
    ConfigDict,
} from "pydantic"
```

Comments, whitespace, and a trailing comma are allowed. Run `pytung check
main.py` to validate the syntax without importing Pydantic.

For a complete runnable project, see the `examples/basic_project` directory in
the source repository.
