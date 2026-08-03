# Capability Map

<div class="grid cards" markdown>

- **Safe directory boundaries**

    Canonicalize endpoints at registration and reject symlink, duplicate, or nested roots. Recheck containment for every relative path.

- **Deterministic planning**

    Sort regular files by relative POSIX path, compute SHA-256, and produce `copy/update/delete` actions plus the expected manifest.

- **Reliable execution and verification**

    Use same-directory temporary writes, fsync, a final target check, and atomic replacement. Verify through a fresh scan.

- **Reusable entry points**

    One `ChatSyncService` powers Python, Click CLI, FastAPI, and the read-only dashboard.

</div>

## Current Capabilities

| Capability | Status | Notes |
| --- | --- | --- |
| Endpoint register/read/remove | Verified | SQLite persistence; overlapping roots rejected. |
| Manifest and plan | Verified | Sorted hashes and opt-in deletion. |
| Runs and failure history | Verified | Stale-plan checks, partial counts, sanitized path errors. |
| Independent verification | Verified | Persist missing, mismatched, and unexpected classifications. |
| CLI/Python API | Verified | One service and structured JSON. |
| HTTP API/Web | Verified | Key-protected writes, read-only dashboard, safe bind policy. |
| ChatEnv | Verified | Process env overrides active profile; API key is sensitive. |

## Out of Scope

- Bidirectional conflict merging, file watching, and scheduling daemons.
- Cross-host transport, S3, WebDAV, or cloud-provider plugins.
- Delete rollback or whole-run transactional rollback.
- Public Internet exposure by default.
