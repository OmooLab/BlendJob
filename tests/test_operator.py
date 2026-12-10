"""Verify the Blender adapter delegates execution and always releases inputs."""
from types import SimpleNamespace
from unittest.mock import Mock, call
import sys
import pytest

from blendjob import JobRuntime


@pytest.mark.parametrize("name", ["execute", "modal", "cancel"])
def test_reserved_methods(job_runtime, name):
    with pytest.raises(TypeError, match=name):
        type("Invalid", (job_runtime.JobOperator,), {name: lambda self: None})


@pytest.mark.parametrize("status", [{"CANCELLED"}, {"FINISHED"}])
def test_run_rejects_operator_status(job_runtime, invocation, status):
    operator, context = invocation
    def run(ctx):
        if ctx is context:
            return status
        yield 0.5, "Working"
    operator.run = run
    assert operator.execute(context) == {"CANCELLED"}
    operator.report.assert_called_once_with({"ERROR"}, "run() must return a message or None")
    operator.cleanup.assert_called_once()
    context.window_manager.modal_handler_add.assert_not_called()
    assert not job_runtime.jobs


@pytest.fixture
def invocation(job_runtime):
    class Work(job_runtime.JobOperator):
        def run(self, context):
            result = yield from self.call("work")
            return self.apply_result(result)

    operator = Work()
    operator.report = Mock()
    operator.apply_result = Mock(return_value=None)
    operator.cleanup = Mock()
    context = SimpleNamespace(window_manager=Mock(), window=None)
    return operator, context


@pytest.mark.parametrize("outcome", ["succeeded", "failed", "cancelled", "submit_error", "callback_error"])
def test_runtime_completes_without_modal_events(job_runtime, invocation, outcome):
    operator, context = invocation
    if outcome == "submit_error":
        job_runtime.server.submit.side_effect = RuntimeError("Submit failed")
    assert operator.execute(context) == {"RUNNING_MODAL"}
    job = operator._job
    if job._job_id:
        job_runtime.server.states[job._job_id] = {
            "state": "succeeded" if outcome == "callback_error" else outcome,
            "result": {}, "error": "Server failed" if outcome == "failed" else "",
        }
    if outcome == "callback_error":
        operator.apply_result.side_effect = ValueError("Cannot apply")
    job_runtime._poll_server()
    assert job.done and not job_runtime.jobs
    operator.cleanup.assert_called_once()
    context.window_manager.event_timer_remove.assert_called_once()
    if outcome in {"succeeded", "callback_error"}:
        operator.apply_result.assert_called_once()
    else:
        operator.apply_result.assert_not_called()
    assert operator.modal(context, SimpleNamespace(type="TIMER")) == ({"FINISHED"} if outcome == "succeeded" else {"CANCELLED"})
    operator.cancel(context)
    operator.cleanup.assert_called_once()


def test_run_failure_cleans_before_submission(job_runtime, invocation):
    operator, context = invocation
    operator.run = Mock(side_effect=ValueError("Invalid image"))
    assert operator.execute(context) == {"CANCELLED"}
    operator.cleanup.assert_called_once()
    job_runtime.server.submit.assert_not_called()


def test_modal_passes_escape_through(job_runtime, invocation):
    operator, context = invocation
    operator.execute(context)
    assert operator.modal(context, SimpleNamespace(type="TIMER")) == {"PASS_THROUGH"}
    job_runtime.server.status.assert_not_called()
    assert operator.modal(context, SimpleNamespace(type="ESC")) == {"PASS_THROUGH"}
    job_runtime.server.cancel.assert_not_called()
    assert not operator._job.cancelled
    operator.cleanup.assert_not_called()


def test_missing_original_window_fails_without_applying(job_runtime, invocation, monkeypatch):
    operator, context = invocation
    context.window = object()
    monkeypatch.setitem(sys.modules, "bpy", SimpleNamespace(context=SimpleNamespace(window_manager=SimpleNamespace(windows=[]))))
    operator.execute(context)
    job_runtime.server.states[operator._job._job_id] = {"state": "succeeded"}
    job_runtime._tick()
    assert operator._job.state == "failed"
    operator.apply_result.assert_not_called()
    operator.cleanup.assert_called_once()


@pytest.mark.parametrize("failure", ["cleanup", "report", "event_timer_remove"])
def test_ui_callback_errors_do_not_leak_jobs(job_runtime, invocation, failure):
    operator, context = invocation
    operator.apply_result.return_value = "Done"
    failing = getattr(context.window_manager, failure) if failure == "event_timer_remove" else getattr(operator, failure)
    failing.side_effect = RuntimeError("UI unavailable")
    operator.execute(context)
    job_runtime.server.states[operator._job._job_id] = {"state": "succeeded"}
    job_runtime._tick()
    assert operator._job.done and not job_runtime.jobs
    operator.cleanup.assert_called_once()
    job_runtime.server.mark_job_complete.assert_called_once()


