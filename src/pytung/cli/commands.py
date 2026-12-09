"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pytung import __version__
from pytung.compiler.transformer import transform_file
from pytung.config.loader import load_config
from pytung.exceptions import (
    CompilationError,
    PyTungAttributeError,
    PyTungError,
    PyTungImportError,
)
from pytung.runtime.executor import run_file
from pytung.runtime.import_hook import (
    install_startup_hook,
    startup_hook_installed,
    uninstall_startup_hook,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pytung", description="Run Python files with universal import syntax."
    )
    parser.add_argument("--version", action="version", version=f"pytung {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="create a default pytung.toml")
    run = commands.add_parser("run", help="transform and execute a Python file")
    run.add_argument("file")
    run.add_argument("args", nargs=argparse.REMAINDER)
    compile_cmd = commands.add_parser("compile", help="print or write transformed Python")
    compile_cmd.add_argument("file")
    compile_cmd.add_argument("-o", "--output")
    check = commands.add_parser("check", help="validate imports and Python syntax")
    check.add_argument("file")
    commands.add_parser("config", help="display effective project configuration")
    hook = commands.add_parser("hook", help="enable PyTung imports for external Python servers")
    hook_actions = hook.add_subparsers(dest="hook_action", required=True)
    hook_actions.add_parser("install", help="install the startup hook in this Python environment")
    hook_actions.add_parser("uninstall", help="remove the startup hook from this Python environment")
    hook_actions.add_parser("status", help="show whether this environment has the startup hook")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "init":
            target = Path.cwd() / "pytung.toml"
            if target.exists():
                print(f"pytung: {target} already exists", file=sys.stderr)
                return 2
            target.write_text(
                '[project]\nname = "my-project"\nsource_root = "src"\n\n'
                '[aliases]\n"@" = "src"\n\n[compiler]\n'
                "preserve_lines = true\nvalidate_python = true\n\n[runtime]\ncache = true\n",
                encoding="utf-8",
            )
            print(f"Created {target}")
            return 0
        if args.command == "config":
            config = load_config()
            print(
                json.dumps(
                    {
                        "project_root": str(config.project_root),
                        "name": config.name,
                        "source_root": config.source_root,
                        "aliases": dict(config.effective_aliases()),
                        "preserve_lines": config.preserve_lines,
                        "validate_python": config.validate_python,
                        "cache": config.cache,
                    },
                    indent=2,
                )
            )
            return 0
        if args.command == "hook":
            if args.hook_action == "install":
                target = install_startup_hook()
                print(f"Installed PyTung startup hook: {target}")
                print("Restart Python processes in this environment to activate it.")
                return 0
            if args.hook_action == "uninstall":
                if uninstall_startup_hook():
                    print("Removed the PyTung startup hook.")
                else:
                    print("The PyTung startup hook is not installed.")
                return 0
            print("Installed" if startup_hook_installed() else "Not installed")
            return 0
        file_path = Path(args.file).expanduser().resolve()
        config = load_config(start=file_path.parent)
        if args.command == "run":
            run_file(file_path, args.args, config)
        else:
            output = getattr(args, "output", None)
            result = transform_file(file_path, config=config, output=output)
            if args.command == "compile" and output is None:
                sys.stdout.write(result.code)
            else:
                print(f"{args.file}: OK")
        return 0
    except CompilationError as exc:
        for diagnostic in exc.diagnostics:
            print(diagnostic, file=sys.stderr)
        return 1
    except (PyTungImportError, PyTungAttributeError) as exc:
        print(f"pytung: {exc}", file=sys.stderr)
        if exc.__cause__ is not None:
            print(f"  caused by {type(exc.__cause__).__name__}: {exc.__cause__}", file=sys.stderr)
        return 1
    except PyTungError as exc:
        print(f"pytung: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"pytung: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
