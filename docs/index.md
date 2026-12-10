# BlendJob

BlendJob 让 Blender 扩展用一个生成器描述整个任务。每次 `yield` 交还主线程，BlendJob 负责进度、取消和收尾。只有用到独立 Python 依赖的步骤才需要配置服务器。

```python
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
```

- [快速开始](getting-started.md)提供可安装的本地示例，再为它加一次后台计算。
- [编写任务](operators.md)介绍输入、进度、返回值与交互。[工作原理](how-it-works.md)说明每一步在哪里执行。
- [后台函数](server-jobs.md)介绍传参和文件结果。[AI 工作流](ai-workflows.md)说明如何复用模型。
- [API 速查](api.md)按使用场景列出公开入口。
