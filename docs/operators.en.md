# Writing tasks

Inherit from the current runtime’s `runtime.JobOperator` before `bpy.types.Operator`. Read Blender properties directly from `self`. Implement `run(context)` as a generator and interleave local work with server calls as needed.

```python
class DoubleTwice(runtime.JobOperator, bpy.types.Operator):
    bl_idname = "example_job.double_twice"
    bl_label = "Double Twice"
    cancel_on_escape = True

    value: bpy.props.IntProperty(default=21)

    @classmethod
    def poll(cls, context):
        return runtime.can_submit()

    def run(self, context):
        value = self.value
        yield 0.0, "Reading input"
        first = yield from self.call("double", {"value": value})
        second = yield from self.call("double", {"value": first.value})
        return f"Result: {second.value}"
```

With the [quick start](getting-started.md) implementation of `double`, the default input produces 42 and then 84. Local tasks only need progress yields. Gate them on their own prerequisites.

| Inside `run` | Meaning |
| --- | --- |
| `yield fraction, message` | A number from 0 to 1 and a string message. |
| `result = yield from self.call(name, parameters)` | Resume with a `JobResult` on success. Parameters default to an empty dictionary. |
| `return` or fall through | Finish successfully. |
| `return "Done"` | Finish and report an informational message. |
| `raise ValueError("...")` | Fail and report an error. |

## Interaction and execution

Use `poll` for availability and `invoke` for confirmation, a properties dialog or interactive checks. Add this method to the class above to ask for confirmation.

```python
def invoke(self, context, event):
    if not bpy.data.is_saved:
        self.report({"WARNING"}, "Save the file first")
        return {"CANCELLED"}
    return context.window_manager.invoke_confirm(self, event)
```

To start immediately, return `self.execute(context)` from `invoke`. `EXEC_DEFAULT` skips `invoke`, so put mandatory checks in `poll` or `run`. Blender status sets belong in interaction methods. Return only a string or `None` from `run`. Overriding `execute`, `modal` or `cancel` raises `TypeError` at class definition time.

## Targets and resources

Capture selection and inputs before the first suspension. Users can switch objects, delete data or close a window while waiting. Recheck targets before applying results. Keep temporary files alive with a `with` block around the call. Release resources shared across methods in `cleanup(self)`. See [Cancellation and errors](errors.md).
