# Getting started

Build an extension with one button. Click **Double Value** to send 21 to the server and display 42 in Blender.

## 1. Bundle BlendJob

Create `example_job/` and run this command inside it. It downloads one wheel into `wheels/`.

```bash
python -m pip download blendjob --no-deps --only-binary=:all: -d wheels
```

Create `blender_manifest.toml`. Replace the filename on the last line with the one you downloaded.

```toml
schema_version = "1.0.0"
id = "example_job"
version = "1.0.0"
name = "Example Job"
tagline = "Double a number on a local server"
maintainer = "Example"
type = "add-on"
blender_version_min = "4.2.0"
license = ["SPDX:GPL-3.0-or-later"]
wheels = ["./wheels/blendjob-<version>-py3-none-any.whl"]
```

[Download the wheel and configure dependencies](environment.md)

## 2. Write the calculation

Create `server/__init__.py`. The `double` function returns twice the number it receives.

```python
from blendjob import JobServer

server = JobServer("Example")


@server.job("double")
def double(context, parameters):
    return {"value": parameters["value"] * 2}
```

[Register handlers, report progress and return results](server-jobs.md)

## 3. Add a button to Blender

Create `__init__.py` at the extension root. The operator’s `job_type` matches the name `double` above, so a click sends `value` to that function.

```python
import bpy
from blendjob import JobRuntime

runtime = JobRuntime("example_job", environment={"python": "3.12"})


class DoubleValue(runtime.JobOperator, bpy.types.Operator):
    bl_idname = "example_job.double_value"
    bl_label = "Double Value"
    job_type = "double"

    value: bpy.props.IntProperty(default=21)

    def response(self, context, result):
        return f"Result: {result.value['value']}"


def draw_menu(self, context):
    if runtime.can_submit():
        self.layout.operator(DoubleValue.bl_idname)
    else:
        runtime.draw_server_controls(self.layout)


def register():
    runtime.register()
    bpy.utils.register_class(DoubleValue)
    bpy.types.VIEW3D_MT_object.append(draw_menu)


def unregister():
    bpy.types.VIEW3D_MT_object.remove(draw_menu)
    bpy.utils.unregister_class(DoubleValue)
    runtime.unregister()
```

[Configure the runtime](runtime.md) | [Pass arguments and handle results](operators.md) | [Menus and registration](interface.md)

## 4. Run

Zip `blender_manifest.toml`, `__init__.py`, `server/` and `wheels/` together. In Blender Preferences, choose **Install from Disk**, select the ZIP, enable the extension and allow online access.

 In Object Mode in the 3D Viewport, choose **Object → Set Up Server**. After setup, choose **Object → Double Value**. Blender reports `Result: 42`.

[Submit jobs directly](submission.md) | [Error Handling](errors.md)
