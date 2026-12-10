"""Cover automatic progress independently of the optional jobs layout."""
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock, call
import sys

import pytest


@pytest.fixture
def blender(monkeypatch):
    draws, timers = [], set()
    bpy = SimpleNamespace(
        types=SimpleNamespace(STATUSBAR_HT_header=SimpleNamespace(append=draws.append, remove=draws.remove)),
        app=SimpleNamespace(online_access=True, background=False,
            translations=SimpleNamespace(register=Mock(), unregister=Mock(),
                pgettext_iface=lambda text: {"Working {count}": "处理中 {count}", "Cancelling job": "取消中"}.get(text, text)),
            timers=SimpleNamespace(is_registered=timers.__contains__,
                register=lambda callback, **kw: timers.add(callback), unregister=timers.remove)),
        context=SimpleNamespace(window_manager=Mock(windows=[]), temp_override=lambda **kw: nullcontext()),
        utils=SimpleNamespace(register_class=Mock(), unregister_class=Mock()),
    )
    monkeypatch.setitem(sys.modules, "bpy", bpy)
    return bpy, draws, timers


def layout():
    result = Mock()
    result.row.return_value = result
    return result


def test_status_bar_custom_width(blender):
    from blendjob import JobRuntime

    runtime = JobRuntime("test", server=__file__, environment={"python": "3.12"}, config={"progress_width": 12.5})
    runtime._status_bar_item = lambda: SimpleNamespace(progress=.5, text="Preparing")
    bar = layout()
    runtime._status_bar_draw(SimpleNamespace(layout=bar), None)
    assert bar.ui_units_x == 12.5


@pytest.mark.parametrize("width", [0, -1, float("inf"), float("nan")])
def test_invalid_progress_width(width):
    from blendjob import JobRuntime

    with pytest.raises(ValueError, match="progress_width"):
        JobRuntime("test", server=__file__, environment={"python": "3.12"}, config={"progress_width": width})


def test_status_bar_follows_first_job(job_runtime, blender):
    runtime = job_runtime
    first = runtime.submit("work")
    second = runtime.submit("work")
    runtime.server.states[first._job_id] = {"state": "queued", "message": "Waiting"}
    runtime.server.states[second._job_id] = {"state": "running", "progress": .7, "message": "Second"}
    runtime._tick()
    bar = layout()
    runtime._status_bar_draw(SimpleNamespace(layout=bar), None)
    bar.progress.assert_called_once_with(factor=0, type="BAR", text="Waiting")
    bar.operator.assert_not_called()
    panel = layout()
    runtime.draw_jobs(panel)
    assert panel.progress.call_count == panel.operator.call_count == 2
    assert panel.operator.return_value.job_id == second.id

    runtime.server.states[first._job_id] = {"state": "running", "progress": .4,
        "message": "Working {count}", "message_args": {"count": 3}}
    runtime._tick()
    bar.reset_mock()
    runtime._status_bar_draw(SimpleNamespace(layout=bar), None)
    bar.progress.assert_called_once_with(factor=.4, type="BAR", text="处理中 3")
    assert bar.ui_units_x == 15
    bar.operator.assert_not_called()
    first.cancel()
    assert runtime._status_bar_item().text == "取消中"
    runtime.server.states[first._job_id] = {"state": "cancelled"}
    runtime._tick()
    bar.reset_mock()
    runtime._status_bar_draw(SimpleNamespace(layout=bar), None)
    bar.progress.assert_called_once_with(factor=.7, type="BAR", text="Second")
    bar.operator.assert_not_called()
    runtime.server.states[second._job_id] = {"state": "cancelled"}
    runtime._tick()
    assert runtime._status_bar_item() is None


def test_register_unregister_owns_one_header_callback(job_runtime, blender, monkeypatch):
    runtime = job_runtime
    bpy, draws, timers = blender
    monkeypatch.setattr(runtime, "_control_classes", lambda: ())
    runtime.register()
    runtime.register()
    assert draws == [runtime._status_bar_draw]
    timers.add(runtime._redraw_status_bars)
    runtime.unregister()
    runtime.unregister()
    assert draws == [] and timers == set()
    runtime.register()
    assert draws == [runtime._status_bar_draw]
    runtime.unregister()


