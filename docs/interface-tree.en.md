# Python Interface Tree

## Public Entry

```python
from chatsync import (
    ChatSyncService,
    Endpoint,
    SyncPlan,
    SyncRun,
    VerificationReport,
    __version__,
)
```

## Service Methods

```text
ChatSyncService
├── add_endpoint(name, path) -> Endpoint
├── register_endpoint(name, root) -> Endpoint
├── list_endpoints() -> list[Endpoint]
├── get_endpoint(name) -> Endpoint
├── remove_endpoint(name) -> Endpoint
├── plan(source, target, delete=False) -> SyncPlan
├── create_plan(source, target, delete=False) -> SyncPlan
├── get_plan(plan_id) -> SyncPlan
├── run(source, target, delete=False) -> SyncRun
├── execute_plan(plan_id) -> SyncRun
├── get_run(run_id) -> SyncRun
├── history() -> list[SyncRun]
├── verify(run_id) -> VerificationReport
├── verify_run(run_id) -> VerificationReport
└── latest_verification(run_id) -> VerificationReport | None
```

`ChatSyncService(home=...)` uses `<home>/state.sqlite3`. `ChatSyncService(state_path)` accepts an explicit database file for tests or embedded callers. The arguments are mutually exclusive.

## Result Objects

Every public dataclass provides `to_dict()`. Timestamps use UTC ISO-8601 and enums use stable strings, making results suitable for CLI JSON, HTTP, MCP, or another ChatArch package.

```python
from chatsync import ChatSyncService

with ChatSyncService(home="./demo/state") as sync:
    sync.add_endpoint("source", "./demo/source")
    sync.add_endpoint("target", "./demo/target")
    plan = sync.plan("source", "target")
    run = sync.execute_plan(plan.id)
    report = sync.verify(run.id)
    assert report.verified
```

## Lower-Level Modules

- `chatsync.manifest`: safe scanning and SHA-256.
- `chatsync.planner`: pure manifest diff.
- `chatsync.executor`: atomic copy/update and explicit delete.
- `chatsync.store`: thread-safe SQLite persistence.
- `chatsync.api`: FastAPI application factory.
- `chatsync.web`: dashboard rendering and bind safety.
