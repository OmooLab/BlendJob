# 快速开始

先在 Blender 里计算所选网格的顶点总数，再按需把结果交给后台函数。第一部分只需扩展随包提供 BlendJob。

## 1. 准备扩展

在 `example_job/` 中创建 `wheels/`，放入与本文 API 对应的 BlendJob wheel。开发版可在 BlendJob 仓库运行 `uv build --wheel`，从 `dist/` 复制生成的文件。发布版的下载命令见[环境与存储](environment.md)。

创建 `blender_manifest.toml`，将最后一行替换成实际文件名。

```toml
schema_version = "1.0.0"
id = "example_job"
version = "1.0.0"
name = "Example Job"
tagline = "Count vertices in selected meshes"
maintainer = "Example"
type = "add-on"
blender_version_min = "4.2.0"
license = ["SPDX:GPL-3.0-or-later"]
wheels = ["./wheels/blendjob-<version>-py3-none-any.whl"]
```

## 2. 在主线程运行

在扩展根目录创建 `__init__.py`。每处理一个网格就报告一次进度。

```python
import bpy
from blendjob import JobRuntime

runtime = JobRuntime("example_job")


class CountVertices(runtime.JobOperator, bpy.types.Operator):
    bl_idname = "example_job.count_vertices"
    bl_label = "Count Vertices"

    def run(self, context):
        meshes = [obj.data for obj in context.selected_objects if obj.type == "MESH"]
        total = 0
        for index, mesh in enumerate(meshes, 1):
            total += len(mesh.vertices)
            yield index / len(meshes), mesh.name
        return f"Vertices: {total}"


def draw_menu(self, context):
    self.layout.operator(CountVertices.bl_idname)


def register():
    runtime.register()
    bpy.utils.register_class(CountVertices)
    bpy.types.VIEW3D_MT_object.append(draw_menu)


def unregister():
    bpy.types.VIEW3D_MT_object.remove(draw_menu)
    runtime.unregister()
    bpy.utils.unregister_class(CountVertices)
```

把 `__init__.py`、`blender_manifest.toml` 和 `wheels/` 放在 ZIP 根目录。在 Blender 偏好设置中从磁盘安装并启用。选中默认立方体，在物体模式打开 **物体 → Count Vertices**，应看到 `Vertices: 8`。多个物体共享网格时，每个物体计一次。

## 3. 可选，在同一个任务中调用服务器

在扩展中新增 `server/__init__.py`。这里用翻倍运算演示参数和结果的传递。

```python
from blendjob import JobServer

server = JobServer("Example")


@server.function
def double(context, parameters):
    return parameters["value"] * 2
```

在根目录的 `__init__.py` 中替换 `runtime` 定义和 `draw_menu`。保留前面的类和注册函数。

```python
runtime = JobRuntime("example_job", environment={"python": "3.12"})


def draw_menu(self, context):
    runtime.draw_server_controls(self.layout)
    row = self.layout.row()
    row.enabled = runtime.can_submit()
    row.operator(CountVertices.bl_idname)
```

把 `run` 最后的 `return` 替换为下面两行，保持相同缩进。

```python
result = yield from self.call("double", {"value": total})
return f"Double: {result.value}"
```

将 `server/` 一同打包并重新安装。允许 Blender 联网，在物体菜单选择「设置服务器」。安装完成后对默认立方体运行同一个按钮，预期得到 `Double: 16`。实际扩展可在[面板](interface.md)中并列提供本地和混合任务。
