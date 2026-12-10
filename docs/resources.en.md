# Shared server resources

Register a factory with `@server.resource(name)` in the [server entry point](server-jobs.md). The server creates the instance once storage is bound. Calls in the same process can share models, decoders or caches.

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

## Status and cleanup

Return a small JSON payload from `snapshot()`. Blender reads the latest cached snapshot. Supply a default until the first update arrives.

```python
size = runtime.resource("squares").get("size", 0)
```

When the server is idle, `runtime.clear_resource("squares")` requests `clear()`. Use it to release memory while keeping disk caches. On shutdown the server waits for active work, then calls optional `close()` methods in reverse registration order to release handles and thread pools.
