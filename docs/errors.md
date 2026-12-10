# 取消与错误处理

## Operator

用户可以点击任务行的 ×，或在启用 `cancel_on_escape = True` 后按 Esc。BlendJob 在本地步骤间处理取消，后台函数在 `context.check_cancelled()` 处响应。已写入的 Blender 数据需要由扩展决定是否还原。

本地抛出异常或后台调用失败时，BlendJob 结束任务并通过 Operator 报错。后台失败会关闭生成器，只有成功时才会执行调用后的普通语句。将必需的清理放入 `finally`、`with` 或 `cleanup(self)`。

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

任务成功、失败或取消后，`cleanup(self)` 都会执行一次。初始化尚未完成也可能失败，清理时检查资源是否已经创建。

## 直接提交与维护操作

名称、参数或运行状态无效时，`runtime.submit(...)` 会立即抛出异常。已接收任务的失败由 `on_done(job)` 处理，未提供回调时由 BlendJob 提示。安装等操作的回调接收 `operation`，同样读取 `state` 和 `error`。

```python
def on_done(job):
    if job.state == "failed":
        print(job.error)


try:
    runtime.submit("double", {"value": 21}, on_done=on_done)
except (TypeError, ValueError, RuntimeError) as error:
    print(error)
```

安装失败查看 `install.log`，启动问题查看 `server.log`。用其中的调用 ID 定位 `jobs/<job-id>/job.log` 中的完整调用栈。详见[存储目录](environment.md)。
