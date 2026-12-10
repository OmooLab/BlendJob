# AI workflows

Keep model files under `server.root / "models"` and inference sessions in a [shared resource](resources.md). `ModelManager` below represents the extension’s own implementation of `download`, `predict` and `snapshot`.

## Server entry point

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

For large files, check for cancellation between chunks inside `download` as well. Have `snapshot()` return `{"downloaded": [...]}` so the UI can check model availability.

## Prepare models after setup

Use `post_setup` to submit one batch download after successful setup. The three names below are examples.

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

## Run inference in an Operator

These methods assume a Blender file path property named `self.input_path`. The server receives an absolute path. Load and pack the result on the main thread so the image survives working directory cleanup.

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

If snapshots require a running server, include [server controls](interface.md) in the panel so users can start it first.
