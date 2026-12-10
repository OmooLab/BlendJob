"""Keep cleanup bounded and serialized with active jobs."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from blendjob import JobServer


@pytest.fixture
def server(tmp_path):
    instance = JobServer("Test", root=tmp_path)
    yield instance
    instance.close()


def create_job(server, name="a" * 32):
    directory = server.root / "jobs" / name
    directory.mkdir(parents=True)
    (directory / "output.bin").write_bytes(b"output")
    server.jobs[name] = SimpleNamespace(_snapshot=lambda: {"state": "succeeded"})
    return directory


def test_preview_clear_and_history_preserve_resources(server):
    job = create_job(server)
    shared_file = server.root / "shared.bin"
    shared_file.write_bytes(b"shared")
    log = server.root / "server.log"
    log.write_text("log")
    resource = Mock()
    server.resources["shared_resource"] = resource
    preview = server.preview_job_files()
    assert preview["jobs"] == [job.name] and preview["bytes"] == 6
    assert job.exists() and job.name in server.jobs
    result = server.clear_job_files(preview["jobs"])
    assert result["jobs"] == [job.name] and not job.exists()
    assert job.name not in server.jobs
    assert shared_file.read_bytes() == b"shared" and log.read_text() == "log"
    resource.clear.assert_not_called()


@pytest.mark.parametrize("state", ["active", "queued"])
def test_busy_server_refuses_preview_and_clear(server, state):
    job = create_job(server)
    if state == "active":
        server.active_job_id = job.name
    else:
        server.jobs[job.name] = SimpleNamespace(_snapshot=lambda: {"state": "queued"})
    for selected in (None, {job.name}):
        with pytest.raises(RuntimeError, match="busy"):
            if selected is None:
                server.preview_job_files()
            else:
                server.clear_job_files(selected)
    assert job.exists()


def test_clear_only_removes_previewed_jobs(server):
    job = create_job(server)
    selected = set(server.preview_job_files()["jobs"])
    new = create_job(server, "b" * 32)
    result = server.clear_job_files(selected)
    assert result["jobs"] == [job.name]
    assert not job.exists() and new.exists()



def test_failed_delete_keeps_history_and_reports_partial_progress(server, monkeypatch):
    from blendjob import server as job_files

    job = create_job(server)
    monkeypatch.setattr(job_files.shutil, "rmtree", Mock(side_effect=PermissionError("locked")))
    result = server.clear_job_files([job.name])
    assert result["failed"][0]["job"] == job.name
    assert job.name in server.jobs and job.exists()


@pytest.mark.parametrize("location", ["root", "job", "nested"])
def test_redirected_paths_are_never_deleted(server, monkeypatch, location):
    from blendjob import server as job_files

    job = create_job(server)
    redirected = {"root": job.parent, "job": job, "nested": job / "output.bin"}[location]
    monkeypatch.setattr(job_files, "is_redirect", lambda path: path == redirected)
    if location == "root":
        with pytest.raises(ValueError, match="local storage"):
            server.clear_job_files([job.name])
    else:
        assert server.clear_job_files([job.name])["skipped"] == 1
    assert (job / "output.bin").read_bytes() == b"output"


def test_only_uuid_job_directories_are_candidates(server):
    root = server.root / "jobs"
    (root / "user-files").mkdir(parents=True)
    (root / ("a" * 32)).write_text("not a directory")
    assert server.preview_job_files()["jobs"] == []
    assert (root / "user-files").exists()


@pytest.fixture
def client(server):
    import threading

    from blendjob.client import JobClient
    from blendjob.runner import LocalServer

    with LocalServer(("127.0.0.1", 0), server, "test") as host:
        thread = threading.Thread(target=host.serve_forever, args=(0.01,))
        thread.start()
        try:
            yield JobClient(*host.server_address)
        finally:
            host.shutdown()
            thread.join(timeout=5)
            assert not thread.is_alive()


def test_http_service_health_and_resources(server, client):
    resource = SimpleNamespace(snapshot=lambda: {"ready": True}, clear=Mock())
    server.resource("models")(lambda _: resource)
    health = client.health()
    assert health["instance_id"] == "test"
    assert health["resources"] == {"models": {"ready": True}}
    assert client.clear_resource("models") == {"resource": "models", "state": "cleared"}
    resource.clear.assert_called_once_with()
    with pytest.raises(RuntimeError, match="Resource was not found"):
        client.clear_resource("missing")


def test_http_route_validates_requests(client):
    for action, payload in (("clear", {}), ("clear", {"jobs": ["../data"]}), ("unknown", {})):
        with pytest.raises(RuntimeError, match="Invalid job file request"):
            client.request("POST", f"/job-files/{action}", payload)


def test_client_previews_and_clears_files_over_http(server, client):
    job = create_job(server)
    unselected = create_job(server, "b" * 32)
    preview = client.preview_job_files()
    assert set(preview["jobs"]) == {job.name, unselected.name}
    result = client.clear_job_files([job.name])
    assert result["jobs"] == [job.name]
    assert result["skipped"] == 0
    assert not job.exists() and unselected.exists()
    assert job.name not in server.jobs
    assert client.clear_job_files([])["jobs"] == []
    server.active_job_id = unselected.name
    with pytest.raises(RuntimeError, match="busy"):
        client.clear_job_files([unselected.name])
