# Direct submission

`runtime.submit` creates a separate task for one server call and immediately returns a handle. This example uses `double` from [Getting started](getting-started.md) to print 6, 14 and 42.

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

Use `on_done` for completion in the interactive UI. Each task reports its own `progress` and `text`. Request cancellation of the first with `jobs[0].cancel()`. To share progress and cancellation across calls, sequence `yield from self.call(...)` in an [Operator](operators.md).

## Scripts and background mode

In standalone scripts and background Blender, `wait()` drives the task and returns a `JobResult` on success. Failure and cancellation raise `RuntimeError`. Calling `wait()` from the interactive UI or a runtime callback raises an error.

Place this script in the example extension root and use the installed server environment. Call `disable()` before leaving the script to shut down the service.

```python
from blendjob import JobRuntime

runtime = JobRuntime("example_job", environment={"python": "3.12"})
try:
    result = runtime.submit("double", {"value": 21}).wait()
    print(result.value)
finally:
    runtime.disable()
```
