# Configuration

PyTung reads project settings from `pytung.toml`. For `run`, `check`, and
`compile`, discovery starts in the target Python file's directory and walks up
to the filesystem root. The closest `pytung.toml` is used. The `config`
command starts discovery from the current working directory.

The file is parsed as TOML data; it is never executed. Paths in it are relative
to the directory containing `pytung.toml`, unless a path is absolute.

## Complete example

```toml
[project]
name = "deep-learning-project"
source_root = "src"

[aliases]
"@" = "src"
"@models" = "src/models"
"@training" = "src/training"
# Optional: enable slash-prefixed imports from this root.
"/" = "src"

[compiler]
preserve_lines = true
validate_python = true

[runtime]
cache = true
```

## Settings

### `[project]`

- `name` is an optional display name. It does not affect imports.
- `source_root` is the default root for `@/` imports. It defaults to `"."`.

### `[aliases]`

Each key is an import prefix and each value is a filesystem root. The `@`
prefix defaults to `source_root`; an explicit `"@"` value overrides that
default. Other common keys look like `"@models"` or `"@training"`.

PyTung uses the longest matching alias prefix. For example, with both `"@"` and
`"@models"` configured, `@models/cnn` uses `@models`. Alias paths are checked
after filesystem resolution and cannot escape their configured root.

A `/` alias is optional. Add it explicitly to enable imports such as
`/models/cnn`. Without that setting, use `@/models/cnn` or a project-relative
path inside a configured root.

Absolute alias roots are allowed when explicitly set in the config. Import
paths that are absolute must still resolve inside a configured alias root.

### `[compiler]`

- `preserve_lines` defaults to `true`. PyTung inserts blank lines when it
  replaces a multiline import so later traceback line numbers continue to
  match the original source. When false, generated code is more compact and
  `CompileResult.source_map` provides the line correspondence.
- `validate_python` defaults to `true` and validates transformed code with
  Python's AST parser before returning it or running it.

Both values must be TOML booleans.

### `[runtime]`

- `cache` defaults to `true`, but no transformation cache is implemented in
  version 0.1.0. This setting currently has no effect.

Unknown sections and options are errors. See [Troubleshooting](troubleshooting.md)
if a file is not being discovered or a path does not resolve.
