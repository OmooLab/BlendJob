import json
from inspect import isgenerator
from contextlib import contextmanager


def operator_properties(operator):
    """Return every custom Blender Property declared by an Operator class."""
    names = []
    for class_type in reversed(type(operator).__mro__):
        for name in getattr(class_type, "__annotations__", {}):
            if name not in names:
                names.append(name)
    parameters = {
        name: _json_value(getattr(operator, name))
        for name in names
        if hasattr(operator, name)
    }
    json.dumps(parameters)
    return parameters


def _json_value(value):
    if value is None or isinstance(value, (bool, float, int, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    try:
        return [_json_value(item) for item in value]
    except TypeError:
        return value


class JobOperator:
    """Blender mixin that turns one Operator into a complete remote Job."""

    bl_options = {"INTERNAL"}
    poll_interval = 0.25
    starting_message = "Starting job"
    job_runtime = None
    job_type = ""

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        annotations = {}
        for base in reversed(cls.__mro__[1:]):
            annotations.update(getattr(base, "__annotations__", {}))
        annotations.update(cls.__dict__.get("__annotations__", {}))
        if annotations:
            cls.__annotations__ = annotations

    def request(self, _context):
        """Return JSON parameters, optionally yielding (progress, message) first."""
        return operator_properties(self)

    def response(self, _context, _result):
        """Apply the result, optionally yielding (progress, message) before returning an INFO message."""

    def cleanup(self):
        """Release invocation resources after every terminal outcome."""

    def execute(self, context):
        self._cleaned = False
        self._context = context
        self._message = None
        self._job = None
        self._window_manager = getattr(context, "window_manager", None)
        self._window = getattr(context, "window", None)
        self._area = getattr(context, "area", None)
        self._region = getattr(context, "region", None)
        try:
            parameters = self.request(context)
            if parameters is None:
                raise TypeError("request(context) must return a dict or a generator")
            self._job = self._runtime().submit(self.job_type, parameters)
            self._job._operator = self
            if self._job._steps is None:
                self._job.message = self.starting_message
            self._timer = context.window_manager.event_timer_add(self.poll_interval, window=context.window)
            context.window_manager.modal_handler_add(self)
        except Exception as error:
            if self._job is not None:
                self._job.cancel()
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
        return {"PASS_THROUGH"}

    @contextmanager
    def _response_context(self, context):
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

    def _step(self, steps):
        with self._response_context(self._context):
            return next(steps)

    def _apply_result(self, result):
        response = self.response(self._context, result)
        if isgenerator(response):
            response = yield from response
        self._message = response

    def _complete(self, job):
        try:
            if job.state == "succeeded" and self._message:
                self.report({"INFO"}, self._message)
            elif job.state == "failed":
                self.report({"ERROR"}, job.error or "Server job failed")
        finally:
            try:
                self._cleanup_once()
            finally:
                # A live window needs its next modal event to finish the handler.
                if self._window is None or self._runtime()._closing:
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

    def _runtime(self):
        if self.job_runtime is None:
            raise RuntimeError("Use runtime.JobOperator")
        return self.job_runtime
