# Examples

## Import a module

```python
import json from "json"

payload = {"ok": True}
print(json.dumps(payload))
```

The imported variable is the actual module object.

## Import from several package submodules

PHI imports only the selected submodules and exposes their objects directly:

```python
import {
    metrics: { mean_squared_error, r2_score },
    linear_model as LM,
    preprocessing as PP,
    model_selection: { train_test_split },
} from "sklearn"

X_train, X_test = train_test_split([[0], [1], [2], [3]])
model = LM.LinearRegression()
scaler = PP.StandardScaler()
loss = mean_squared_error([1, 2], [1, 3])
```

The same syntax works with deep-learning packages. This PyTorch example imports
the `nn` and `optim` submodules directly:

```python
import {
    nn: { Linear, ReLU },
    optim as optim,
} from "torch"

model = Linear(10, 2)
activation = ReLU()
optimizer_type = optim.Adam
```

Repeated local names from different submodules are a syntax error. Alias the
names to keep each binding distinct. See [Import syntax](syntax.md#name-collisions).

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

## Framework-managed FastAPI and Flask applications

Put PyTung imports in an ordinary application module and export the framework's
usual application object:

```python title="main.py"
import { FastAPI } from "fastapi"

app = FastAPI()

@app.get("/")
async def home():
    return {"status": "ok"}
```

Install the startup hook in the same virtual environment as FastAPI and
Uvicorn, then use the normal server command:

```console
pytung hook install
uvicorn main:app --reload
```

For Flask, export `app` the same way and use a WSGI server such as Gunicorn:

```python title="wsgi.py"
import { Flask } from "flask"

app = Flask(__name__)

@app.get("/")
def home():
    return {"status": "ok"}
```

```console
pytung hook install
gunicorn wsgi:app
```

The server imports the module and manages the application lifecycle. PyTung
transforms only the module source; it does not start or control the server.
Remove the environment hook with `pytung hook uninstall` when it is no longer
needed. For Django, the same setup applies to the normal
`project.asgi:application` or `project.wsgi:application` import path.
