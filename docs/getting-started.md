# 快速开始

做一个只有一个功能的扩展。点击 **Double Value**，Blender 把 21 发给服务器，服务器算出 42，Blender 显示结果。

## 1. 引入 BlendJob

新建 `example_job/`，在里面运行下面的命令。它会把一个 `.whl` 文件下载到 `wheels/`。

```bash
python -m pip download blendjob --no-deps --only-binary=:all: -d wheels
```

创建 `blender_manifest.toml`。把最后一行的文件名换成刚下载的文件名。

```toml
schema_version = "1.0.0"
id = "example_job"
version = "1.0.0"
name = "Example Job"
tagline = "Double a number on a local server"
maintainer = "Example"
type = "add-on"
blender_version_min = "4.2.0"
license = ["SPDX:GPL-3.0-or-later"]
wheels = ["./wheels/blendjob-<version>-py3-none-any.whl"]
```

[下载 wheel 与配置依赖](environment.md)

## 2. 写计算函数

新建 `server/__init__.py`。这里的 `double` 接收数字，返回它的两倍。

```python
from blendjob import JobServer

server = JobServer("Example")


@server.job("double")
def double(context, parameters):
    return {"value": parameters["value"] * 2}
```

[注册任务、报告进度与返回结果](server-jobs.md)

## 3. 在 Blender 里加一个按钮

回到扩展根目录，新建 `__init__.py`。`job_type` 与上面的任务名都是 `double`，点击按钮时，BlendJob 会把 `value` 发给这个函数。

```python
import bpy
from blendjob import JobRuntime

runtime = JobRuntime("example_job", environment={"python": "3.12"})


class DoubleValue(runtime.JobOperator, bpy.types.Operator):
    bl_idname = "example_job.double_value"
    bl_label = "Double Value"
    job_type = "double"

    value: bpy.props.IntProperty(default=21)

    def response(self, context, result):
        return f"Result: {result.value['value']}"


def draw_menu(self, context):
    if runtime.can_submit():
        self.layout.operator(DoubleValue.bl_idname)
    else:
        runtime.draw_server_controls(self.layout)


def register():
    runtime.register()
    bpy.utils.register_class(DoubleValue)
    bpy.types.VIEW3D_MT_object.append(draw_menu)


def unregister():
    bpy.types.VIEW3D_MT_object.remove(draw_menu)
    bpy.utils.unregister_class(DoubleValue)
    runtime.unregister()
```

[配置 Runtime](runtime.md) | [传入参数与处理结果](operators.md) | [菜单与注册](interface.md)

## 4. 运行

将 `blender_manifest.toml`、`__init__.py`、`server/` 和 `wheels/` 一起压成 ZIP。在 Blender 偏好设置中选择「从磁盘安装」，选中 ZIP，启用扩展并允许网络访问。

在 3D 视图的物体模式下，打开 **物体 → 设置服务器**。安装完成后选择 **物体 → Double Value**，信息区会显示 `Result: 42`。

[直接提交任务](submission.md) | [处理错误](errors.md)
