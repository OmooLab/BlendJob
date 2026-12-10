# Getting started

Start by counting vertices in selected meshes inside Blender. Then optionally send the total to a server function. The local example needs only the BlendJob wheel bundled with the extension.

## 1. Prepare the extension

Create `wheels/` inside `example_job/` and copy in a BlendJob wheel matching this API. For a development build, run `uv build --wheel` in the BlendJob repository and copy the wheel from `dist/`. See [Environment and storage](environment.md) for published releases.

Create `blender_manifest.toml` and substitute the actual wheel filename on the last line.

```toml
schema_version = "1.0.0"
id = "example_job"
version = "1.0.0"
name = "Example Job"
tagline = "Count vertices in selected meshes"
maintainer = "Example"
type = "add-on"
blender_version_min = "4.2.0"
license = ["SPDX:GPL-3.0-or-later"]
wheels = ["./wheels/blendjob-<version>-py3-none-any.whl"]
```

## 2. Run on the main thread

Create `__init__.py` in the extension root. Each mesh produces one progress update.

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


def draw_menu(self, context):
    self.layout.operator(CountVertices.bl_idname)


def register():
    runtime.register()
    bpy.utils.register_class(CountVertices)
    bpy.types.VIEW3D_MT_object.append(draw_menu)


def unregister():
    bpy.types.VIEW3D_MT_object.remove(draw_menu)
    runtime.unregister()
    bpy.utils.unregister_class(CountVertices)
```

Place `__init__.py`, `blender_manifest.toml` and `wheels/` at the root of a ZIP. Install it from disk in Blender Preferences and enable it. Select the default cube and choose **Object → Count Vertices** in Object Mode. Expect `Vertices: 8`. Objects sharing mesh data are counted separately.

## 3. Optionally add a server call to the same task

Add `server/__init__.py` to the extension. Doubling a number illustrates the round trip.

```python
from blendjob import JobServer

server = JobServer("Example")


@server.function
def double(context, parameters):
    return parameters["value"] * 2
```

Replace the `runtime` assignment and `draw_menu` in the root `__init__.py`. Keep the class and registration functions.

```python
runtime = JobRuntime("example_job", environment={"python": "3.12"})


def draw_menu(self, context):
    runtime.draw_server_controls(self.layout)
    row = self.layout.row()
    row.enabled = runtime.can_submit()
    row.operator(CountVertices.bl_idname)
```

Replace the final `return` in `run` with these two lines at the same indentation.

```python
result = yield from self.call("double", {"value": total})
return f"Double: {result.value}"
```

Include `server/` in the ZIP and reinstall. Allow online access in Blender and choose **Set Up Server** in the Object menu. Once installed, run the same button on the default cube and expect `Double: 16`. See [Panels](interface.md) for offering local and mixed tasks side by side.
