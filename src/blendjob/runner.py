import argparse
import hashlib
import importlib.util
import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from .entrypoint import split_entrypoint
from .processes import RegisteredServerProcess


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--entrypoint", required=True)
    parser.add_argument("--root", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--instance-id", required=True)
    parser.add_argument("--parent-pid", type=int, required=True)
    return parser.parse_args()


def load_server(entrypoint):
    path, attribute = split_entrypoint(entrypoint)
    path = path.resolve()
    module_name = "_blendjob_entrypoint_" + hashlib.sha256(
        str(path).encode("utf-8")
    ).hexdigest()
    search_locations = [str(path.parent)] if path.name == "__init__.py" else None
    spec = importlib.util.spec_from_file_location(
        module_name,
        path,
        submodule_search_locations=search_locations,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load Server entrypoint: {entrypoint}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    server = getattr(module, attribute, None)
    if server is None:
        raise RuntimeError(
            f"Entrypoint does not export {attribute!r}: {entrypoint}"
        )
    return server


def watch_parent(parent_pid, shutdown_event, interval=1.0):
    if not parent_pid:
        return
    parent = RegisteredServerProcess(parent_pid)
    while not shutdown_event.wait(interval):
        if parent.poll() is not None:
            shutdown_event.set()
            return


class ServerRequest(BaseHTTPRequestHandler):
    """Handle the local JobClient JSON protocol."""

    timeout = 5

    def log_request(self, code="-", size="-"):
        pass

    def _handle(self):
        try:
            status, result = self._dispatch()
            data = json.dumps(result).encode()
        except (ValueError, UnicodeError):
            status, data = 422, b'{"detail":"Invalid request"}'
        except Exception:
            self.log_error("Failed to process %s", self.path)
            status, data = 500, b'{"detail":"Internal server error"}'
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_DELETE = _handle

    def _dispatch(self):
        server = self.server.service
        if "Origin" in self.headers:
            return 403, {"detail": "Browser requests are not allowed"}
        path = unquote(urlsplit(self.path).path).split("/")[1:]
        payload = {}
        if self.command == "POST":
            size = int(self.headers.get("Content-Length", 0))
            if size < 0 or size > 64 * 1024 * 1024:
                return 413, {"detail": "Invalid request size"}
            if size:
                payload = json.loads(self.rfile.read(size))
                if not isinstance(payload, dict):
                    return 422, {"detail": "Expected a JSON object"}

        match self.command, path:
            case "GET", ["health"]:
                return 200, server.snapshot(self.server.instance_id)
            case "POST", ["resources", name, "clear"]:
                try:
                    if not server.clear_resource(name):
                        return 409, {"detail": "Server is busy"}
                except KeyError:
                    return 404, {"detail": "Resource was not found"}
                except TypeError as error:
                    return 405, {"detail": str(error)}
                return 200, {"resource": name, "state": "cleared"}
            case "POST", ["jobs"]:
                function = payload.get("function")
                parameters = payload.get("parameters")
                job_id = payload.get("job_id")
                if not isinstance(function, str) or not function or not isinstance(parameters, dict):
                    return 422, {"detail": "Invalid job request"}
                if job_id is not None and not _valid_id(job_id):
                    return 422, {"detail": "Invalid job id"}
                try:
                    job = server.submit(function, parameters, job_id=job_id)
                except KeyError:
                    return 422, {"detail": "Unknown function"}
                except ValueError as error:
                    return 409, {"detail": str(error)}
                return 202, job._snapshot()
            case "GET", ["jobs", job_id]:
                job = server.jobs.get(job_id)
                if job is None:
                    return 404, {"detail": "Job was not found"}
                return 200, job._snapshot()
            case "DELETE", ["jobs", job_id]:
                job = server.cancel(job_id)
                if job is None:
                    return 404, {"detail": "Active job was not found"}
                return 202, job._snapshot()
            case "POST", ["job-files", action]:
                try:
                    if action == "preview":
                        return 200, server.preview_job_files()
                    jobs = payload.get("jobs")
                    if action != "clear" or not isinstance(jobs, list) or not all(map(_valid_id, jobs)):
                        return 422, {"detail": "Invalid job file request"}
                    return 200, server.clear_job_files(jobs)
                except RuntimeError as error:
                    return 409, {"detail": str(error)}
                except (OSError, ValueError) as error:
                    return 400, {"detail": str(error)}
            case "POST", ["shutdown"]:
                server.shutdown_event.set()
                return 202, {"state": "stopping"}
        return 404, {"detail": "Unknown endpoint"}


def _valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{32}", value)


class LocalServer(ThreadingHTTPServer):
    # Finish active responses before releasing server resources on shutdown.
    daemon_threads = False

    def __init__(self, address, service, instance_id):
        super().__init__(address, ServerRequest)
        self.service = service
        self.instance_id = instance_id


def main():
    args = parse_args()
    server = load_server(args.entrypoint)
    server.bind(args.root)
    try:
        with LocalServer((args.host, args.port), server, args.instance_id) as host:
            threading.Thread(
                target=watch_parent,
                args=(args.parent_pid, server.shutdown_event),
                name="BlendJobParentMonitor",
                daemon=True,
            ).start()
            host.timeout = 0.1
            while not server.shutdown_event.is_set():
                host.handle_request()
    finally:
        server.close()


if __name__ == "__main__":
    main()
