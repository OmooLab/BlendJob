# Environment 与存储

扩展随包提供零依赖的 BlendJob wheel。本地任务直接使用 Blender 的 Python，只有后台调用需要安装独立环境。

## 扩展启用时找不到 blendjob

在扩展根目录运行以下命令。

```bash
python -m pip download blendjob --only-binary=:all: --no-deps -d wheels
```

将 `wheels/` 和 `blender_manifest.toml` 一起放在 ZIP 根目录，在 Manifest 里填写下载到的完整文件名。

```toml
wheels = ["./wheels/blendjob-<version>-py3-none-any.whl"]
```

启用扩展时 Blender 加载这个 wheel。点击「设置服务器」时，BlendJob 再安装服务器代码需要的依赖。

## 声明依赖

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

- `python`：独立 Environment 使用的 Python 版本，必填
- `packages`：所有平台安装的业务依赖
- `platform_packages`：为 `windows`、`macos` 或 `linux` 选择的依赖；缺少平台项时使用 `default`

将字典传给 `JobRuntime("example_job", environment=environment)`，依赖列表只需声明后台函数用到的包。

## 安装 Environment

配置 `environment` 后，`runtime.register()` 提供安装 Operator。

`<namespace>.setup_server` 打开设置窗口，通过「Use China Mirror」选择下载源。默认使用官方 uv、Python 与 PyPI；启用镜像后使用 OmooLab R2 的 uv、Python 镜像与清华 PyPI。

安装过程依次准备 uv、Python 和 packages，并把实时消息与进度显示在 Blender 状态栏。安装源配置只作用于当前安装子进程。

Blender Preferences 中的 Online Access 需要处于允许状态。用户在安装对话框中选择下载源。

## 配置变化

Runtime 会规范化 Environment 声明并计算稳定 Hash。成功安装后，Manifest 保存这个 Hash。当 Python、通用 packages 或平台 packages 改变时，`runtime.state()` 在普通运行时返回 `UNAVAILABLE`，UI 可以再次显示安装按钮。

## Storage Root

创建 Runtime 时用 `root` 指定服务器文件夹，用 `runtime.root()` 读取当前路径。也可以传入函数，读取时 BlendJob 调用 `root()`，保存新位置时调用 `root(path)`。函数应返回当前路径。

```python
from pathlib import Path
from blendjob import JobRuntime

runtime = JobRuntime(
    "example_job",
    environment={"python": "3.12"},
    root=Path.home() / ".my-addon",
)
```

BlendJob 使用以下目录：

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

- `.venv/`：Server 的独立 Python Environment
- `environment.json`：本次期望安装的声明
- `manifest.json`：已安装 Environment 的版本与 Hash
- `jobs/<job-id>/`：每个 Job 的工作与输出目录；`job.log` 保存任务细节与完整 traceback
- `install.log`：Environment 安装输出
- `server.log`：带 Job ID 的任务生命周期主线与 Server 自身输出
- `tools/`：BlendJob 管理的 uv

`install-status.json` 在安装期间用于 UI 状态，安装任务收尾后会清理。项目可以在同一根目录下增加 `models/`、`cache/` 等领域目录。

## 日志与恢复

安装失败时查看 `install.log`。Server 启动失败或进程自身异常查看 `server.log`；具体任务失败则先根据其中的 Job ID 打开对应 `jobs/<job-id>/job.log`。Runtime 提供 `open_server_log` Operator，项目也可以在自己的设置面板中显示这些路径。

Environment 目录是可重新构建的数据。模型、用户下载与其它需要长期保留的内容放在 `.venv/` 之外。
