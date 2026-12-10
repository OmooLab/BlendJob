"""Task names and handles owned by a runtime."""
import logging
import re
import time
from dataclasses import dataclass, field
from uuid import uuid4

from .translations import translate_progress


BUILTIN_OPERATIONS = frozenset({
    "setup", "migrate", "clear_storage", "clear_resource", "preview_files", "clear_files",
    "start", "stop", "restart",
})
TERMINAL_STATES = frozenset({"succeeded", "failed", "cancelled"})


def validate_function_name(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*", name):
        raise ValueError("Function name must use lowercase snake_case")
    return name


@dataclass(eq=False)
class Job:
    """Observe or cancel an accepted task owned by the runtime."""

    _runtime: object
    name: str
    parameters: dict
    _on_done: object = None
    id: str = field(default_factory=lambda: uuid4().hex)
    state: str = "queued"
    progress: float = 0.0
    message: str = "Job queued"
    message_args: dict = field(default_factory=dict)
    phase: dict | None = None
    done: bool = False
    result: object = None
    error: str = ""
    cancelled: bool = False
    _function: str = ""
    _completed_calls: list = field(default_factory=list)
    _job_id: str = ""
    _directory: str = ""
    _status: dict = field(default_factory=dict)
    _finishing: bool = False
    _steps: object = None
    _operator: object = None

    @property
    def uses_server(self):
        """Keep server results available until the entire generator finishes."""
        return bool(self._function or self._completed_calls)

    @property
    def cancellable(self):
        return not self.done and not self._finishing

    @property
    def text(self):
        message = translate_progress("Cancelling job" if self.cancelled else self.message,
                                     {} if self.cancelled else self.message_args)
        if self.phase is not None and not self.cancelled:
            message = f"{self.phase['index']}/{self.phase['total']} {message}"
        return message

    def _update(self, status):
        progress = min(max(float(status.get("progress", self.progress)), 0.0), 1.0)
        self.progress = max(self.progress, progress)
        self.message = str(status.get("message") or self.message)
        self.message_args = dict(status.get("message_args") or {})
        self.phase = status.get("phase")

    def cancel(self):
        if not self.cancellable or self.cancelled:
            return
        self.cancelled = True
        if self._job_id and not self._status:
            try:
                self._runtime.server.cancel(self._job_id)
            except (OSError, RuntimeError) as error:
                logging.getLogger(__name__).warning("Could not request cancellation of %s: %s", self.name, error)
        self._runtime._redraw_ui()

    def wait(self):
        """Drive the runtime in a standalone script or Blender background process."""
        try:
            import bpy
        except ModuleNotFoundError:
            bpy = None
        if bpy is not None and not bpy.app.background:
            raise RuntimeError("Use on_done instead of wait() in Blender's interactive UI")
        self._drive()
        if self.state != "succeeded":
            raise RuntimeError(self.error or "Job cancelled")
        return self.result

    def _drive(self):
        if self._runtime._ticking:
            raise RuntimeError("Cannot wait inside a runtime callback")
        while not self.done:
            self._runtime._tick()
            if not self.done and self._function:
                time.sleep(0.05)
