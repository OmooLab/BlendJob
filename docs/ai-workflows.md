# AI 工作流

模型文件保存在 `server.root / "models"`，推理会话放在[共享资源](resources.md)里。下面的 `ModelManager` 代表扩展自己的模型管理代码。它提供 `download`、`predict` 和 `snapshot` 等方法。

## 后台入口

```python
@server.resource("models")
def create_models(server):
    return ModelManager(server.root / "models")


@server.function
def download_models(context, parameters):
    models = context.resource("models")
    names = parameters["names"]
    for index, name in enumerate(names):
        context.check_cancelled()
        context.progress(index / len(names), f"Downloading {name}")
        models.download(name)


@server.function
def predict(context, parameters):
    context.check_cancelled()
    models = context.resource("models")
    output = context.directory / "output.png"
    models.predict(parameters["input"], output)
    return {"image": output.name}
```

下载较大的文件时，在 `download` 内部也按数据块检查取消。`snapshot()` 可返回 `{"downloaded": [...]}` 供界面判断模型是否齐全。

## 安装后准备模型

`post_setup` 可在环境安装成功后提交一次完整下载。下面三个名称仅作示例。

```python
from blendjob import JobRuntime

MODELS = ["depth", "mask", "surface"]


def prepare_models(runtime):
    runtime.submit("download_models", {"names": MODELS})


runtime = JobRuntime(
    "example_job",
    environment={"python": "3.12", "packages": ["onnxruntime"]},
    post_setup=prepare_models,
)
```

## 在 Operator 中完成推理

以下方法假设 `self.input_path` 是 Blender 文件路径属性。服务器接收绝对路径。主线程载入结果并打包进 Blender，保证清理工作目录后图像仍可用。

```python
@classmethod
def poll(cls, context):
    downloaded = runtime.resource("models").get("downloaded", [])
    return runtime.can_submit() and set(MODELS).issubset(downloaded)


def run(self, context):
    path = bpy.path.abspath(self.input_path)
    result = yield from self.call("predict", {"input": path})
    image = bpy.data.images.load(str(result.file("image")))
    image.pack()
    return image.name
```

如果快照需要服务器启动后才能取得，面板应提供[服务器控制区](interface.md)，让用户能先启动服务器。
