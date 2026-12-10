# Configure the runtime

Create one runtime in the extension’s root `__init__.py` and share it across operators.

```python
from blendjob import JobRuntime

runtime = JobRuntime("example_job")
```

Choose a lowercase ASCII identifier for the namespace. It prefixes built-in operators such as `example_job.cancel_job`. This configuration runs local tasks with Blender’s Python. Add `environment` for server calls. Server storage defaults to `.example_job` in the user’s home directory.

## Status bar progress width

If a long progress message gets cut off, use `config` to widen the progress bar. Replace the line that creates `runtime` in [Getting started](getting-started.md) with this code.

```python
runtime = JobRuntime(
    "example_job",
    config={"progress_width": 24, "progress_cursor": False},
)
```

`progress_width` defaults to `15` Blender UI units (`ui_units_x`). It accepts any positive finite number, including fractional values.

`progress_cursor` defaults to `True`. Set it to `False` to keep the normal cursor. The panel layout determines the width of `runtime.draw_jobs(layout)`.

## Locate the server

The default entry point is `server/__init__.py:server`, relative to the Python file that creates the runtime. The part after the colon names the `JobServer` instance. Adjust the relative path when moving the runtime.

This example in `ui/runtime.py` loads the extension’s top-level `server/` package and submits a calculation after setup.

```python
def after_setup(runtime):
    runtime.submit("double", {"value": 21})


runtime = JobRuntime(
    "example_job",
    server="../server/__init__.py:server",
    environment={"python": "3.12"},
    post_setup=after_setup,
)
```

The runtime resolves the path at construction. If it fails, check the caller’s directory. After successful setup, `post_setup` runs on the main thread and submits a [regular job](submission.md).

## Manage the server

Setup and migration use the paths in [Environment and storage](environment.md). Each method returns an `Operation`.

| Method | Action |
| --- | --- |
| `runtime.start()` | Start the server |
| `runtime.stop()` | Cancel tasks using the server and stop the server |
| `runtime.restart()` | Cancel tasks using the server and restart the server |
| `runtime.setup(target=None, mirror=False, online=True)` | Install the environment; defaults to the configured storage directory |
| `runtime.migrate(target)` | Cancel tasks using the server, stop the server, and move storage |
| `runtime.clear_storage(runtime.root())` | Stop the server and permanently delete the installation folder. Use `example_job.clear_storage` for confirmation in the UI. |
| `runtime.clear_resource("models")` | Release a server resource |
| `runtime.preview_files()` | Preview job files available for cleanup |
| `runtime.clear_files(jobs, instance_id)` | Clear files selected from the preview |

These asynchronous methods return an `Operation` with `state`, `done`, `progress`, `text`, `result`, and `error`. Pass `on_done(operation)` to receive completion. Server controls and maintenance run independently of the business job list. Installation and migration progress appears in `draw_server_controls()`.
