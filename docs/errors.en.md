# Cancellation and errors

## Operators

Users can click × in a task row or press Esc when `cancel_on_escape = True`. BlendJob processes cancellation between local steps. Server functions respond at `context.check_cancelled()`. The extension decides how to restore any Blender data already changed.

A local exception or failed server call ends the task and reports an Operator error. A failed call closes the generator. Ordinary statements after the call run only on success. Use `finally`, `with` or `cleanup(self)` for required cleanup.

```python
def run(self, context):
    scene = context.scene
    original = scene.frame_current
    try:
        for index in range(10):
            scene.frame_set(original + index)
            yield (index + 1) / 10, "Inspecting frames"
    finally:
        scene.frame_set(original)
```

BlendJob calls `cleanup(self)` once on success, failure or cancellation. Check whether each resource was acquired in case initialization failed.

## Direct submission and maintenance

Invalid names, parameters or runtime state can raise immediately in `runtime.submit(...)`. Once accepted, failures go to `on_done(job)` or BlendJob’s default notification. Setup and maintenance callbacks receive an `operation` with `state` and `error`.

```python
def on_done(job):
    if job.state == "failed":
        print(job.error)


try:
    runtime.submit("double", {"value": 21}, on_done=on_done)
except (TypeError, ValueError, RuntimeError) as error:
    print(error)
```

Check `install.log` for setup errors and `server.log` for startup issues. Use the call ID to find the traceback in `jobs/<job-id>/job.log`. See [Storage](environment.md).
