# ChatSync Documentation

ChatSync turns local directory synchronization into a reviewable, verifiable, traceable lifecycle: register endpoints, build a deterministic plan, execute an atomic run, and verify independently. SQLite stores lifecycle state while CLI, Python, HTTP, and Web reuse the same service.

## Choose an Entry Point

<div class="grid cards" markdown>

- :material-rocket-launch: **First sync**

    Start with two directories, register endpoints, execute a run, and verify it.

    [Open Quick Start](quickstart.md)

- :material-console: **CLI automation**

    Inspect the real command tree, `--json`, and deletion confirmation boundary.

    [Open CLI Tree](cli-tree.md)

- :material-sync: **Understand the lifecycle**

    Learn manifest, plan, run, verify, history, and state transitions.

    [Open Sync Lifecycle](lifecycle.md)

- :material-language-python: **Embed in Python**

    Call `ChatSyncService` and typed results without shelling out.

    [Open Python Interface Tree](interface-tree.md)

- :material-web: **HTTP and Web**

    Use structured `/api/v1` routes and the read-only lifecycle dashboard.

    [Open HTTP API and Web](web-api.md)

- :material-shield-check: **Review boundaries**

    Check verified capabilities, safe defaults, and explicit out-of-scope areas.

    [Open Capability Map](capability-map.md)

</div>

## Current Status

| Surface | Status | Entry |
| --- | --- | --- |
| Python service | Implemented | `ChatSyncService` |
| CLI | Implemented | `endpoint`, `sync`, `web` |
| HTTP API | Implemented | `/health`, `/api/v1/*` |
| Web dashboard | Implemented | `http://127.0.0.1:8765/` |
| Bilingual docs | Implemented | Chinese root, English `/en/` |

## Core Safety Defaults

- Endpoints must be registered explicitly and may not overlap.
- Symlinks and path escape fail closed.
- Deletion is off by default and the CLI requires `--delete --yes`.
- Writes use a temporary file, fsync, a final target check, and atomic replacement.
- Web defaults to loopback; non-loopback serving requires a sensitive API key.

Chinese entry: <https://arch.gh.wzhecnu.cn/ChatSync/>.
