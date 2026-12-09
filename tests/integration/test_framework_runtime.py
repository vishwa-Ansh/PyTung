import asyncio
import importlib
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from pytung.runtime.import_hook import install_import_hook, uninstall_import_hook


def test_flask_wsgi_app_remains_framework_managed(tmp_path: Path, monkeypatch) -> None:
    pytest.importorskip("flask")
    module_name = "pytung_flask_entry"
    (tmp_path / f"{module_name}.py").write_text(
        'import { Flask } from "flask"\n'
        "app = Flask(__name__)\n"
        '@app.get("/")\n'
        "def home():\n"
        "    return {'status': 'ok'}\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    sys.modules.pop(module_name, None)
    install_import_hook(tmp_path)
    try:
        module = __import__(module_name)
        response = module.app.test_client().get("/")
        assert response.status_code == 200
        assert response.json == {"status": "ok"}
    finally:
        uninstall_import_hook()
        sys.modules.pop(module_name, None)


def test_uvicorn_discovers_and_serves_fastapi_app_with_pytung_import(
    tmp_path: Path, monkeypatch
) -> None:
    pytest.importorskip("fastapi")
    uvicorn = pytest.importorskip("uvicorn")

    module_name = "pytung_fastapi_entry"
    (tmp_path / f"{module_name}.py").write_text(
        'import { FastAPI } from "fastapi"\n'
        "app = FastAPI()\n"
        '@app.get("/")\n'
        "async def home():\n"
        "    return {'status': 'ok'}\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    sys.modules.pop(module_name, None)
    install_import_hook(tmp_path)
    server_socket = socket.socket()
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind(("127.0.0.1", 0))
    server_socket.listen(128)
    port = server_socket.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(
            f"{module_name}:app",
            host="127.0.0.1",
            port=port,
            lifespan="off",
            log_level="critical",
        )
    )
    failures: list[BaseException] = []

    def serve() -> None:
        try:
            asyncio.run(server.serve(sockets=[server_socket]))
        except Exception as exc:  # noqa: BLE001 - report failures raised in the server thread
            failures.append(exc)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 10
        while not server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.02)
        assert server.started, failures
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as response:
            assert response.status == 200
            assert response.read() == b'{"status":"ok"}'
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        server_socket.close()
        uninstall_import_hook()
        sys.modules.pop(module_name, None)


def test_startup_hook_resolves_local_imports_from_configured_source_root(
    tmp_path: Path, monkeypatch
) -> None:
    source_root = tmp_path / "src"
    controller = source_root / "controller"
    controller.mkdir(parents=True)
    (tmp_path / "pytung.toml").write_text(
        '[project]\nname = "test-app"\nsource_root = "src"\n\n'
        '[aliases]\n"@" = "src"\n',
        encoding="utf-8",
    )
    (controller / "__init__.py").write_text("", encoding="utf-8")
    (controller / "userController.py").write_text(
        "async def root_func():\n    return {'status': 'ok'}\n", encoding="utf-8"
    )
    module_name = "pytung_source_root_app"
    (tmp_path / f"{module_name}.py").write_text(
        'import root_func from "@/controller/userController"\n'
        "async def read_root():\n    return await root_func.root_func()\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    assert str(source_root.resolve()) not in sys.path
    sys.modules.pop(module_name, None)
    install_import_hook(tmp_path)
    try:
        assert str(source_root.resolve()) in sys.path
        module = importlib.import_module(module_name)
        assert asyncio.run(module.read_root()) == {"status": "ok"}
    finally:
        uninstall_import_hook()
        sys.modules.pop(module_name, None)
    assert str(source_root.resolve()) not in sys.path
