# Sync Lifecycle

!!! success "Status: implemented and covered by tests"
    Version `0.1.0` implements the endpoint, plan, run, verify, and history lifecycle. CLI, Python, and HTTP entry points share one service, and deletion remains explicit opt-in.

## Lifecycle at a Glance

```text
register endpoint
       │
       v
scan source / target
       │
       v
build deterministic plan ──> human or automation review
       │
       v
execute run ──> atomic replace; deletion is opt-in
       │
       v
rescan and verify
       │
       v
persist history / failure
```

## Enter by Task

<div class="grid cards" markdown>

- **Register endpoints**

    Assign stable names to existing directories. Later commands accept registered names instead of allowing Web/API requests to operate on arbitrary paths.

- **Preview a plan**

    Scan regular files and compute SHA-256 digests. Identical inputs must produce an identical, ordered action list.

- **Execute a run**

    New files use `copy`, changed content uses `update`, and target-only files become `delete` actions only when deletion is explicitly selected.

- **Verify and inspect history**

    Rescan the target after execution. Mark a run verified only when digests match, and persist failures for later inspection.

</div>

## State Model

| State | Meaning |
| --- | --- |
| `planned` | The plan is persisted but not executed. |
| `running` | Actions are being executed. |
| `completed` | Actions finished but independent verification has not run. |
| `failed` | Execution failed and a sanitized error summary is stored. |
| `verified` | A fresh scan matches the expected manifest. |
| `verification_failed` | Verification found missing, changed, or unexpected files. |

## Safety Invariants

- Endpoint roots must exist, differ, and not contain one another.
- Scans accept regular files only and fail on symlinks.
- Normalized relative paths may not contain `..` or escape an endpoint.
- Target-only files are preserved by default.
- Writes use a same-directory temporary file followed by atomic replacement.
- Successful copying never substitutes for verification.

## CLI Mapping

```text
chatsync endpoint add|list|show|remove
chatsync sync plan
chatsync sync run
chatsync sync verify
chatsync sync history
```

All commands are implemented by `ChatSyncService`; the CLI only handles arguments, deletion confirmation, and output formatting.
