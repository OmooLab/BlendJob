# 错误处理

## 默认错误提示

把快速开始里 `server/__init__.py` 的 `double` 改成下面这样，传入负数时抛出异常。

```python
@server.job("double")
def double(context, parameters):
    value = parameters["value"]
    if value < 0:
        raise ValueError("数值必须大于或等于 0")
    return {"value": value * 2}
```

在根目录的 `__init__.py` 中，把整个 `DoubleValue` 类换成下面这段。这里直接调用 `submit()`，这样就能看到默认的失败弹窗。

```python
class DoubleValue(bpy.types.Operator):
    bl_idname = "example_job.double_value"
    bl_label = "Double Value"

    def execute(self, context):
        runtime.submit("double", {"value": -1})
        return {"FINISHED"}
```

重新加载扩展，点 **Double Value**。弹窗标题是「任务失败」，内容是「数值必须大于或等于 0」。快速开始原来的 `JobOperator` 则会通过 `self.report()` 显示错误。

## 自定义错误回调

传入 `on_done` 后，由回调负责提示。把上面 `execute()` 里的 `runtime.submit(...)` 一行换成下面这段，保留最后的 `return`，重新加载后再点按钮。错误会打印到控制台。

```python
def on_done(job):
    if job.state == "failed":
        print(job.error)
    elif job.state == "succeeded":
        print(job.result.value["value"])


runtime.submit("double", {"value": -1}, on_done=on_done)
```

安装服务器时，回调收到的是 `Operation`，同样通过 `state` 和 `error` 读取失败原因。下面的例子在尚未安装环境时运行。

```python
def on_setup_done(operation):
    if operation.state == "failed":
        print(operation.error)


runtime.setup(on_done=on_setup_done)
```

## 捕获提交时的错误

任务名里有空格，`submit()` 会当场抛出异常。此时任务还没创建。

```python
try:
    runtime.submit("double value", {"value": 21})
except ValueError as error:
    print(error)
```

安装失败先看存储目录的 `install.log`。任务失败时，从 `server.log` 找到任务 ID，再打开 `jobs/<任务 ID>/job.log` 查看完整调用栈。
