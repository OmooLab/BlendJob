import sys
from contextlib import contextmanager
from typing import NamedTuple


class Call(NamedTuple):
    name: str
    parameters: dict


class JobOperator:
    """Run a generator on the Blender thread, suspending it during server calls."""

    bl_options = {"INTERNAL"}
    cancel_on_escape = False
    starting_message = "Starting job"

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        for name in ("execute", "modal", "cancel"):
            if getattr(cls, name) is not getattr(JobOperator, name):
                raise TypeError(f"{cls.__name__} cannot override JobOperator.{name}(). Implement run() instead.")
        annotations = {}
        for base in reversed(cls.__mro__[1:]):
            annotations.update(getattr(base, "__annotations__", {}))
        annotations.update(cls.__dict__.get("__annotations__", {}))
        if annotations:
            cls.__annotations__ = annotations

    def run(self, context):
        """Yield (progress, message) or delegate to yield from self.call(...)."""
        raise NotImplementedError

    def call(self, name, parameters=None):
        """Wait for a server function and return its JobResult."""
        return (yield Call(name, {} if parameters is None else parameters))

    def cleanup(self):
        """Release invocation resources after every terminal outcome."""

    def execute(self, context):
        self._timer = None
        self._cleaned = False
        self._context = context
        self._message = None
        self._job = None
        self._window_manager = getattr(context, "window_manager", None)
        self._window = getattr(context, "window", None)
        self._area = getattr(context, "area", None)
        self._region = getattr(context, "region", None)
        try:
            runtime = self._runtime
            runtime._run_operator(self, context)
            bpy = sys.modules.get("bpy")
            if getattr(getattr(bpy, "app", None), "background", False) and (
                self._window_manager is None or isinstance(context, bpy.types.Context)
            ):
                self._job._drive()
            if self._job.done:
                return {"FINISHED"} if self._job.state == "succeeded" else {"CANCELLED"}
            runtime._ensure_timer()
            self._timer = context.window_manager.event_timer_add(0.25, window=self._window)
            if not context.window_manager.modal_handler_add(self):
                raise RuntimeError("Unable to attach the job to this window")
        except Exception as error:
            if self._job is not None:
                self.cancel(context)
            else:
                self._cleanup_once()
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        job = getattr(self, "_job", None)
        if job is None or job.done:
            self._remove_job_timer()
            return {"FINISHED"} if job is not None and job.state == "succeeded" else {"CANCELLED"}
        if self.cancel_on_escape and event.type == "ESC":
            self.cancel(context)
            return {"CANCELLED"}
        return {"PASS_THROUGH"}

    @contextmanager
    def _step_context(self, context):
        if self._window is None:
            yield context
            return
        import bpy
        if self._window not in bpy.context.window_manager.windows[:]:
            raise RuntimeError("The task's original window is no longer available")
        override = {"window": self._window}
        if self._area is not None:
            if self._area not in self._window.screen.areas[:]:
                raise RuntimeError("The task's original area is no longer available")
            override["area"] = self._area
        if self._region is not None:
            if self._area is None or self._region not in self._area.regions[:]:
                raise RuntimeError("The task's original region is no longer available")
            override["region"] = self._region
        with bpy.context.temp_override(**override):
            yield bpy.context

    def _complete(self, job):
        try:
            if job.state == "succeeded" and self._message:
                self.report({"INFO"}, self._message)
            elif job.state == "failed":
                self.report({"ERROR"}, job.error or "Job failed")
        finally:
            try:
                self._cleanup_once()
            finally:
                # A live window needs its next modal event to finish the handler.
                if self._timer is None or self._window is None or self._runtime._closing:
                    self._remove_job_timer()
                else:
                    import bpy
                    if self._window not in bpy.context.window_manager.windows[:]:
                        self._remove_job_timer()

    def _cleanup_once(self):
        if not self._cleaned:
            self._cleaned = True
            self.cleanup()

    def _remove_job_timer(self):
        timer = getattr(self, "_timer", None)
        if timer is not None:
            self._timer = None
            try:
                self._window_manager.event_timer_remove(timer)
            except (ReferenceError, RuntimeError):
                pass

    def cancel(self, context):
        job = getattr(self, "_job", None)
        if job is not None:
            job.cancel()
            self._remove_job_timer()
            if not job.done and not job._function:
                # Blender may invalidate this modal operator as soon as cancel returns.
                self._runtime._finish_job(job, {"state": "cancelled"})
