# How it works

Each Operator invocation owns one task. Local variables in `run(context)` survive each suspension. Progress and cancellation belong to the whole task.

| Expression | Where and when |
| --- | --- |
| Start of `run` | The Blender main thread runs to the first suspension immediately. Capture inputs here. |
| `yield fraction, text` | Update progress and resume on the main thread on a later tick. |
| `yield from self.call(...)` | Suspend the generator. A separate process executes server functions one at a time in submission order. |
| `result.value` | The generator resumes on the main thread and can update Blender data. |
| `return` | Finish the task. BlendJob handles reporting and cleanup. |

Work between suspensions runs synchronously. Split loops by frame, object or batch so Blender can process events. A single slow function still occupies the main thread for its entire duration.

Every server call has its own ID and working directory. Pass the first result to a second call or edit Blender data in between. Progress restarts at zero when a call begins. Use messages to identify the current step.

In background Blender, an Operator drives the generator to completion synchronously, including server calls. In interactive Blender, timers resume work between UI events.

[Direct submission](submission.md) suits scripts and independent work after setup. Use [`self.call`](operators.md) to sequence steps within an Operator.
