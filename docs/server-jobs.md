# 后台函数

在 `server/__init__.py` 里创建 `JobServer`。`@server.function` 直接使用函数名。名称以小写字母开头，由小写字母、数字和分隔单词的单个下划线组成。每个函数名唯一，维护操作名由框架保留。

```python
from blendjob import JobServer

server = JobServer("Example")


@server.function
def write_squares(context, parameters):
    count = parameters["count"]
    if count <= 0:
        raise ValueError("Count must be positive")
    output = context.directory / "squares.txt"
    with output.open("w", encoding="utf-8") as stream:
        for index in range(count):
            if index % 1000 == 0:
                context.check_cancelled()
                context.progress(index / count, "Writing squares")
            print(index * index, file=stream)
    context.log(f"Wrote {count} lines")
    return {"table": output.name, "count": count}
```

在 Blender 端的 Operator 中使用以下方法。

```python
def run(self, context):
    result = yield from self.call("write_squares", {"count": 10000})
    bpy.data.texts.load(str(result.file("table")))
    return f"Loaded {result.value['count']} rows"
```

`parameters` 是 JSON 可序列化的字典，返回值也是 JSON 数据。路径用字符串，Blender 数据在主线程读写。后台入口在独立进程中加载，依赖放入 [Environment](environment.md)，入口及其导入模块应能独立加载。

## 文件与上下文

- `context.directory` 是本次调用的工作目录。`result.file("table")` 从返回字典取相对路径，检查文件存在且位于该目录内，返回 `Path`。
- `context.root` 是持久存储目录。任务结束后工作目录可被清理，需长期保留的输出应在任务内复制到目标位置。
- `context.job_id` 和 `context.function` 标识当前调用。`context.log(...)` 写入本次调用的 `job.log`。
- `context.progress(...)` 发布进度。长循环应定期调用 `context.check_cancelled()`，让取消请求及时生效。
- `context.resource(name)` 获取[共享资源](resources.md)。
