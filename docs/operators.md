# Operator 参数与返回值

`JobOperator` 默认把 Operator 属性作为任务参数发送给服务器。任务成功后，`response()` 在 Blender 主线程读取返回值。

## 在对话框中编辑参数

快速开始中的 `value` 默认值为 21。在根目录的 `__init__.py` 中，给 `DoubleValue` 加上下面两个方法，点击按钮时就能输入数字。

```python
def invoke(self, context, event):
    return context.window_manager.invoke_props_dialog(self)


def draw(self, context):
    self.layout.prop(self, "value")
```

在 `draw_menu()` 的 `if runtime.can_submit():` 分支内，绘制按钮前设置调用方式。

```python
self.layout.operator_context = "INVOKE_DEFAULT"
self.layout.operator(DoubleValue.bl_idname)
```

重新加载扩展，打开 **物体 → Double Value**，输入 7 并确认。看到 `Result: 14` 就说明参数和结果都传对了。

## 参数传递与结果读取

1. `value` 是 Operator 的属性。默认的 `request()` 把它变成 `{"value": 7}`。
2. `job_type = "double"` 对应服务器的 `@server.job("double")`。函数返回 `{"value": 14}`。
3. Blender 在主线程调用 `response()`。其中 `result.value` 是整个字典，`result.value["value"]` 才是数字 14。

## 自定义 request()

如果想计算当前帧的两倍，在原来的 `DoubleValue` 中用这个方法替换 `value` 属性。

```python
def request(self, context):
    return {"value": context.scene.frame_current}
```

跳到第 30 帧再点击按钮，会得到 60。把 Blender 数据转成数字、字符串或列表后再发给服务器。

## 处理文件

如果[服务器返回文件](server-jobs.md)，例如 `{"image": "resized.png"}`，用返回字典的键找到本次任务的文件。

```python
def response(self, context, result):
    image = bpy.data.images.load(str(result.file("image")))
    return f"Loaded {image.name}"
```

## 清理临时输入文件

`cleanup()` 在成功、失败和取消后执行，适合删除 Operator 为这次调用创建的临时文件：

```python
def cleanup(self):
    path = getattr(self, "_temporary_input", None)
    if path is not None:
        path.unlink(missing_ok=True)
```

只把本次 `request()` 创建的临时文件路径存入 `self._temporary_input`。