def test_runtime_reuses_timer_callbacks_by_identity(blender, monkeypatch):
    from blendjob import JobRuntime

    bpy, _, _ = blender
    runtime = JobRuntime("test", server=__file__, environment={"python": "3.12"})
    monkeypatch.setattr(runtime, "_control_classes", lambda: ())
    item = SimpleNamespace(progress=0.0, text="Preparing")
    monkeypatch.setattr(runtime, "_status_bar_item", lambda: item)
    active = {}
    timers = bpy.app.timers
    timers.is_registered = lambda callback: id(callback) in active
    timers.register = lambda callback, **kw: active.update({id(callback): callback})
    timers.unregister = lambda callback: active.pop(id(callback))
    runtime.register()
    runtime._ensure_timer()
    runtime._redraw_ui()
    item.progress = 0.5
    runtime._redraw_ui()
    assert len(active) == 2
    runtime.unregister()
    assert not active


def test_refresh_supports_any_editor_and_defers_global_header(job_runtime, blender):
    runtime = job_runtime
    bpy, _draws, timers = blender
    area, workspace = Mock(type="IMAGE_EDITOR"), Mock()
    area.regions = [Mock()]
    window = SimpleNamespace(screen=SimpleNamespace(areas=[area], is_temporary=False), workspace=workspace)
    bpy.context.window_manager.windows = [window]
    job = runtime.submit("work")
    runtime._tick()
    runtime._registered = True
    type(runtime)._redraw_ui(runtime)
    area.tag_redraw.assert_called_once()
    assert timers == {runtime._redraw_status_bars}
    workspace.status_text_set_internal.assert_not_called()
    runtime._redraw_status_bars()
    workspace.status_text_set_internal.assert_called_once_with(None)
    timers.clear()
    type(runtime)._redraw_ui(runtime)
    assert not timers
    runtime.server.states[job._job_id] = {"state": "succeeded"}
    runtime._tick()
    type(runtime)._redraw_ui(runtime)
    assert timers == {runtime._redraw_status_bars}


def test_native_blender_header_registration(tmp_path, monkeypatch):
    bpy = pytest.importorskip("bpy")
    from blendjob import JobRuntime
    entry = tmp_path / "server.py"
    entry.touch()
    runtime = JobRuntime("statusbar_smoke", server=f"{entry}:server", root=tmp_path, environment={"python": "3.12"})
    # The bpy package has no interactive event loop; exercise the header lifecycle.
    monkeypatch.setattr(runtime, "_ensure_timer", Mock())
    try:
        runtime.register()
        runtime.register()
        assert bpy.types.STATUSBAR_HT_header.draw._draw_funcs.count(runtime._status_bar_draw) == 1
    finally:
        runtime.unregister()
    assert runtime._status_bar_draw not in bpy.types.STATUSBAR_HT_header.draw._draw_funcs


@pytest.mark.parametrize("name", ["start", "stop", "restart"])
def test_server_controls_do_not_create_progress_rows(job_runtime, blender, name):
    runtime = job_runtime
    runtime.server.snapshot = {"state": "OFFLINE" if name == "start" else "IDLE"}
    job = getattr(runtime, name)()
    empty = layout()
    runtime.draw_jobs(empty)
    empty.row.assert_not_called()
    runtime._tick()
    assert job.state == "running"
    runtime._status_bar_draw(SimpleNamespace(layout=empty), None)
    runtime.draw_jobs(empty)
    empty.row.assert_not_called()
    assert runtime.state() == ("STARTING" if name == "start" else "STOPPING")
    runtime.server.states[job.identifier] = {"state": "succeeded"}
    runtime._tick()
    assert job.done


