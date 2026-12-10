# API reference

The package exports `JobRuntime`, `JobServer` and `JobResult`. Get the bound `runtime.JobOperator` from a runtime instance. BlendJob supplies the server context and returns task handles.

## Blender

| Entry point | Usage |
| --- | --- |
| [`JobRuntime(namespace, ...)`](runtime.md) | Create a local runtime. Optional settings include `environment`, `server`, `root`, `post_setup` and `config`. |
| [`runtime.register()` / `unregister()`](interface.md) | Register and unregister task support. |
| [`runtime.JobOperator`](operators.md) | Implement `run(context)`. Optionally add `poll`, `invoke` and `cleanup`. |
| [`runtime.draw_jobs(layout)` / `draw_server_controls(layout)`](interface.md) | Draw task rows and server controls. |
| [`runtime.state()` / `is_ready()` / `can_submit()`](interface.md) | Read server state, environment readiness and call availability. |
| [`runtime.submit(name, parameters=None, *, on_done=None)`](submission.md) | Return a task handle with `cancel()` and script-only `wait()`. |
| [`runtime.disable()`](submission.md) | Shut down a standalone script’s service. |

## Server calls

| Entry point | Usage |
| --- | --- |
| [`JobServer(name)` / `@server.function`](server-jobs.md) | Create a server and expose `function(context, parameters)` by name. |
| [`yield from self.call(name, parameters=None)`](operators.md) | Suspend the task and resume with a `JobResult` on success. |
| [`JobResult`](server-jobs.md) | `value`, `job_id`, `directory` and `file(name)`. |
| [`@server.resource(name)`](resources.md) | `context.resource(name)` reads the instance. `runtime.resource(name)` reads its snapshot. |
| [Environment and storage](environment.md) · [Maintenance](runtime.md) | Setup, process control, migration, cleanup and logging. |
