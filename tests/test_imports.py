"""Keep Blender imports independent from service and installer implementations."""
import subprocess
import sys
from pathlib import Path


def test_blender_runtime_does_not_load_backend_implementations(tmp_path):
    source = Path(__file__).resolve().parents[1] / "src"
    entrypoint = tmp_path / "app.py"
    entrypoint.touch()
    script = '''import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from blendjob import JobRuntime, JobResult
runtime = JobRuntime('test', server=sys.argv[2] + ':server', root=Path(sys.argv[3]), environment={'python': '3.12'})
assert runtime.state() == "UNAVAILABLE"
runtime.inspect_installation(runtime.root())
runtime.server.poll(available=False)
for name in ('blendjob.client', 'blendjob.server', 'blendjob.controller',
             'blendjob.control', 'blendjob.runner', 'blendjob.installer.environment'):
    assert name not in sys.modules, name
from blendjob import JobServer
assert JobServer is sys.modules['blendjob.server'].JobServer
assert 'fastapi' not in sys.modules
assert 'bpy' not in sys.modules
other = JobRuntime('other', server=sys.argv[2] + ':server', root=Path(sys.argv[3]), environment={'python': '3.12'})
assert runtime.JobOperator._runtime is runtime
assert other.JobOperator._runtime is other
assert runtime.JobOperator is not other.JobOperator
assert not hasattr(runtime, 'operator_base')
assert runtime.config == {'progress_width': 15, 'progress_cursor': True}
assert runtime.config is not other.config
assert not hasattr(runtime, 'progress_width')
assert not hasattr(runtime.JobOperator, 'controller')
'''
    result = subprocess.run([sys.executable, "-I", "-S", "-c", script, str(source),
                             str(entrypoint), str(tmp_path / "storage")], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
