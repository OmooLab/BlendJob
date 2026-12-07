# 直接提交任务

如果一次点击要计算多个数字，可以在根目录 `__init__.py` 中添加以下函数。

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

在已有按钮的 `execute()` 中调用 `double_batch()`。也可以把下面的类加在 `register()` 前，再按[侧栏示例](interface.md)注册并绘制它。

```python
class DoubleBatch(bpy.types.Operator):
    bl_idname = "example_job.double_batch"
    bl_label = "Double Batch"

    def execute(self, context):
        double_batch()
        return {"FINISHED"}
```

点击 **Double Batch**，控制台依次打印 6、14、42。按钮执行结束时任务可能还在排队。每个任务结束后，BlendJob 会单独调用一次 `show_result`。

## 多任务

每次调用独立保存参数、进度、结果回调和清理。`request()` 捕获目标并准备独立输入文件；服务器 FIFO 执行，成功结果按提交顺序应用。关闭侧边栏不影响任务运行。

用 `runtime.draw_jobs(layout)` 绘制任务列表，每行只有带译文的进度条和取消按钮。排队时显示「等待中」，任务结束后移除该行。业务按钮用 `runtime.can_submit()`，处理中仍可继续提交。

注册 Runtime 后，状态栏自动显示第一个正在运行的任务，结束后切换到下一个；没有运行任务时隐藏。`runtime.draw_jobs(layout)` 可在任意布局绘制完整列表，开发者自行选择位置。两处共用进度、翻译与单任务取消。

## 后台脚本等待结果

独立脚本或 Blender 后台模式可以用 `wait()` 等待。失败或取消时会抛出 `RuntimeError`。交互界面使用上面的回调。

```python
try:
    result = runtime.submit("double", {"value": 21}).wait()
    print(result.value["value"])
except RuntimeError as error:
    print(error)
```
