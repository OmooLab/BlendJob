# 编写任务

从当前 Runtime 取得 `runtime.JobOperator`，放在 `bpy.types.Operator` 前面。Blender 属性直接从 `self` 读取。`run(context)` 必须是生成器，本地和后台步骤可以任意交替。

```python
class DoubleTwice(runtime.JobOperator, bpy.types.Operator):
    bl_idname = "example_job.double_twice"
    bl_label = "Double Twice"
    cancel_on_escape = True

    value: bpy.props.IntProperty(default=21)

    @classmethod
    def poll(cls, context):
        return runtime.can_submit()

    def run(self, context):
        value = self.value
        yield 0.0, "Reading input"
        first = yield from self.call("double", {"value": value})
        second = yield from self.call("double", {"value": first.value})
        return f"Result: {second.value}"
```

配合[快速开始](getting-started.md)的 `double`，默认输入依次得到 42 和 84。纯本地任务只需 `yield` 进度，是否可用取决于业务条件。

| `run` 中的写法 | 含义 |
| --- | --- |
| `yield fraction, message` | 进度在 0 到 1 之间，消息为字符串 |
| `result = yield from self.call(name, parameters)` | 等待后台函数成功后取得 `JobResult`，参数默认为空字典 |
| `return` 或自然结束 | 成功结束 |
| `return "Done"` | 成功并显示信息 |
| `raise ValueError("...")` | 失败并报告错误 |

## 交互与执行

`poll` 控制可用性，`invoke` 负责确认、参数对话框或启动前检查。需要确认时，可在上面的类中加入以下方法。

```python
def invoke(self, context, event):
    if not bpy.data.is_saved:
        self.report({"WARNING"}, "Save the file first")
        return {"CANCELLED"}
    return context.window_manager.invoke_confirm(self, event)
```

直接启动时从 `invoke` 返回 `self.execute(context)`。`EXEC_DEFAULT` 会跳过 `invoke`，因此每条调用路径都需要的校验应放在 `poll` 或 `run`。Blender 状态集合只用于交互入口。`run` 的返回值限字符串或 `None`。框架管理 `execute`、`modal`、`cancel`，子类覆盖其中任何一个都会在定义时抛出 `TypeError`。

## 目标与资源

第一次暂停前保存选择和输入。等待期间用户可以切换对象、删除数据或关闭窗口。写回前重新检查目标。临时文件适合用 `with` 包住整段调用，跨方法持有的资源可在 `cleanup(self)` 中释放。详见[取消与错误处理](errors.md)。
