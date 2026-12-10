# Panels and server controls

Combine the local `CountVertices` from [Getting started](getting-started.md) and `DoubleTwice` from [Writing tasks](operators.md) in one module with an `environment` configured. Keep both classes and replace the menu and registration code with this panel.

```python
class ExamplePanel(bpy.types.Panel):
    bl_idname = "EXAMPLE_JOB_PT_main"
    bl_label = "Example Job"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Example"

    def draw(self, context):
        layout = self.layout
        layout.operator(CountVertices.bl_idname)
        runtime.draw_server_controls(layout)
        layout.operator(DoubleTwice.bl_idname)
        runtime.draw_jobs(layout)


classes = (CountVertices, DoubleTwice, ExamplePanel)


def register():
    runtime.register()
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    runtime.unregister()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
```

Press **N** in the 3D Viewport and open **Example**. The local button remains available. `DoubleTwice.poll` checks `runtime.can_submit()` for server calls. After setup the first call starts the process on demand.

## Progress and status

Registration enables status bar progress. `draw_jobs(layout)` shows each task with its own cancel button. Local extensions can register only local classes and omit the server controls.

`runtime.state()` reports server state. Local tasks can run even when it returns `UNAVAILABLE`.

| State | Meaning |
| --- | --- |
| `UNAVAILABLE` | Server unconfigured or environment unavailable |
| `INSTALLING` / `MIGRATING` | Installing the environment or moving storage |
| `OFFLINE` / `STARTING` | Environment ready, process stopped or starting |
| `IDLE` / `PROCESSING` | Idle or handling tasks or maintenance |
| `STOPPING` / `ERROR` | Stopping or control error |

Use `draw_server_controls(layout, setup_operator=MySetup.bl_idname)` for a custom setup action. Built-in buttons use the runtime namespace. Add the following to `draw` for migration and cleanup. Clearing storage permanently deletes the entire server folder after confirmation.

```python
row = layout.row(align=True)
row.operator_context = "INVOKE_DEFAULT"
row.operator("example_job.migrate_storage")
row.operator("example_job.clear_storage")
```
