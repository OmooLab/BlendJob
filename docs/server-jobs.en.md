# Server functions

Create a `JobServer` in `server/__init__.py`. `@server.function` registers the Python function name. Start with a lowercase letter and use lowercase letters, digits and single underscores between words. Names must be unique. Maintenance operation names are reserved.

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

Use this method in a Blender Operator.

```python
def run(self, context):
    result = yield from self.call("write_squares", {"count": 10000})
    bpy.data.texts.load(str(result.file("table")))
    return f"Loaded {result.value['count']} rows"
```

Pass a JSON-serializable dictionary and return JSON data. Send paths as strings and access Blender data on the main thread. The entry point and its imports must load independently in the server process. Declare dependencies in the [environment](environment.md).

## Files and context

- `context.directory` is the working directory for this call. `result.file("table")` looks up a relative path in the returned dictionary, checks that the file exists inside the directory and returns a `Path`.
- `context.root` is the persistent storage root. Working files become eligible for cleanup when the task ends. Copy lasting outputs to their destination within the task.
- `context.job_id` and `context.function` identify this call. `context.log(...)` writes to its `job.log`.
- `context.progress(...)` publishes progress. Call `context.check_cancelled()` periodically in long loops to make cancellation responsive.
- `context.resource(name)` retrieves a [shared resource](resources.md).