@pytest.mark.parametrize("outcome", ["success", "cancel_prepare", "cancel_save", "fail_prepare", "fail_save", "disable"])
def test_generator_steps(job_runtime, invocation, outcome):
    operator, context = invocation
    closed = []

    def run(ctx):
        assert ctx is context
        try:
            yield .5, "Preparing"
            if outcome == "fail_prepare":
                raise ValueError("Bad input")
        finally:
            closed.append("prepare")
        result = yield from operator.call("work", {"frames": 2})
        assert result.value == {}
        try:
            yield .5, "Saving"
            if outcome == "fail_save":
                raise ValueError("Bad output")
            return "Saved"
        finally:
            closed.append("save")

    operator.run = run
    assert operator.execute(context) == {"RUNNING_MODAL"}
    job = operator._job
    assert (job.progress, job.message) == (.5, "Preparing")
    job_runtime.server.submit.assert_not_called()
    if outcome == "cancel_prepare":
        job.cancel()
    job_runtime._tick()
    if outcome.endswith("prepare"):
        job_runtime.server.submit.assert_not_called()
        assert closed == ["prepare"]
    else:
        job_runtime._tick()
        job_runtime.server.submit.assert_called_once_with("work", {"frames": 2})
        job_runtime.server.states[job._job_id] = {"state": "succeeded", "result": {}}
        job_runtime._tick()
        assert (job.progress, job.message) == (.5, "Saving")
        assert job.state == "running" and not job.done
        job_runtime.server.mark_job_complete.assert_not_called()
        operator.cleanup.assert_not_called()
        if outcome == "cancel_save":
            job.cancel()
        elif outcome == "disable":
            job_runtime.disable()
        job_runtime._tick()
        job_runtime.server.mark_job_complete.assert_called_once()
        assert closed == ["prepare", "save"]
    job_runtime.server.cancel.assert_not_called()
    assert job.done and not job_runtime.jobs
    operator.cleanup.assert_called_once()
    if outcome == "success":
        assert job.state == "succeeded"
        operator.report.assert_called_once_with({"INFO"}, "Saved")
    elif outcome.startswith("fail"):
        assert job.state == "failed"
        operator.report.assert_called_once()
    else:
        assert job.state == "cancelled"
        operator.report.assert_not_called()


def test_local_steps_do_not_accelerate_server_polling(job_runtime, invocation, monkeypatch):
    operator, context = invocation
    server = job_runtime.server
    job_runtime.submit("work")
    operator.run = lambda ctx: ((i / 5, "Preparing") for i in range(5))
    operator.execute(context)
    clock = Mock(side_effect=[1.0, 1.01, 1.02, 1.25])
    monkeypatch.setattr("blendjob.runtime.monotonic", clock)
    server.poll.reset_mock()
    for _ in range(4):
        assert job_runtime._poll_server() == .01
    assert operator._job.progress == .8
    assert server.status.call_count == server.poll.call_count == 2


@pytest.mark.parametrize("invalid", [None, [], 42])
def test_non_generator_run_is_not_submitted(job_runtime, invocation, invalid):
    operator, context = invocation
    operator.run = Mock(return_value=invalid)
    assert operator.execute(context) == {"CANCELLED"}
    operator.cleanup.assert_called_once()
    job_runtime.server.submit.assert_not_called()


@pytest.mark.parametrize("cancel", [False, True])
def test_local_job_without_server(cancel):
    runtime = JobRuntime("local")
    assert runtime.server is None
    closed = Mock()

    class Local(runtime.JobOperator):
        def run(self, context):
            try:
                yield 0.5, "Processing"
                yield 1.0, "Saved"
            finally:
                closed()

    operator = Local()
    operator.cleanup = Mock()
    context = SimpleNamespace(window_manager=Mock(), window=None)
    assert operator.execute(context) == {"RUNNING_MODAL"}
    context.window_manager.modal_handler_add.assert_called_once_with(operator)
    job = operator._job
    assert (job.progress, job.message) == (0.5, "Processing")
    if cancel:
        operator.cancel(context)
    runtime._tick()
    if not cancel:
        assert (job.progress, job.message) == (1.0, "Saved")
        runtime._tick()
    assert job.state == ("cancelled" if cancel else "succeeded")
    assert job.done and not runtime.jobs
    closed.assert_called_once()
    operator.cleanup.assert_called_once()


