# 面板与服务器控制

在快速开始的根目录 `__init__.py` 中，保留 `DoubleValue` 及以上代码，把从 `def draw_menu` 到文件末尾的内容换成下面这段。

```python
class ExamplePanel(bpy.types.Panel):
    bl_idname = "EXAMPLE_JOB_PT_main"
    bl_label = "Example Job"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Example"

    def draw(self, context):
        layout = self.layout
        runtime.draw_server_controls(layout)
        runtime.draw_jobs(layout)
        row = layout.row()
        row.enabled = runtime.can_submit()
        row.operator(DoubleValue.bl_idname)


def register():
    runtime.register()
    bpy.utils.register_class(DoubleValue)
    bpy.utils.register_class(ExamplePanel)


def unregister():
    bpy.utils.unregister_class(ExamplePanel)
    bpy.utils.unregister_class(DoubleValue)
    runtime.unregister()
```

重新加载扩展，在 3D 视图按 **N**，打开 **Example**。首次使用时先点「设置服务器」。环境就绪后，**Double Value** 按钮就能用了。

## 注册与注销

`runtime.register()` 注册服务器控制按钮、翻译和状态栏。扩展负责注册自己的 `DoubleValue` 和面板。注销时先移除面板，再移除它引用的按钮，最后关闭 Runtime。

## 任务进度

注册 Runtime 后，Blender 底部状态栏会自动显示当前任务或安装、迁移等操作的进度。可在[配置 Runtime](runtime.md)时用 `config={"progress_width": 24}` 调整宽度。

`draw_jobs()` 每行显示一个任务。翻倍计算通常瞬间完成，可以使用[进度与取消示例](server-jobs.md)，再点两次按钮，观察排队和取消。

## 状态与默认控制区

`runtime.state()` 返回一个状态字符串：

| 状态 | 含义 |
| --- | --- |
| `UNAVAILABLE` | 环境未就绪，需要安装或修复 |
| `INSTALLING` | 正在安装或验证环境 |
| `MIGRATING` | 正在迁移文件夹 |
| `OFFLINE` | 环境就绪，服务器未运行 |
| `STARTING` | 正在启动服务器 |
| `IDLE` | 服务器空闲，可以执行任务 |
| `PROCESSING` | 正在执行 Job，完成后即释放状态 |
| `STOPPING` | 已请求停止，等待服务器确认 |
| `ERROR` | 服务器启停或控制过程发生异常 |

安装和迁移优先显示；普通运行先检查环境是否就绪，再显示启动、停止或错误状态，其余活动任务显示为 `PROCESSING`。状态读取使用本地环境检查与自动轮询的服务器快照。

常用判断全部从 `state()` 推导：

| 方法 | 含义 |
| --- | --- |
| `can_submit()` | 是否可以提交业务 Job；服务器按需启动，处理中也可继续提交 |

安装入口判断 `state() == "UNAVAILABLE"`，卸载资源判断 `state() == "IDLE"`。普通 Job 失败后服务器回到空闲；`ERROR` 表示服务器控制异常。

## 添加维护按钮

在面板的 `draw()` 里加上这几行。清空文件夹会先弹出确认框，确认后删除整个服务器文件夹。

```python
row = layout.row(align=True)
row.operator_context = "INVOKE_DEFAULT"
row.operator("example_job.migrate_storage")
row.operator("example_job.clear_storage")
```

自定义安装界面时，用 `runtime.draw_server_controls(layout, setup_operator=MySetup.bl_idname)` 指定自己的安装 Operator。

## 内建按钮

| 用途 | `bl_idname` |
| --- | --- |
| 设置 Environment | `example_job.setup_server` |
| 迁移文件夹 | `example_job.migrate_storage` |
| 清空文件夹 | `example_job.clear_storage` |
| 取消指定 Job | `example_job.cancel_job` |
| 启动 Server | `example_job.start_server` |
| 停止 Server | `example_job.stop_server` |
| 重启 Server | `example_job.restart_server` |
| 打开 Server 日志 | `example_job.open_server_log` |

停止、重启和迁移会取消全部 Job，等待终态与各自的 `cleanup()` 完成后执行。每行的 × 只取消对应任务；取消请求确认前保留该行和输入文件。
