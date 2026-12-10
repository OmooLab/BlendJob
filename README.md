# BlendJob

[中文文档](https://docs.omoolab.xyz/blendjob/latest/) · [English documentation](https://docs.omoolab.xyz/blendjob/latest/en/)

BlendJob gives Blender extensions a single generator for local work and optional server calls. It manages progress, cancellation and cleanup. Local tasks run on Blender’s main thread using the bundled, dependency-free BlendJob wheel.

## Local task

```python
import bpy
from blendjob import JobRuntime

runtime = JobRuntime("example_job")


class CountVertices(runtime.JobOperator, bpy.types.Operator):
    bl_idname = "example_job.count_vertices"
    bl_label = "Count Vertices"

    def run(self, context):
        meshes = [obj.data for obj in context.selected_objects if obj.type == "MESH"]
        total = 0
        for index, mesh in enumerate(meshes, 1):
            total += len(mesh.vertices)
            yield index / len(meshes), mesh.name
        return f"Vertices: {total}"
```

Call `runtime.register()` and register your Operator with Blender. Keep each local step short so Blender can process events between yields. See [Getting started](docs/getting-started.en.md) for a complete extension with a menu and registration code.

## Add a server step

For libraries that need a separate Python environment, configure `runtime = JobRuntime("example_job", environment={"python": "3.12"})` before defining the Operator. Create `server/__init__.py` next to the extension entry point.

```python
from blendjob import JobServer

server = JobServer("Example")


@server.function
def double(context, parameters):
    return parameters["value"] * 2
```

Replace the final return in `run` with these two lines. BlendJob suspends the same task until the server returns and then resumes it on Blender’s main thread.

```python
result = yield from self.call("double", {"value": total})
return f"Double: {result.value}"
```

Use [server controls](docs/interface.en.md) to expose setup and gate server actions with `runtime.can_submit()`. Local tools remain available before setup.

## Installation

Install BlendJob in a regular Python project with pip or uv:

```bash
python -m pip install blendjob
```

```bash
uv add blendjob
```

For a Blender extension, bundle the BlendJob wheel in `wheels/` and declare it in `blender_manifest.toml`:

```toml
wheels = ["./wheels/blendjob-<version>-py3-none-any.whl"]
```

Supported runtime targets are Python 3.10+, Windows x64, macOS arm64, and Linux x64.

## Documentation

- [Getting Started](https://docs.omoolab.xyz/blendjob/latest/en/getting-started/)
- [How BlendJob Works](https://docs.omoolab.xyz/blendjob/latest/en/how-it-works/)
- [Configure the runtime](https://docs.omoolab.xyz/blendjob/latest/en/runtime/)
- [Writing tasks](https://docs.omoolab.xyz/blendjob/latest/en/operators/)
- [Server functions](https://docs.omoolab.xyz/blendjob/latest/en/server-jobs/)
- [AI Workflows](https://docs.omoolab.xyz/blendjob/latest/en/ai-workflows/)
- [API Reference](https://docs.omoolab.xyz/blendjob/latest/en/api/)

## Development

```bash
uv sync
uv run pytest
uv build
uv run mkdocs build --strict
```

Versioned documentation uses Mike:

```bash
uv run mike deploy --update-aliases 0.1 latest
uv run mike set-default latest
```

## License

BlendJob is available under the [MIT License](https://github.com/OmooLab/BlendJob/blob/main/LICENSE).
