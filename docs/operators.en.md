# Operator Parameters and Return Values

By default, `JobOperator` sends operator properties as job parameters. On success, `response()` receives the result on Blender’s main thread.

## Edit parameters in a dialog

The quickstart sets `value` to 21. Add these methods to `DoubleValue` in the root `__init__.py` to ask for a number on each click.

```python
def invoke(self, context, event):
    return context.window_manager.invoke_props_dialog(self)


def draw(self, context):
    self.layout.prop(self, "value")
```

In the `if runtime.can_submit():` branch of `draw_menu()`, set the invocation mode before drawing the button.

```python
self.layout.operator_context = "INVOKE_DEFAULT"
self.layout.operator(DoubleValue.bl_idname)
```

Reload the extension, choose **Object → Double Value**, enter 7 and confirm. Blender should report `Result: 14`.

## Passing arguments and reading results

1. The default `request()` reads the operator property and sends `{"value": 7}`.
2. The operator’s `job_type = "double"` selects `@server.job("double")`, which returns `{"value": 14}`.
3. Blender calls `response()` on the main thread. `result.value` is the whole dictionary. `result.value["value"]` is the number 14.

## Custom request()

Start with the original `DoubleValue` and replace its `value` property with this method.

```python
def request(self, context):
    return {"value": context.scene.frame_current}
```

Go to frame 30 and click the button to get 60. Convert Blender data to numbers, strings or lists before submission.

## Work with files

If the [server returns a file](server-jobs.md) such as `{"image": "resized.png"}`, use the dictionary key to locate it in the job directory.

```python
def response(self, context, result):
    image = bpy.data.images.load(str(result.file("image")))
    return f"Loaded {image.name}"
```

## Clean up invocation resources

`cleanup()` runs after success, failure, and cancellation. Use it for temporary files created by this Operator invocation:

```python
def cleanup(self):
    path = getattr(self, "_temporary_input", None)
    if path is not None:
        path.unlink(missing_ok=True)
```

Set `self._temporary_input` only for a temporary file created by this invocation’s `request()`.
