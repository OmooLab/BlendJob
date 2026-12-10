# 直接提交任务

`runtime.submit` 为单次后台调用创建独立任务并立即返回句柄。下面的例子使用[快速开始](getting-started.md)里的 `double`，分别打印 6、14 和 42。

```python
def show_result(job):
    if job.state == "succeeded":
        print(job.result.value)
    elif job.state == "failed":
        print(job.error)
    else:
        print("Cancelled")


jobs = [runtime.submit("double", {"value": n}, on_done=show_result)
        for n in (3, 7, 21)]
```

交互界面中通过 `on_done` 接收终态。每个任务独立报告 `progress` 和 `text`。用 `jobs[0].cancel()` 请求取消第一项。需要让多次调用共用一个进度条和取消按钮时，在 [Operator](operators.md) 里连续使用 `yield from self.call(...)`。

## 脚本与后台模式

独立脚本或 Blender 后台模式中可调用 `wait()` 驱动任务，成功时返回 `JobResult`，失败或取消时抛出 `RuntimeError`。交互界面和 Runtime 回调中调用 `wait()` 会报错。

以下脚本放在示例扩展的根目录，使用已安装的服务器环境。脚本退出前调用 `disable()` 关闭服务。

```python
from blendjob import JobRuntime

runtime = JobRuntime("example_job", environment={"python": "3.12"})
try:
    result = runtime.submit("double", {"value": 21}).wait()
    print(result.value)
finally:
    runtime.disable()
```
