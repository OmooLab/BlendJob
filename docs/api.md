# API 速查

包入口导出 `JobRuntime`、`JobServer`、`JobResult`。通过实例取得绑定的 `runtime.JobOperator`，由框架传入后台上下文并返回任务句柄。

## Blender

| 入口 | 用法 |
| --- | --- |
| [`JobRuntime(namespace, ...)`](runtime.md) | 创建本地 Runtime，按需传入 `environment`、`server`、`root`、`post_setup`、`config` |
| [`runtime.register()` / `unregister()`](interface.md) | 注册与注销扩展的任务支持 |
| [`runtime.JobOperator`](operators.md) | 实现 `run(context)`，按需添加 `poll`、`invoke` 和 `cleanup` |
| [`runtime.draw_jobs(layout)` / `draw_server_controls(layout)`](interface.md) | 绘制任务列表和服务器控制区 |
| [`runtime.state()` / `is_ready()` / `can_submit()`](interface.md) | 读取服务器状态、环境是否就绪、是否可提交后台调用 |
| [`runtime.submit(name, parameters=None, *, on_done=None)`](submission.md) | 返回独立任务句柄，支持 `cancel()` 和脚本中的 `wait()` |
| [`runtime.disable()`](submission.md) | 独立脚本退出前停止服务 |

## 后台调用

| 入口 | 用法 |
| --- | --- |
| [`JobServer(name)` / `@server.function`](server-jobs.md) | 创建服务并按函数名注册 `function(context, parameters)` |
| [`yield from self.call(name, parameters=None)`](operators.md) | 暂停当前任务，成功后返回 `JobResult` |
| [`JobResult`](server-jobs.md) | `value`、`job_id`、`directory` 和 `file(name)` |
| [`@server.resource(name)`](resources.md) | `context.resource(name)` 读取实例，`runtime.resource(name)` 读取快照 |
| [环境与存储](environment.md) · [维护操作](runtime.md) | 安装、启停、迁移、清理和日志 |
