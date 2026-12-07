# Submit jobs directly

To calculate several values in one action, add these functions to the root `__init__.py`.

```python
def show_result(job):
    if job.state == "succeeded":
        print(job.result.value["value"])
    elif job.state == "failed":
        print(job.error)


def double_batch():
    for value in (3, 7, 21):
        runtime.submit("double", {"value": value}, on_done=show_result)
```

Call `double_batch()` in an existing operator’s `execute()`. Or add this class before `register()` and [register and draw it](interface.md) alongside the original button.

```python
class DoubleBatch(bpy.types.Operator):
    bl_idname = "example_job.double_batch"
    bl_label = "Double Batch"

    def execute(self, context):
        double_batch()
        return {"FINISHED"}
```

Click **Double Batch**. The console prints 6, 14 and 42 in order. Jobs can still be queued when the operator returns. BlendJob calls `show_result` once for each completed job.

## Multiple jobs

Each invocation owns its parameters, progress, result callback, and cleanup. Capture the target and independent input files in `request()`. The server executes jobs FIFO and applies successful results in submission order. Closing the sidebar does not stop processing.

Draw the list with `runtime.draw_jobs(layout)`. Each row contains only a progress bar with translated text and a cancel button. Queued jobs show “Job queued”; finished jobs leave the list. Use `runtime.can_submit()` for job buttons so more jobs can be added while processing.

Registering the Runtime automatically shows the first running job in the status bar, switching to the next when it finishes and hiding when none is running. Use `runtime.draw_jobs(layout)` to place the complete list in any layout. Both displays share progress, translations, and per-job cancellation.

## Wait in a background script

In a standalone script or background Blender session, `wait()` raises `RuntimeError` on failure or cancellation. Use the callback above in interactive Blender.

```python
try:
    result = runtime.submit("double", {"value": 21}).wait()
    print(result.value["value"])
except RuntimeError as error:
    print(error)
```
