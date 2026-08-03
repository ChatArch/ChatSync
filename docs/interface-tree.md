# Python 接口树

## 公共入口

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

## Service 方法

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

`ChatSyncService(home=...)` 使用 `<home>/state.sqlite3`；`ChatSyncService(state_path)` 可为测试或嵌入式调用指定数据库文件。两种参数互斥。

## 结果对象

所有公共 dataclass 都提供 `to_dict()`，时间统一输出 UTC ISO-8601，enum 输出稳定字符串，适合 CLI JSON、HTTP、MCP 或其他 ChatArch 包复用。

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

## 低层模块

- `chatsync.manifest`：安全扫描和 SHA-256。
- `chatsync.planner`：纯 manifest diff。
- `chatsync.executor`：原子 copy/update 与显式 delete。
- `chatsync.store`：线程安全 SQLite 持久化。
- `chatsync.api`：FastAPI 应用工厂。
- `chatsync.web`：dashboard 渲染与 bind 安全。
