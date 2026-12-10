# 共享服务器资源

在[后台入口](server-jobs.md)用 `@server.resource(name)` 注册工厂。服务器绑定存储目录后创建实例。同一进程的多次调用可以共享模型、解码器或缓存。

```python
class SquareCache:
    def __init__(self):
        self.values = {}

    def snapshot(self):
        return {"size": len(self.values)}

    def clear(self):
        self.values.clear()


@server.resource("squares")
def create_cache(server):
    return SquareCache()


@server.function
def square(context, parameters):
    cache = context.resource("squares")
    number = parameters["value"]
    if number not in cache.values:
        cache.values[number] = number * number
    return cache.values[number]
```

## 状态与释放

`snapshot()` 返回便于传输的小型 JSON 数据。Blender 端读取最近的快照，首次同步前用默认值。

```python
size = runtime.resource("squares").get("size", 0)
```

服务器空闲时，`runtime.clear_resource("squares")` 请求调用 `clear()`。可用它释放内存并保留磁盘缓存。服务器关闭时等待活动函数结束，再按注册的逆序调用各资源可选的 `close()`，适合释放文件句柄和线程池。