@pytest.mark.parametrize("name,parameters,label", [
    ("setup", {}, "Installing environment"),
    ("migrate", {"target": "moved"}, "Migrating Folder"),
    ("preview_files", {}, "Reading job files"),
    ("clear_files", {"jobs": ["a" * 32], "instance_id": "server"}, "Deleting job files"),
])
@pytest.mark.parametrize("terminal", ["succeeded", "failed", "cancelled"])
def test_maintenance_status_bar_lifecycle(job_runtime, blender, name, parameters, label, terminal):
    runtime = job_runtime
    _, _, timers = blender
    runtime._config.environment_ready.return_value = name != "setup"
    operation = getattr(runtime, name)(**parameters)
    runtime._registered = True
    bar = layout()
    runtime._status_bar_draw(SimpleNamespace(layout=bar), None)
    bar.progress.assert_called_once_with(factor=0.0, type="BAR", text=label)
    bar.operator.assert_not_called()
    assert not runtime.jobs
    type(runtime)._redraw_ui(runtime)
    assert runtime._redraw_status_bars in timers
    timers.clear()

    runtime._tick()
    runtime.server.states[operation.identifier] = {"state": "running", "progress": .4,
        "message": "Working {count}", "message_args": {"count": 2}, "phase": {"index": 1, "total": 3}}
    runtime._tick()
    bar.reset_mock()
    runtime._status_bar_draw(SimpleNamespace(layout=bar), None)
    bar.progress.assert_called_once_with(factor=.4, type="BAR", text="1/3 处理中 2")
    type(runtime)._redraw_ui(runtime)
    assert runtime._redraw_status_bars in timers
    timers.clear()
    type(runtime)._redraw_ui(runtime)
    assert not timers

    runtime.server.states[operation.identifier] = {"state": terminal, "result": {}}
    runtime._tick()
    type(runtime)._redraw_ui(runtime)
    assert runtime._redraw_status_bars in timers
    bar.reset_mock()
    runtime._status_bar_draw(SimpleNamespace(layout=bar), None)
    bar.row.assert_not_called()
    assert operation.done and not runtime.jobs
    blender[0].context.window_manager.progress_end.assert_called_once()


def test_running_job_precedes_waiting_maintenance(job_runtime, blender):
    runtime = job_runtime
    job = runtime.submit("work")
    runtime._tick()
    operation = runtime.preview_files()
    assert runtime._status_bar_item() is job
    runtime.server.states[job._job_id] = {"state": "succeeded", "result": {}}
    runtime._tick()
    assert runtime._status_bar_item() is operation
    runtime.server.states[operation.identifier] = {"state": "running", "message": "Reading job files"}
    runtime._tick()
    assert operation.text == "Reading job files"


def test_cursor_follows_current_job_and_maintenance(job_runtime, blender):
    runtime = job_runtime
    bpy, _, _ = blender
    manager = bpy.context.window_manager
    runtime._registered = True
    first = runtime.submit("work")
    second = runtime.submit("work")
    first.progress, second.progress = 0.25, 0.8
    refresh = type(runtime)._redraw_ui
    refresh(runtime)
    first.cancel()
    runtime.server.states[first._job_id] = {"state": "cancelled"}
    runtime.server.states[second._job_id] = {"state": "running", "progress": .8}
    runtime._tick()
    refresh(runtime)
    operation = runtime.preview_files()
    runtime.server.states[second._job_id] = {"state": "succeeded"}
    runtime._tick()
    operation.progress = 0.5
    refresh(runtime)
    runtime.server.states[operation.identifier] = {"state": "succeeded", "result": {}}
    runtime._tick()
    refresh(runtime)
    refresh(runtime)
    assert manager.method_calls == [
        call.progress_begin(0, 1000), call.progress_update(2.5), call.progress_update(8),
        call.progress_update(5), call.progress_end(),
    ]


def test_progress_cursor_config_and_shutdown(job_runtime, blender):
    runtime = job_runtime
    bpy, _, _ = blender
    manager = bpy.context.window_manager
    runtime._registered = True
    runtime.submit("work")
    runtime.config["progress_cursor"] = False
    type(runtime)._redraw_ui(runtime)
    assert not manager.method_calls
    runtime.config["progress_cursor"] = True
    type(runtime)._redraw_ui(runtime)
    runtime.disable()
    manager.progress_begin.assert_called_once_with(0, 1000)
    manager.progress_end.assert_called_once()


def test_progress_cursor_requires_bool():
    from blendjob import JobRuntime

    with pytest.raises(ValueError, match="progress_cursor"):
        JobRuntime("test", server=__file__, environment={"python": "3.12"}, config={"progress_cursor": 1})
