# 面板与服务器控制

把[快速开始](getting-started.md)的本地 `CountVertices` 和[编写任务](operators.md)的 `DoubleTwice` 放在同一模块，用配置了 `environment` 的 Runtime。保留两个类，将菜单和注册代码替换为下面的面板。

```python
class ExamplePanel(bpy.types.Panel):
    bl_idname = "EXAMPLE_JOB_PT_main"
    bl_label = "Example Job"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Example"

    def draw(self, context):
        layout = self.layout
        layout.operator(CountVertices.bl_idname)
        runtime.draw_server_controls(layout)
        layout.operator(DoubleTwice.bl_idname)
        runtime.draw_jobs(layout)


classes = (CountVertices, DoubleTwice, ExamplePanel)


def register():
    runtime.register()
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    runtime.unregister()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
```

在 3D 视图按 **N**，打开 **Example**。本地按钮始终可用。`DoubleTwice.poll` 用 `runtime.can_submit()` 判断后台是否接受调用。服务器环境安装完成后，首次提交会按需启动进程。

## 进度与状态

注册后状态栏自动显示进度。`draw_jobs(layout)` 显示每个任务及独立取消按钮。纯本地扩展可仅注册本地类，省略服务器控制区。

`runtime.state()` 读取服务器状态。即使返回 `UNAVAILABLE`，本地任务仍可运行。

| 状态 | 含义 |
| --- | --- |
| `UNAVAILABLE` | 未配置服务器或环境尚未就绪 |
| `INSTALLING` / `MIGRATING` | 安装环境或迁移存储 |
| `OFFLINE` / `STARTING` | 环境就绪，进程停止或正在启动 |
| `IDLE` / `PROCESSING` | 空闲或有任务、维护操作正在执行 |
| `STOPPING` / `ERROR` | 正在停止或控制异常 |

`draw_server_controls(layout, setup_operator=MySetup.bl_idname)` 可指定自定义安装入口。内置按钮使用 Runtime 命名空间，下面示例在 `draw` 中添加迁移和清空入口。清空会在确认后永久删除整个服务器目录。

```python
row = layout.row(align=True)
row.operator_context = "INVOKE_DEFAULT"
row.operator("example_job.migrate_storage")
row.operator("example_job.clear_storage")
```
