# BlendJob

BlendJob runs a Blender extension task as one generator. Each `yield` gives control back to Blender. BlendJob takes care of progress, cancellation and cleanup. Configure a server only for steps that need a separate Python environment.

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

- [Getting started](getting-started.md) walks through an installable local example and adds one server call.
- [Writing tasks](operators.md) covers inputs, progress, return values and interaction. [How it works](how-it-works.md) explains where each step runs.
- [Server functions](server-jobs.md) covers parameters and output files. [AI workflows](ai-workflows.md) explains how to reuse models.
- [API reference](api.md) lists the public entry points by use case.
