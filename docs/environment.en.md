# Environment and Storage

BlendJob manages an isolated Python environment for the Server. The Blender process stays lightweight, while task dependencies live in the Runtime configuration.

## Blender cannot import blendjob

Run this command in the extension root.

```bash
python -m pip download blendjob --only-binary=:all: --no-deps -d wheels
```

Open the ZIP. Check that `wheels/` is beside `blender_manifest.toml`. Copy the downloaded filename into the manifest. For example, if the file is `blendjob-0.1.30-py3-none-any.whl`, use this entry.

```toml
wheels = ["./wheels/blendjob-0.1.30-py3-none-any.whl"]
```

Blender loads this wheel when enabling the extension. **Set Up Server** installs the packages used by the server code.

## Declare dependencies

```python
environment = {
    "python": "3.12",
    "packages": [
        "numpy==2.4.2",
        "pillow==12.1.1",
    ],
    "platform_packages": {
        "windows": ["onnxruntime-directml==1.24.4"],
        "default": ["onnxruntime==1.24.4"],
    },
}
```

- `python`: required Python version for the isolated environment
- `packages`: application dependencies installed on every platform
- `platform_packages`: dependencies selected for `windows`, `macos`, or `linux`; `default` is used when a platform entry is absent

BlendJob adds FastAPI and Uvicorn for the Job Server. The bundled BlendJob wheel supplies both the Blender Client and Server Runtime, so the application dependency list stays focused on project packages.

## Install the environment

`runtime.register()` provides an installation Operator:

`<namespace>.setup_server` opens setup with a **Use China Mirror** option. The default uses official uv, Python, and PyPI sources; the mirror option uses OmooLab R2 for uv and Python, and Tsinghua PyPI.

Installation prepares uv, Python, and packages in order and displays live messages and progress in the status bar. Source configuration applies only to the current installer subprocess.

Online Access must be allowed in Blender Preferences. Users select the download source in the setup dialog.

## Configuration changes

The Runtime normalizes the environment declaration and calculates a stable hash. After installation, the manifest stores that hash. When Python, common packages, or platform packages change, `runtime.state()` returns `UNAVAILABLE` during ordinary operation, allowing the UI to offer installation again.

## Storage Root

Set `root` to the server folder and read its current path with `runtime.root()`. You can also pass a function. BlendJob calls `root()` to read the location and `root(path)` to save a new one. Return the current path in both cases.

```python
from pathlib import Path
from blendjob import JobRuntime

runtime = JobRuntime(
    "example_job",
    environment={"python": "3.12"},
    root=Path.home() / ".my-addon",
)
```

BlendJob uses this layout:

```text
<root>/
├── .venv/
├── environment.json
├── install.log
├── install-status.json
├── jobs/
│   └── <job-id>/job.log
├── manifest.json
├── server.log
└── tools/
```

- `.venv/`: isolated Python environment for the Server
- `environment.json`: requested installation declaration
- `manifest.json`: installed environment version and hash
- `jobs/<job-id>/`: work and output directory for each job; `job.log` stores task details and the complete traceback
- `install.log`: environment installation output
- `server.log`: Job lifecycle mainline with Job IDs and output from the Server itself
- `tools/`: uv managed by BlendJob

`install-status.json` carries UI state during installation and is removed when the install task closes. Your project can add domain directories such as `models/` and `cache/` under the same root.

## Logs and recovery

Read `install.log` after an environment installation failure. Use `server.log` for Server startup or process errors; for a failed task, use its Job ID from the mainline to open `jobs/<job-id>/job.log`. The Runtime provides an `open_server_log` Operator, and your settings panel can also display these paths.

The environment directory is rebuildable data. Store models, user downloads, and other durable content outside `.venv/`.
