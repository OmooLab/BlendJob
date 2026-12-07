# Error Handling

## Default error reporting

In the handler in `server/__init__.py`, add a check for negative numbers.

```python
@server.job("double")
def double(context, parameters):
    value = parameters["value"]
    if value < 0:
        raise ValueError("Value must be zero or greater")
    return {"value": value * 2}
```

In the root `__init__.py`, replace the entire `DoubleValue` class with this one. Calling `submit()` directly lets you see the default failure popup.

```python
class DoubleValue(bpy.types.Operator):
    bl_idname = "example_job.double_value"
    bl_label = "Double Value"

    def execute(self, context):
        runtime.submit("double", {"value": -1})
        return {"FINISHED"}
```

Reload the extension and click **Double Value**. The **Job failed** popup reads **Value must be zero or greater**. The original quickstart’s `JobOperator` reports errors through `self.report()`.

## Custom error callbacks

Pass `on_done` to take over reporting. Replace only the `runtime.submit(...)` line inside `execute()` with this block. Keep the final `return` and reload the extension. Click again to print the error in the console.

```python
def on_done(job):
    if job.state == "failed":
        print(job.error)
    elif job.state == "succeeded":
        print(job.result.value["value"])


runtime.submit("double", {"value": -1}, on_done=on_done)
```

Server setup returns an `Operation`. Its callback reads the same `state` and `error` fields. Run this example when the environment needs installation.

```python
def on_setup_done(operation):
    if operation.state == "failed":
        print(operation.error)


runtime.setup(on_done=on_setup_done)
```

## Catch a submission error

An invalid job name raises immediately, before a job is created.

```python
try:
    runtime.submit("double value", {"value": 21})
except ValueError as error:
    print(error)
```

For setup failures, open `install.log` in the storage folder. For job failures, find the job ID in `server.log` and open `jobs/<job-id>/job.log` for the traceback.
