# Panels and Server Controls

In the quickstart’s root `__init__.py`, keep everything through `DoubleValue`. Replace `def draw_menu` and everything below it with this code.

```python
class ExamplePanel(bpy.types.Panel):
    bl_idname = "EXAMPLE_JOB_PT_main"
    bl_label = "Example Job"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Example"

    def draw(self, context):
        layout = self.layout
        runtime.draw_server_controls(layout)
        runtime.draw_jobs(layout)
        row = layout.row()
        row.enabled = runtime.can_submit()
        row.operator(DoubleValue.bl_idname)


def register():
    runtime.register()
    bpy.utils.register_class(DoubleValue)
    bpy.utils.register_class(ExamplePanel)


def unregister():
    bpy.utils.unregister_class(ExamplePanel)
    bpy.utils.unregister_class(DoubleValue)
    runtime.unregister()
```

Reload the extension, press **N** in the 3D Viewport and open **Example**. On first use, click **Set Up Server**. Once setup completes, **Double Value** becomes available.

## Registration and unregistration

`runtime.register()` installs the server controls, translations and status bar. The extension registers its own operator and panel. Remove the panel first, then its operator, then unregister the runtime.

## Job progress

Once the runtime is registered, Blender’s status bar automatically displays progress for the running job or a maintenance operation such as setup or migration. Set `config={"progress_width": 24}` when [configuring the runtime](runtime.md) to adjust its width.

`draw_jobs()` draws one row per job. Doubling a number usually finishes instantly. Use the [progress and cancellation example](server-jobs.md), then click twice to see queueing and cancellation.

## State and default controls

`runtime.state()` returns one state string:

| State | Meaning |
| --- | --- |
| `UNAVAILABLE` | The environment needs installation or repair |
| `INSTALLING` | Installing or validating the environment |
| `MIGRATING` | Moving the storage directory |
| `OFFLINE` | The environment is ready and the server is stopped |
| `STARTING` | Starting the server |
| `IDLE` | The server is idle and can run jobs |
| `PROCESSING` | Executing a job; completion releases the state |
| `STOPPING` | Stop requested; waiting for confirmation |
| `ERROR` | Server startup or operation failed |

Installation and migration take priority. Ordinary operation first checks environment availability, then startup, shutdown, or error states; other active jobs appear as `PROCESSING`. Reading state uses local environment checks and the automatically polled server snapshot.

Common checks derive from `state()`:

| Method | Meaning |
| --- | --- |
| `can_submit()` | Whether a business job can be submitted; the server starts as needed and accepts more jobs while processing |

Use `state() == "UNAVAILABLE"` for setup and `state() == "IDLE"` for resource unloading. A failed job normally returns to `IDLE`; `ERROR` describes server control failures.

## Add maintenance buttons

Add these lines to the panel’s `draw()`. Clear Folder asks for confirmation before deleting the entire server directory.

```python
row = layout.row(align=True)
row.operator_context = "INVOKE_DEFAULT"
row.operator("example_job.migrate_storage")
row.operator("example_job.clear_storage")
```

For a custom setup dialog, pass your operator ID with `runtime.draw_server_controls(layout, setup_operator=MySetup.bl_idname)`.

## Built-in operators

| Action | `bl_idname` |
| --- | --- |
| Set up the environment | `example_job.setup_server` |
| Move Folder | `example_job.migrate_storage` |
| Clear Folder | `example_job.clear_storage` |
| Cancel the active job | `example_job.cancel_job` |
| Start the Server | `example_job.start_server` |
| Stop the Server | `example_job.stop_server` |
| Restart the Server | `example_job.restart_server` |
| Open the Server log | `example_job.open_server_log` |

Stop, restart, and migration cancel all jobs and wait for terminal states and cleanup before proceeding. Each row’s × cancels only that job. Its row and input files remain until cancellation is acknowledged.