@pytest.mark.parametrize("cancel", [False, True])
def test_consecutive_calls_share_one_job_and_release_results_together(job_runtime, invocation, cancel):
    operator, context = invocation
    server = job_runtime.server
    closed = Mock()

    def run(ctx):
        try:
            first = yield from operator.call("first")
            second = yield from operator.call("second", {"input": first.value})
            operator.apply_result(first.value, second.value)
        finally:
            closed()

    operator.run = run
    assert operator.execute(context) == {"RUNNING_MODAL"}
    job = operator._job
    first_id = job._job_id
    server.states[first_id] = {"state": "succeeded", "result": 42}
    job_runtime._tick()
    job_runtime._tick()
    second_id = job._job_id
    assert first_id != second_id and job_runtime.jobs == [job]
    assert server.submit.call_args_list == [call("first", {}), call("second", {"input": 42})]
    server.mark_job_complete.assert_not_called()
    if cancel:
        job.cancel()
        server.cancel.assert_called_once_with(second_id)
        operator.cleanup.assert_not_called()
    server.states[second_id] = {"state": "succeeded", "result": 123}
    job_runtime._tick()
    if cancel:
        operator.apply_result.assert_not_called()
    else:
        operator.apply_result.assert_called_once_with(42, 123)
    assert job.state == ("cancelled" if cancel else "succeeded")
    assert job.done and not job_runtime.jobs
    assert server.mark_job_complete.call_args_list == [call(first_id), call(second_id)]
    closed.assert_called_once()
    operator.cleanup.assert_called_once()


def test_server_stop_does_not_cancel_local_work(job_runtime, invocation):
    operator, context = invocation
    operator.run = lambda ctx: ((i / 3, "Frames") for i in range(3))
    job_runtime._config.environment_ready.return_value = False
    assert operator.execute(context) == {"RUNNING_MODAL"}
    job_runtime._tick()
    job_runtime._config.environment_ready.assert_not_called()
    job_runtime._config.environment_ready.return_value = True
    stopping = job_runtime.stop()
    job_runtime._tick()
    assert stopping.identifier and not operator._job.cancelled
    job_runtime._tick()
    assert operator._job.state == "succeeded"
    job_runtime.server.submit.assert_not_called()


def test_escape_closes_cancellable_local_generator(job_runtime, invocation):
    operator, context = invocation
    operator.cancel_on_escape = True
    operator.run = lambda ctx: ((i / 2, "Frame Images") for i in range(2))
    assert operator.execute(context) == {"RUNNING_MODAL"}
    assert operator.modal(context, SimpleNamespace(type="ESC")) == {"CANCELLED"}
    assert operator._job.done and operator._job.state == "cancelled"
    assert not job_runtime.jobs
    operator.cleanup.assert_called_once()
    context.window_manager.event_timer_remove.assert_called_once()


@pytest.mark.parametrize("failure", [False, RuntimeError("Handler failed")])
def test_failed_modal_registration_removes_timer(job_runtime, invocation, failure):
    operator, context = invocation
    operator.run = lambda ctx: ((0.5, "Saving") for _ in range(1))
    context.window_manager.modal_handler_add.side_effect = [failure]
    assert operator.execute(context) == {"CANCELLED"}
    context.window_manager.event_timer_remove.assert_called_once_with(context.window_manager.event_timer_add.return_value)
    assert not job_runtime.jobs
    operator.cleanup.assert_called_once()


def test_background_operator_drives_local_and_server_steps(job_runtime, invocation, monkeypatch):
    operator, context = invocation
    bpy = SimpleNamespace(app=SimpleNamespace(background=True), types=SimpleNamespace(Context=type(context)))
    monkeypatch.setitem(sys.modules, "bpy", bpy)
    job_runtime.server.status.side_effect = [{"state": "succeeded", "result": 3}]

    def run(ctx):
        yield 0.1, "Preparing"
        yield from operator.call("work")
        yield 0.9, "Saving"
        return "Saved"

    operator.run = run
    assert operator.execute(context) == {"FINISHED"}
    operator.report.assert_called_once_with({"INFO"}, "Saved")
    operator.cleanup.assert_called_once()
    context.window_manager.event_timer_add.assert_not_called()
    assert not job_runtime.jobs


def test_unrelated_local_job_does_not_block_server_result(job_runtime, invocation):
    operator, context = invocation
    operator.run = lambda ctx: ((i / 10, "Saving") for i in (1, 2))
    operator.execute(context)
    job = job_runtime.submit("work")
    job_runtime.server.states[job._job_id] = {"state": "succeeded", "result": 3}
    job_runtime._tick()
    assert job.done and not operator._job.done
    operator.cancel(context)


@pytest.mark.parametrize("options", [{"server": "app.py"}, {"post_setup": Mock()}])
def test_server_options_require_environment(options):
    with pytest.raises(ValueError, match="environment"):
        JobRuntime("test", **options)
