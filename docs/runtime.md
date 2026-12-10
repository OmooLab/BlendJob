# 配置 Runtime

在扩展根目录的 `__init__.py` 中创建一个 Runtime，供所有 Operator 共用。

```python
from blendjob import JobRuntime

runtime = JobRuntime("example_job")
```

命名空间使用小写 ASCII 标识符，决定内置 Operator 的前缀，如 `example_job.cancel_job`。这个配置使用 Blender 自带的 Python 运行本地任务。需要后台调用时再加 `environment`，服务器默认存储目录为用户主目录下的 `.example_job`。

## 状态栏进度条宽度

如果任务名称较长，进度文字显示不全，可以在创建 `JobRuntime` 时通过 `config` 把进度条加宽。将[快速开始](getting-started.md)中创建 `runtime` 的那一行替换为下面的代码。

```python
runtime = JobRuntime(
    "example_job",
    config={"progress_width": 24, "progress_cursor": False},
)
```

`progress_width` 默认是 `15`，单位为 Blender 界面单位（`ui_units_x`），可以填大于零的有限数值，包括小数。

`progress_cursor` 默认为 `True`，设为 `False` 可保留普通光标。侧栏中 `runtime.draw_jobs(layout)` 的宽度由面板布局决定。

## 定位服务器入口

默认入口是创建 Runtime 的 Python 文件旁的 `server/__init__.py:server`。冒号左边是文件路径，右边是文件中创建的 `JobServer` 对象名。将 Runtime 移入子目录后，按新位置指定相对路径。

例如在 `ui/runtime.py` 里连接扩展根目录下的 `server/`，并在安装成功后执行一次计算。

```python
def after_setup(runtime):
    runtime.submit("double", {"value": 21})


runtime = JobRuntime(
    "example_job",
    server="../server/__init__.py:server",
    environment={"python": "3.12"},
    post_setup=after_setup,
)
```

入口在创建 Runtime 时解析。路径无效时先检查调用文件所在目录。安装成功后，`post_setup` 在主线程运行，提交的任务按[普通 Job](submission.md)处理。

## 管理服务器

设置和迁移使用 [Environment 与存储](environment.md) 中的目录配置。下表中的方法都返回 `Operation`。

| 方法 | 用途 |
| --- | --- |
| `runtime.start()` | 启动服务器 |
| `runtime.stop()` | 取消使用服务器的任务并停止服务器 |
| `runtime.restart()` | 取消使用服务器的任务并重启服务器 |
| `runtime.setup(target=None, mirror=False, online=True)` | 安装环境，默认使用配置的存储目录 |
| `runtime.migrate(target)` | 取消使用服务器的任务、停止服务器并迁移目录 |
| `runtime.clear_storage(runtime.root())` | 停止服务器并永久删除整个安装目录。界面中优先用带确认框的 `example_job.clear_storage` |
| `runtime.clear_resource("models")` | 释放服务器资源 |
| `runtime.preview_files()` | 预览可清理的任务文件 |
| `runtime.clear_files(jobs, instance_id)` | 清理预览中选定的任务文件 |

这些方法异步执行，返回包含 `state`、`done`、`progress`、`text`、`result`、`error` 的 `Operation`。需要完成通知时传入 `on_done(operation)`。服务器控制和维护独立于业务任务列表，安装和迁移进度由 `draw_server_controls()` 显示。
